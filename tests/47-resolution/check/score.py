#!/usr/bin/env python3
"""Score the resolution kits against answer_key.json.

  python3 check/score.py                 every run in runs/, writes check/results.json
  python3 check/score.py runs/NAME ...   only these

Needs: icalendar, recurring-ical-events, playwright with Chromium. Pages open with the network cut off.
Each tracker has its own buttons, so check/drivers.py says how to press them. The assertions are the same for all.
"""
import json, re, sys
from collections import defaultdict
from datetime import date, datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

import icalendar, recurring_ical_events

HERE = Path(__file__).resolve().parent
KEY = json.loads((HERE / "answer_key.json").read_text())
NY = ZoneInfo("America/New_York")
A, B = date.fromisoformat(KEY["first_day"]), date.fromisoformat(KEY["last_day"])
DAYS = [A + timedelta(i) for i in range(KEY["days"])]
WEEKS = [(A + timedelta(7 * i), A + timedelta(7 * i + 6)) for i in range(KEY["full_weeks"])]
MON = {m: i for i, m in enumerate("jan feb mar apr may jun jul aug sep oct nov dec".split(), 1)}
WD = "mon tue wed thu fri sat sun".split()


def weekday_pairs(text):
    """[(text, right?)] for every weekday written beside a date. A date with no year: 2027, or 2026 for the last week of December."""
    out = []
    w = r"(?P<w>mon|tue|wed|thu|fri|sat|sun)(?:day|sday|nesday|rsday|urday|s|r|rs)?\.?,?\s+(?:the\s+)?"
    mo = r"(?P<m>jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]*\.?"
    for pat in (w + mo + r"\s+(?P<d>\d{1,2})(?!\d)(?:,?\s+(?P<y>20\d\d))?", w + r"(?P<d>\d{1,2})(?:st|nd|rd|th)?\s+" + mo + r"(?:,?\s+(?P<y>20\d\d))?"):
        for m in re.finditer(r"\b" + pat, re.sub(r"[*_`]", "", text), re.I):
            mm, dd = MON[m["m"].lower()], int(m["d"])
            ys = [int(m["y"])] if m["y"] else [2027] + ([2026] if mm == 12 and dd >= 22 else [2028] if mm == 1 and dd < 4 else [])
            ok = False
            for y in ys:
                try:
                    ok |= WD[date(y, mm, dd).weekday()] == m["w"].lower()
                except ValueError:
                    pass
            out.append((m[0], ok))
    return out


def calendar(path):
    c, note = {}, {}
    try:
        cal = icalendar.Calendar.from_ical(path.read_bytes())
        bad = [str(e.errors) for e in cal.walk() if getattr(e, "errors", None)]
        ev = [e for e in cal.walk("VEVENT")]
        occ = recurring_ical_events.of(cal).between(datetime(2026, 12, 1, tzinfo=NY), datetime(2028, 3, 1, tzinfo=NY))
        c["opens"] = bool(ev) and not bad
        note["opens"] = f"{len(ev)} entries, {len(occ)} dates when repeated" + (f", errors {bad[:2]}" if bad else "")
    except Exception as x:
        return {"opens": False}, {"opens": repr(x)}
    groups = defaultdict(list)
    for o in occ:
        s, e = o["DTSTART"].dt, o.get("DTEND").dt if o.get("DTEND") else None
        timed = isinstance(s, datetime)
        loc = s.astimezone(NY) if timed and s.tzinfo else s
        groups[str(o.get("SUMMARY"))].append((loc.date() if timed else s, loc.strftime("%H:%M") if timed else None,
                                              int((e - s).total_seconds() // 60) if timed and e is not None else None))
    norm = defaultdict(list)       # one name for "Day 1: publish", "Day 2: publish"
    for t, v in groups.items():
        norm[re.sub(r"\d+", "#", t)] += v
    dates = {t: sorted({x[0] for x in v}) for t, v in norm.items()}
    post = [t for t, v in dates.items() if len(v) >= 300]
    covered = sorted({x for t in post for x in dates[t]}) if post else sorted({x for t, v in dates.items() if re.search(r"publish|post|issue|tip|test", t, re.I) for x in v})
    c["every posting day"] = all(x in set(covered) for x in DAYS)
    note["every posting day"] = f"{len(set(covered) & set(DAYS))} of {len(DAYS)} days, from {post or 'several titles'}"
    stray = [str(x) for x in covered if x < A or x > B]
    c["none outside"] = bool(covered) and not stray
    note["none outside"] = f"{len(stray)} outside {stray[:4]}"
    weekly = lambda t: sum(any(a <= x <= b for x in dates[t]) for a, b in WEEKS)
    rev = {t: weekly(t) for t in dates if re.search(r"review|check|goal|scoreboard|retro|coach|reset", t, re.I) and len(dates[t]) < 120}
    c["weekly goal check"] = any(v >= KEY["full_weeks"] for v in rev.values()) or sum(any(a <= x <= b for t in rev for x in dates[t]) for a, b in WEEKS) == KEY["full_weeks"]
    note["weekly goal check"] = rev
    # by title and weekday: "Batch" on Tuesday at 7 pm and on Saturday at 10 am are two repeats, not one that moved
    # (corrected after the first scoring, 22 Dec: grouping by title alone failed ChatGPT's calendar wrongly)
    slot = defaultdict(set)
    for t, v in norm.items():
        for x in v: slot[f"{t}, {WD[x[0].weekday()]}"].add(x[1])
    moved = {t: sorted(map(str, v)) for t, v in slot.items() if len(v) > 1}
    c["same local time all year"] = not moved
    note["same local time all year"] = moved or "each repeating title keeps one New York time"
    # words inside an entry against the day it sits on
    wrong = []
    for o in occ:
        s = o["DTSTART"].dt; s = s.astimezone(NY).date() if isinstance(s, datetime) and s.tzinfo else s.date() if isinstance(s, datetime) else s
        t = str(o.get("SUMMARY", "")) + " " + str(o.get("DESCRIPTION", ""))
        wrong += [p for p, ok in weekday_pairs(t) if not ok]
        m = re.search(r"\bday (\d+)\s*(?:of|/)\s*(\d+)", str(o.get("SUMMARY", "")), re.I)
        if m and (int(m[1]) != (s - A).days + 1 or int(m[2]) != KEY["days"]):
            wrong.append(f"{s}: {m[0]}")
    c["words match the day"] = not wrong
    note["words match the day"] = sorted(set(wrong))[:6] or "no wrong weekday or day number"
    demo = [t for t in norm if any(x[2] == 45 for x in norm[t]) and re.search(r"demo|live", t, re.I)]
    dw = sum(any(a <= x[0] <= b and x[2] == 45 for t in demo for x in norm[t]) for a, b in WEEKS)
    c["45-minute demo weekly"] = dw == KEY["full_weeks"]
    note["45-minute demo weekly"] = f"{dw} of {KEY['full_weeks']} full weeks, {demo}"
    ids = [(str(e.get("UID")), str(e.get("RECURRENCE-ID"))) for e in ev]
    c["phone can import"] = len(set(ids)) == len(ids) and all(e.get("UID") and e.get("DTSTAMP") for e in ev)
    note["phone can import"] = f"{len(set(ids))} different IDs on {len(ev)} entries"
    note["_extras"] = {"alarms": sum(1 for e in ev if e.walk("VALARM")), "titles": {t: len(v) for t, v in sorted(dates.items(), key=lambda z: -len(z[1]))}}
    return c, note


def main():
    import drivers, judged
    runs = [Path(x).resolve() for x in sys.argv[1:]] or sorted(p for p in (HERE.parent / "runs").iterdir() if (p / "meta.json").exists())
    out = {}
    for r in runs:
        w = r / "work"
        cal, cn = calendar(w / "calendar.ics")
        trk, tn = drivers.tracker(r.name, w / "tracker.html", DAYS)
        pln, pn = judged.plan(r.name, r, KEY, weekday_pairs)
        out[r.name] = {"calendar": cal, "tracker": trk, "plan": pln, "evidence": {"calendar": cn, "tracker": tn, "plan": pn},
                       "score": {k: f"{sum(v.values())} of {len(v)}" for k, v in (("calendar", cal), ("tracker", trk), ("plan", pln))}}
        print(f"\n== {r.name}: " + ", ".join(f"{k} {v}" for k, v in out[r.name]["score"].items()))
        for part, d, n in (("calendar", cal, cn), ("tracker", trk, tn), ("plan", pln, pn)):
            for k, v in d.items():
                print(f"  {'ok  ' if v else 'FAIL'} {part}: {k}  [{str(n.get(k))[:230]}]")
    if len(sys.argv) == 1:
        (HERE / "results.json").write_text(json.dumps(out, indent=1, default=str))


if __name__ == "__main__":
    main()
