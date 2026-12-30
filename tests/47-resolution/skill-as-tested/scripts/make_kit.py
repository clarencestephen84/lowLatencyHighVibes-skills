#!/usr/bin/env python3
"""Turn kit.json into plan.md, calendar.ics and tracker.html. Every date and sum is worked out here, not by the AI.

  python3 make_kit.py --example > kit.json     a filled example to edit
  python3 make_kit.py kit.json                 writes the three files beside kit.json

Standard Python only (3.8+). Reads kit.json and tracker_template.html. Writes three files. Uses no network.
"""
import json, re, sys, uuid
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

DAY = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]
FULL = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
EXAMPLE = {
    "goal": "Walk 20 minutes on 3 days every week until December 31, 2027",
    "minimum": "5 minutes around the block",
    "unit": "walk", "first_day": "2027-01-04", "last_day": "2027-12-31",
    "days": "any", "per_week": 3,
    "time": None, "minutes": None,
    "measure": {"name": "minutes", "goal": None},
    "first_week": "Change nothing yet. Write down how many minutes each walk took.",
    "check": {"day": "Sun", "time": "18:00", "minutes": 10, "guess": True},
    "extras": [], "if_then": [["it is raining at lunch", "I walk the stairs for 5 minutes"], ["I get home after 8 pm", "I do the minimum before I sit down"]],
    "slip": "One missed day changes nothing. Do the minimum on the next day. Do not double up.",
    "person": None, "holidays": "us", "watch": [],
    "unknown": ["how long a walk really takes", "who to tell"],
}


def stop(msg):
    sys.exit("kit.json: " + msg)


def d(s, name):
    try:
        return date.fromisoformat(s)
    except Exception:
        stop(f"{name} must be a real date like 2027-01-04, not {s!r}")


def clock(s, name):
    if not re.fullmatch(r"([01]\d|2[0-3]):[0-5]\d", s or ""):
        stop(f"{name} must be a 24-hour time like 18:00, not {s!r}")
    return int(s[:2]), int(s[3:])


def weekday(s, name):
    key = str(s)[:3].title()
    if key not in DAY:
        stop(f"{name} must be a day of the week, not {s!r}")
    return DAY.index(key)


def nice(x, year=False):
    return f"{FULL[x.weekday()]}, {x.strftime('%B')} {x.day}" + (f", {x.year}" if year else "")


def short(x):
    return f"{DAY[x.weekday()]} {x.strftime('%b')} {x.day}"


def ampm(s):
    h, m = clock(s, "time")
    return f"{(h - 1) % 12 + 1}:{m:02d} {'am' if h < 12 else 'pm'}"


def span(a, b):
    return [a + timedelta(i) for i in range((b - a).days + 1)]


def us_holidays(year):
    """Federal holidays by the rule in the law; a fixed date on a weekend moves to the Friday or Monday."""
    def nth(month, wd, n):
        first = date(year, month, 1)
        return first + timedelta((wd - first.weekday()) % 7 + 7 * (n - 1))
    def fixed(month, day):
        x = date(year, month, day)
        return x - timedelta(1) if x.weekday() == 5 else x + timedelta(1) if x.weekday() == 6 else x
    last_may = date(year, 5, 31)
    return {fixed(1, 1): "New Year's Day", nth(1, 0, 3): "Martin Luther King Jr. Day", nth(2, 0, 3): "Washington's Birthday",
            last_may - timedelta(last_may.weekday()): "Memorial Day", fixed(6, 19): "Juneteenth", fixed(7, 4): "Independence Day",
            nth(9, 0, 1): "Labor Day", nth(10, 0, 2): "Columbus Day", fixed(11, 11): "Veterans Day", nth(11, 3, 4): "Thanksgiving",
            fixed(12, 25): "Christmas Day"}


def load(path):
    k = json.loads(Path(path).read_text(encoding="utf-8"))
    for need in ("goal", "minimum", "first_day", "last_day", "days", "check"):
        if not k.get(need):
            stop(f"'{need}' is missing. Ask the user; do not make it up.")
    a, b = d(k["first_day"], "first_day"), d(k["last_day"], "last_day")
    if b < a:
        stop("last_day is before first_day")
    if (b - a).days > 800:
        stop("longer than 800 days: plan one year at a time")
    if k["days"] == "every day":
        wds = list(range(7))
    elif k["days"] == "any":
        wds = None
        if not 1 <= int(k.get("per_week") or 0) <= 7:
            stop("with days 'any', per_week must be 1 to 7")
    else:
        wds = sorted({weekday(x, "days") for x in k["days"]})
    k["_a"], k["_b"], k["_wds"] = a, b, wds
    k["_planned"] = [] if wds is None else [x for x in span(a, b) if x.weekday() in wds]
    # weeks run Monday to Sunday; the first and last can be short
    weeks, x = [], a
    while x <= b:
        e = min(b, x + timedelta(6 - x.weekday()))
        n = (e - x).days + 1
        weeks.append((x, e, min(int(k["per_week"]), n) if wds is None else sum(p.weekday() in wds for p in span(x, e))))
        x = e + timedelta(1)
    k["_weeks"], k["_total"] = weeks, sum(w[2] for w in weeks)
    return k


def months(k):
    """Target per calendar month. For 'any' days, a week's target counts in the month its last day falls in."""
    out = {}
    if k["_wds"] is None:
        for a, e, n in k["_weeks"]:
            out[(e.year, e.month)] = out.get((e.year, e.month), 0) + n
    else:
        for p in k["_planned"]:
            out[(p.year, p.month)] = out.get((p.year, p.month), 0) + 1
    assert sum(out.values()) == k["_total"]
    return out


def reviews(k):
    out = []
    for x in span(k["_a"], k["_b"]):
        if (x + timedelta(1)).month != x.month or x == k["_b"]:
            out.append(x)
    return out


# ---------- calendar ----------
def esc(s):
    return str(s).replace("\\", "\\\\").replace(";", "\\;").replace(",", "\\,").replace("\n", "\\n")


def fold(line):
    raw, out = line.encode("utf-8"), []
    while len(raw) > 73:
        cut = 73
        while raw[cut] & 0xC0 == 0x80:
            cut -= 1
        out.append(raw[:cut].decode("utf-8"))
        raw = b" " + raw[cut:]
    return "\r\n".join(out + [raw.decode("utf-8")])


def event(title, note, first, last=None, at=None, minutes=None, wds=None, alarm=None):
    """One entry. Times have no zone on purpose: 18:00 stays 18:00 where the phone is, before and after a clock change."""
    uid = uuid.uuid5(uuid.NAMESPACE_URL, f"resolution|{title}|{first}|{at}")
    L = ["BEGIN:VEVENT", f"UID:{uid}@resolution-kit", "DTSTAMP:" + datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")]
    if at:
        h, m = clock(at, title)
        s = datetime(first.year, first.month, first.day, h, m)
        L += [s.strftime("DTSTART:%Y%m%dT%H%M00"), (s + timedelta(minutes=minutes or 15)).strftime("DTEND:%Y%m%dT%H%M00")]
        until = last and last.strftime("%Y%m%d") + "T235959"
    else:
        L += [first.strftime("DTSTART;VALUE=DATE:%Y%m%d"), (first + timedelta(1)).strftime("DTEND;VALUE=DATE:%Y%m%d"), "TRANSP:TRANSPARENT"]
        until = last and last.strftime("%Y%m%d")
    if last and last > first:
        L.append("RRULE:FREQ=WEEKLY;BYDAY=" + ",".join(DAY[w][:2].upper() for w in wds) + ";UNTIL=" + until)
    L += ["SUMMARY:" + esc(title), "DESCRIPTION:" + esc(note)]
    if alarm is not None and at:
        L += ["BEGIN:VALARM", "ACTION:DISPLAY", "DESCRIPTION:" + esc(title), f"TRIGGER:-PT{alarm}M" if alarm else "TRIGGER:PT0M", "END:VALARM"]
    return L + ["END:VEVENT"]


def first_on(a, b, wds):
    return next((x for x in span(a, b) if x.weekday() in wds), None)


def calendar(k):
    a, b, L = k["_a"], k["_b"], ["BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//resolution-kit//EN", "CALSCALE:GREGORIAN", "METHOD:PUBLISH", "X-WR-CALNAME:" + esc("My resolution")]
    guess = lambda e: "\nThe day and time are a guess. Move this to suit you." if e.get("guess") else ""
    if k["_wds"] is not None and k["_planned"]:
        L += event(f"{k.get('unit', 'session').capitalize()} today", f"{k['goal']}\nBad day: {k['minimum']}", k["_planned"][0], k["_planned"][-1], k.get("time"), k.get("minutes"), k["_wds"], 0)
    c = k["check"]
    w = weekday(c["day"], "check day")
    f = first_on(a, b, [w])
    if f:
        L += event("Weekly goal check", "Open the tracker, tap Copy my week, paste it to your AI and say: weekly goal check." + guess(c), f, b, c["time"], c.get("minutes", 10), [w], 0)
    h, m = clock(c["time"], "check time")   # on a day that has both, the monthly review follows the weekly check
    after = min(h * 60 + m + int(c.get("minutes", 10)), 23 * 60 + 44)
    for r in reviews(k):
        L += event("Monthly review: keep, shrink or change", "Read the plan once. Decide one thing.", r, None, f"{after // 60:02d}:{after % 60:02d}", 15, None, 0)
    for e in k.get("extras") or []:
        w = weekday(e["day"], e["name"])
        f = first_on(a, b, [w])
        if f:
            L += event(e["name"], (e.get("note") or "") + guess(e), f, b, e["time"], e["minutes"], [w], 15)
    return "\r\n".join(fold(x) for x in L + ["END:VCALENDAR"]) + "\r\n"


# ---------- plan ----------
def watch(k):
    out = {}
    if k.get("holidays") == "us":
        for y in range(k["_a"].year, k["_b"].year + 2):
            out.update({x: n for x, n in us_holidays(y).items() if k["_a"] <= x <= k["_b"]})
    for w in k.get("watch") or []:
        out[d(w["date"], "watch date")] = w["name"]
    return dict(sorted(out.items()))


def plan(k):
    a, b, unit = k["_a"], k["_b"], k.get("unit", "session")
    wk = k["_weeks"]
    c = k["check"]
    P = ["# My resolution, on one page", "", f"**{k['goal']}**", "", f"**On a bad day:** {k['minimum']}. It counts.", "",
         f"From {nice(a, True)} to {nice(b, True)}: {(b - a).days + 1} days, {len(wk)} calendar weeks, **{k['_total']} {unit}{'' if k['_total'] == 1 else 's'}** in all.", ""]
    P += ["## Week one: measure, do not guess", "", k.get("first_week") or f"Do it, and write down how long each {unit} took. Set your times after this week.", ""]
    if k.get("unknown"):
        P += ["Not known yet, so not in this plan as facts:"] + [f"- {u}" for u in k["unknown"]] + [""]
    P += ["## Targets", "", f"| Month | {unit.capitalize()}s | Total so far |", "|---|---:|---:|"]
    run = 0
    for (y, m), n in months(k).items():
        run += n
        P.append(f"| {date(y, m, 1).strftime('%B %Y')} | {n} | {run} |")
    if k["_wds"] is None:
        P += ["", f"{k['per_week']} a week, on any days. A week counts in the month it ends in."]
    m = k.get("measure") or {}
    if m.get("goal"):
        P += ["", f"To reach {m['goal']:,} {m['name']}: about {m['goal'] / k['_total']:.1f} per {unit}, if every one happens."]
    P += ["", "## If this, then that", ""] + [f"- **If** {i}, **then** {t}." for i, t in k.get("if_then") or []]
    P += ["", "## When I miss a day", "", k.get("slip") or "Do the minimum on the next day. Do not double up. One missed day is a day, not a verdict.", ""]
    P += ["## Checks", "", f"- Every {FULL[weekday(c['day'], 'check day')]} at {ampm(c['time'])}: the weekly goal check, {c.get('minutes', 10)} minutes." + (" (A guess. Move it.)" if c.get("guess") else ""),
          "- End of each month: keep, shrink or change. Dates: " + ", ".join(short(r) for r in reviews(k)) + ".",
          f"- The person I tell: {k.get('person') or '________________'}"]
    for e in k.get("extras") or []:
        P.append(f"- Every {FULL[weekday(e['day'], e['name'])]} at {ampm(e['time'])}: {e['name']}, {e['minutes']} minutes." + (" (A guess. Move it.)" if e.get("guess") else ""))
    hits = [(x, n) for x, n in watch(k).items() if k["_wds"] is None or x in set(k["_planned"])]
    if hits:
        P += ["", "## Days to plan early", "", ", ".join(f"{short(x)} ({n})" for x, n in hits) + "."]
    return "\n".join(P) + "\n"


def tracker(k):
    t = (Path(__file__).resolve().parent / "tracker_template.html").read_text(encoding="utf-8")
    c = k["check"]
    data = {"goal": k["goal"], "minimum": k["minimum"], "unit": k.get("unit", "session"), "first": k["first_day"], "last": k["last_day"],
            "weekdays": k["_wds"], "perWeek": k.get("per_week") if k["_wds"] is None else None, "total": k["_total"],
            "measure": (k.get("measure") or {}).get("name") or "minutes", "slip": k.get("slip") or "Do the minimum today. Do not double up.",
            "check": f"{FULL[weekday(c['day'], 'check day')]}, {ampm(c['time'])}",
            "id": str(uuid.uuid5(uuid.NAMESPACE_URL, k["goal"] + k["first_day"]))[:8]}
    return t.replace("/*KIT*/null", json.dumps(data, ensure_ascii=False).replace("<", "\\u003c"))


def main():
    if len(sys.argv) == 2 and sys.argv[1] == "--example":
        print(json.dumps(EXAMPLE, indent=1)); return
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    k, out = load(sys.argv[1]), Path(sys.argv[1]).resolve().parent
    for name, text in (("plan.md", plan(k)), ("calendar.ics", calendar(k)), ("tracker.html", tracker(k))):
        with open(out / name, "w", encoding="utf-8", newline="") as f:
            f.write(text)
    print(f"{nice(k['_a'], True)} to {nice(k['_b'], True)}: {(k['_b'] - k['_a']).days + 1} days, target {k['_total']}.")
    print("Months add up: " + " + ".join(str(n) for n in months(k).values()) + f" = {k['_total']}")
    print("Wrote plan.md, calendar.ics, tracker.html. Now run check_kit.py on the same kit.json.")


if __name__ == "__main__":
    main()
