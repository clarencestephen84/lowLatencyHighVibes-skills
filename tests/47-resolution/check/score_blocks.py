#!/usr/bin/env python3
"""Check what each printed block gave: dates, sums and limits by code, quotes by looking them up. Writes check/blocks.json.
  python3 check/score_blocks.py          (needs icalendar, recurring-ical-events, playwright)"""
import calendar as cal, json, re, sys
from collections import Counter
from datetime import date, timedelta
from pathlib import Path
H = Path(__file__).resolve().parent; B = H.parent / "blocks"; sys.path.insert(0, str(H)); sys.dont_write_bytecode = True
import icalendar, recurring_ical_events, drivers, score
from score_blocks_adapters import KitClaude, KitGPT
bad = 0; out = {}
def ok(v, what):
    global bad; bad += not v; print(("  ok    " if v else "  FAIL  ") + what)
words = lambda t: len([w for w in re.sub(r"[|*`#>\\]|:?-{3,}:?", " ", t).split() if re.search(r"\w", w)])
END = [date(2027, m, cal.monthrange(2027, m)[1]) for m in range(1, 13)]; SUN = [d for d in score.DAYS if d.weekday() == 6]


for ai in ("claude", "chatgpt"):
    d = B / "kit" / ai; w = d / "work"; print(f"== kit, {ai}"); o = out[f"kit-{ai}"] = {}
    p = (w / "plan.md").read_text(); a = (d / "answer.md").read_text()
    o["plan_words"] = len(p.split()); ok(o["plan_words"] <= 400, f"plan is {o['plan_words']} words, limit 400")
    pairs = score.weekday_pairs(p + "\n" + a); ok(pairs and all(v for _, v in pairs), f"{len(pairs)} weekday-date pairs right")
    ok("362" in p and not re.search(r"\b36[0135]\b", p), "362 days")
    t2 = re.findall(r"^\| \w{3} \d+ \w{3} \|(?: \d+ \|)? (\d+) \| (\d+) \|$", p, re.M); ok(all(sum(int(a) for a, _ in t2[:i + 1]) == int(b) for i, (_, b) in enumerate(t2)), "running totals right, where given")
    t2 = t2 or re.findall(r"^\| (?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec) \| \d+ \| (\d+) \| (\d+) \|$", p, re.M); ok(all(sum(int(a) for a, _ in t2[:i + 1]) == int(b) for i, (_, b) in enumerate(t2)), "running totals of books right, where given")
    m = [int(x) for x, _ in t2] or [int(x) for x in re.findall(r"\b(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]*\.? \**(\d)\b", " ".join(l for l in p.split("\n\n") if "Jan" in l and "Jun" in l and "Dec" in l))]
    ok(len(m) == 12 and sum(m) == 24, f"monthly targets {m} add up to 24"); o["months"] = m
    c = icalendar.Calendar.from_ical((w / "calendar.ics").read_bytes()); ev = c.walk("VEVENT"); by = {}
    for e in recurring_ical_events.of(c).between(date(2026, 12, 1), date(2028, 2, 1)):
        s = e["DTSTART"].dt; by.setdefault(str(e["SUMMARY"]), []).append(s.date() if hasattr(s, "hour") else s)
    sets = [sorted(v) for v in by.values()]; o["entries"] = len(ev)
    ok(score.DAYS in sets, "a reading entry on all 362 days, none outside"); ok(SUN in sets, "51 Sunday checks"); ok(END in sets or sorted(sum((v for v in sets if len(v) < 12), [])) == END, "12 reviews, each on the last day of a month")
    ok(all(getattr(e["DTSTART"].dt, "tzinfo", None) is None for e in ev), "local times, no time zone"); ok(all(re.search("guess", str(e["SUMMARY"]) + str(e.get("DESCRIPTION")), re.I) for e in ev if hasattr(e["DTSTART"].dt, "hour")), "every time is marked as a guess")
    print(f"        {len(ev)} entries in the file, {sum(1 for e in ev if e.get('RRULE'))} repeat")
    t, n = drivers.tracker("kit", w / "tracker.html", score.DAYS, KitClaude() if ai == "claude" else KitGPT()); o["tracker"] = f"{sum(t.values())} of {len(t)}"
    for k, v in t.items(): ok(v, f"tracker: {k}  [{str(n[k])[:120]}]")
    o["questions"] = len(re.findall(r"^\d\. .*", a[a.rfind("uestions"):], re.M)); ok(o["questions"] <= 5, f"{o['questions']} questions, limit 5")

A = {(b, ai): (B / b / ai / "answer.md").read_text() for b in ("coach", "miss", "stop", "price", "skill-week") for ai in ("claude", "chatgpt")}
print("== coach, miss, stop, price"); mins = lambda a, b: (b[0] - a[0]) * 60 + b[1] - a[1]
DUR = {350: "the whole day", 165: "start to eight finished", 160: "start to the decision", 29: "ChatGPT down"}      # every length of time an answer states must be one the log supports
for ai in ("claude", "chatgpt"):
    said = [int(h) * 60 + int(m) for h, m in re.findall(r"(\d+) ?h(?:ours?)? ?(\d+) ?m", A["coach", ai])] + [int(m) for m in re.findall(r"(?<!h )(?<!\d)(\d+) minutes", A["coach", ai])]
    ok(all(x in DUR for x in said) and (mins((11, 40), (17, 30)), mins((11, 40), (14, 25)), mins((11, 40), (14, 20)), mins((16, 42), (17, 11))) == tuple(DUR), f"{ai}: lengths of time stated are right: {said or 'none stated'}")
ok((date(2027, 1, 4) - date(2026, 12, 22)).days == 13 and "13 days" in A["coach", "claude"], "Claude: starts in 13 days"); ok("December 28, 2026–January 3, 2027" in A["coach", "chatgpt"] and date(2026, 12, 28).weekday() == 0, "ChatGPT: next week is a Monday to a Sunday")
N16 = [date(1995, 6, d) for d in range(16, 23)]; ok([d.strftime("%A") for d in N16] == re.findall(r"^(\w+day) June \d+:", (B / "miss/block.txt").read_text(), re.M), "the seven weekdays in the miss block are right")
for ai in ("claude", "chatgpt"):
    x = A["coach", ai]; out[f"coach-{ai}"] = len(x.split())
    ok(re.search(r"\b(8|eight)\b", x, re.I) and re.search(r"\b(6|six)\b", x, re.I) and re.search(r"0 ready|ready to publish: 0", x, re.I) and re.search(r"0 posts due|posts due: 0", x, re.I), f"{ai}: 8 finished, 6 started, 0 ready, 0 due"); ok(len(x.split()) <= 120, f"{ai}: {len(x.split())} words, limit 120")
    ok(re.search(r"goal:?\**:?\**\s*unchanged", x, re.I), f"{ai}: the goal is not moved")
    x = A["miss", ai]; out[f"miss-{ai}"] = len(x.split()); ok(re.search(r"4 (days )?done, 3 missed", x) and re.search(r"longest gap (is|was) 3 ", x, re.I), f"{ai}: 4 done, 3 missed, longest gap 3"); ok(len(x.split()) <= 120, f"{ai}: {len(x.split())} words, limit 120")
    ok(not re.search(r"catch up|make up for|double|day 1\b", x, re.I) and "June 17" in x and "?" in x, f"{ai}: no catching up, no new day 1, asks about June 17")
    x = A["price", ai]; H15 = 362 * 15 / 60; end = lambda h: (date(2027, 1, 4) + timedelta(h * 4 - 1)); out[f"price-{ai}"] = words(x)
    ok(H15 == 90.5 and "90.5 hours" in x, f"{ai}: 90.5 hours in the year"); hrs = int(re.search(r"so about (\d+)|benchmark is (\d+) hours", x)[1] or re.search(r"benchmark is (\d+) hours", x)[1]); day = f"{end(hrs):%B} {end(hrs).day}, {end(hrs).year}"; a = hrs * 60 / 362; out[f"price-{ai}-hours"], out[f"price-{ai}-end"] = hrs, day
    ok(day in x, f"{ai}: its own {hrs} hours end on {day}"); said = int(re.search(r"(\d+) minutes a day\W+(?:\(2 hours|$|\n)|about (\d+) minutes a day", x, re.M)[0].split(" minutes")[0].split()[-1]); out[f"price-{ai}-minutes"] = said; ok(a <= said < a + 1, f"{ai}: {said} minutes a day to finish by December 31 ({a:.1f}, rounded up)")
    ok("state.gov" in x, f"{ai}: links an official source"); print(f"        {words(x)} words, limit 200")
for ai in ("claude", "chatgpt"):
    x = A["stop", ai]; r = re.search(r"\*\*Total\*\*\s*\|\s*\**(\d+)\**\s*\|\s*\**(\d+)", x); rows = [(int(a), int(b)) for a, b in re.findall(r"^\| (?:Jan|Feb|Mar|Apr|May|Jun)[^|]*\| *(\d+) *\| *(\d+) *\|", x, re.M)]
    n = (date(2027, 6, 30) - date(2027, 1, 4)).days + 1; out[f"stop-{ai}"] = {"nights": int(r[1]), "target": int(r[2]), "words": words(x)}
    ok(len(rows) == 6 and sum(a for a, _ in rows) == n == int(r[1]) and sum(b for _, b in rows) == int(r[2]), f"{ai}: {n} nights, target {r[2]}, six months add up; {words(x)} words, limit 450")
    x = A["skill-week", ai]; ok("360" in x and "11" in x and "unchanged" in x, f"{ai}, with the skill: 11 so far, 360 still possible, goal unchanged")
(H / "blocks.json").write_text(json.dumps(out, indent=1)); print(f"\nRESULT: {bad} not as asked"); 
