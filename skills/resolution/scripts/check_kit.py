#!/usr/bin/env python3
"""Check a finished kit against kit.json: weekdays, counts, sums, calendar, tracker. Changes nothing.

  python3 check_kit.py kit.json

It works the calendar out again from the file itself, in a different way from make_kit.py. Exit code 1 if anything is wrong.
"""
import json, re, sys
from datetime import date, datetime, timedelta
from pathlib import Path

CODE = ["MO", "TU", "WE", "TH", "FR", "SA", "SU"]
NAMES = ["monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday"]
MON = {m: i for i, m in enumerate("jan feb mar apr may jun jul aug sep oct nov dec".split(), 1)}


def expand(text):
    """[(title, [dates], start time or None, minutes or None)] for the simple rules make_kit.py writes."""
    out = []
    for block in re.findall(r"BEGIN:VEVENT(.*?)END:VEVENT", re.sub(r"\r?\n[ \t]", "", text), re.S):
        body = block.split("BEGIN:VALARM")[0]
        get = lambda k: (re.search(rf"^{k}[^:\r\n]*:(.*?)\r?$", body, re.M) or [None, None])[1]
        s, e, rule = get("DTSTART"), get("DTEND"), get("RRULE")
        a, z = date(int(s[:4]), int(s[4:6]), int(s[6:8])), None
        days = [a]
        if rule:
            r = dict(x.split("=") for x in rule.split(";"))
            z, by = datetime.strptime(r["UNTIL"][:8], "%Y%m%d").date(), [CODE.index(x) for x in r["BYDAY"].split(",")]
            days = [a + timedelta(i) for i in range((z - a).days + 1) if (a + timedelta(i)).weekday() in by]
        mins = None
        if "T" in s:
            f = "%Y%m%dT%H%M%S"
            mins = (datetime.strptime(e.rstrip('Z'), f) - datetime.strptime(s.rstrip('Z'), f)).seconds // 60
        out.append((get("SUMMARY"), days, s[9:13] if "T" in s else None, mins, bool(re.search(r"^DTSTART[^:]*:.*Z\r?$", body, re.M)), get("UID")))
    return out


def wrong_weekdays(text, first, last):
    """Weekday names beside a date that do not match it. Without a year, any year the plan covers may fit."""
    bad, seen = [], 0
    m1 = r"(?P<w>mon|tue|wed|thu|fri|sat|sun)[a-z]*\.?,?\s+(?P<d>\d{1,2})(?:st|nd|rd|th)?\s+(?P<m>jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]*\.?(?:,?\s+(?P<y>20\d\d))?"
    m2 = r"(?P<w>mon|tue|wed|thu|fri|sat|sun)[a-z]*\.?,?\s+(?P<m>jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]*\.?\s+(?P<d>\d{1,2})(?!\d)(?:,?\s+(?P<y>20\d\d))?"
    for pat in (m1, m2):
        for m in re.finditer(r"\b" + pat, text, re.I):
            seen += 1
            years = [int(m["y"])] if m["y"] else range(first.year, last.year + 1)
            ok = False
            for y in years:
                try:
                    ok |= NAMES[date(y, MON[m["m"].lower()], int(m["d"])).weekday()].startswith(m["w"].lower())
                except ValueError:
                    pass
            if not ok:
                bad.append(m[0])
    return seen, bad


def main():
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    kf = Path(sys.argv[1]).resolve()
    k, here, bad = json.loads(kf.read_text(encoding="utf-8")), kf.parent, []
    a, b = date.fromisoformat(k["first_day"]), date.fromisoformat(k["last_day"])
    allday = [a + timedelta(i) for i in range((b - a).days + 1)]
    say = lambda ok, line: (print(("ok     " if ok else "WRONG  ") + line), None if ok else bad.append(line))
    for f in ("plan.md", "calendar.ics", "tracker.html"):
        if not (here / f).exists():
            sys.exit(f"{f} is missing. Run make_kit.py first.")
    planned = None
    if k["days"] != "any":
        want = range(7) if k["days"] == "every day" else [i for i, n in enumerate(NAMES) if any(n.startswith(str(x)[:3].lower()) for x in k["days"])]
        planned = [x for x in allday if x.weekday() in want]
    ev = expand((here / "calendar.ics").read_bytes().decode("utf-8"))
    ids = [e[5] for e in ev]
    say(len(ids) == len(set(ids)) and all(ids), f"calendar: {len(ev)} entries, each with its own ID")
    say(not any(e[4] for e in ev), "calendar: times are local, so a clock change cannot move them")
    say(all(a <= x <= b for e in ev for x in e[1]), f"calendar: nothing before {a} or after {b}")
    if planned is not None:
        t = f"{k.get('unit', 'session').capitalize()} today"
        got = [x for e in ev if e[0] == t for x in e[1]]
        say(got == planned, f"calendar: '{t}' on {len(got)} days, kit.json says {len(planned)}")
    chk = [x for e in ev if e[0] == "Weekly goal check" for x in e[1]]
    say(len(chk) >= len(allday) // 7, f"calendar: {len(chk)} weekly goal checks")
    text = (here / "plan.md").read_text(encoding="utf-8")
    n, off = wrong_weekdays(text + "\n" + json.dumps(k, ensure_ascii=False), a, b)
    say(not off, f"plan: {n} weekdays beside dates" + (f"; wrong: {', '.join(off)}" if off else ", all right"))
    rows = [(int(x), int(y)) for x, y in re.findall(r"^\| [A-Z][a-z]+ 20\d\d \| (\d+) \| (\d+) \|$", text, re.M)]
    total, fine = 0, bool(rows)
    for x, y in rows:
        total += x
        fine &= total == y
    said = re.search(r"\*\*(\d+) [^*]+\*\* in all", text)
    say(fine and said is not None and int(said[1]) == total, f"plan: the monthly targets add up to {total}")
    if planned is not None:
        say(total == len(planned), f"plan: {total} matches the days in kit.json")
    say(f"{len(allday)} days" in text, f"plan: says {len(allday)} days")
    html = (here / "tracker.html").read_text(encoding="utf-8")
    m = re.search(r"const K=(\{.*?\});\n", html)
    t = json.loads(m[1]) if m else {}
    say(t.get("first") == k["first_day"] and t.get("last") == k["last_day"] and t.get("total") == total, "tracker: same first day, last day and total")
    say(not re.search(r"(?:src|href)=|https?://|fetch\(|XMLHttp|import\(", html), "tracker: asks nothing from the internet")
    print("RESULT:", "all right" if not bad else f"{len(bad)} thing(s) wrong")
    print("Not checked here: how the page looks on your phone, and whether the plan suits your life.")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
