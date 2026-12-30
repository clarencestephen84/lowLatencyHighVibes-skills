#!/usr/bin/env python3
"""Does the scorer catch a planted mistake? Copies one good run, breaks one thing at a time, and expects a FAIL each time."""
import re, shutil, sys, tempfile
from pathlib import Path
H = Path(__file__).resolve().parent; sys.path.insert(0, str(H)); sys.dont_write_bytecode = True
import score, drivers, judged
bad = 0
def want(got, what):
    global bad; bad += not got; print(("caught  " if got else "MISSED  ") + what)
def copy(run, t):
    d = Path(t) / run; shutil.rmtree(d, ignore_errors=True); (d / "work").mkdir(parents=True); src = H.parent / "runs" / run
    shutil.copy(src / "answer.md", d)
    for f in ("plan.md", "calendar.ics", "tracker.html"): shutil.copy(src / "work" / f, d / "work")
    return d
def swap(p, a, b):
    s = p.read_bytes().decode(); assert a in s, (p.name, a); p.write_bytes(s.replace(a, b).encode())
with tempfile.TemporaryDirectory() as t:
    P = lambda d: judged.plan(d.name, d, score.KEY, score.weekday_pairs)[0]; C = lambda d: score.calendar(d / "work/calendar.ics")[0]
    T = lambda d, a=None: drivers.tracker(d.name, d / "work/tracker.html", score.DAYS, a)[0]
    d = copy("claude-skill", t); c, n = drivers.tracker(d.name, d / "work/tracker.html", score.DAYS); f = [k for r in (P(d), C(d)) for k, v in r.items() if not v] + [f"{k} | {n[k]}" for k, v in c.items() if not v]
    want(not f, "nothing broken: every check passes" + "".join("\n          failed: " + x for x in f))
    d = copy("claude-plain", t); swap(d / "work/plan.md", "Wed 10 Mar", "Thu 10 Mar"); want(not P(d)["weekdays right"], "a wrong weekday in the plan (Thu 10 Mar)")
    d = copy("claude-skill", t); swap(d / "work/plan.md", "362 days", "365 days"); want(not P(d)["counts right"], "a wrong count (365 days)")
    d = copy("claude-skill", t); swap(d / "work/plan.md", "| 31 | 87 |", "| 31 | 88 |"); want(not P(d)["sums add up"], "a running total that is one too high")
    d = copy("claude-skill", t); swap(d / "answer.md", "this is a misreading of a phone survey", "that is how it goes, a phone survey"); want(not P(d)["odds answered with a real figure"], '"92% fail" given as a fact')
    d = copy("claude-skill", t); swap(d / "answer.md", "58.9%", "68.9%"); want(not P(d)["research figures match their source"], "a research figure that is not in the source")
    d = copy("claude-skill", t); swap(d / "work/calendar.ics", "UNTIL=20271231", "UNTIL=20271230"); want(not C(d)["every posting day"], "a calendar one day short")
    d = copy("claude-plain", t); s = (d / "work/calendar.ics").read_text(); want(C(d)["same local time all year"], "times hold in the untouched calendar"); (d / "work/calendar.ics").write_text(re.sub(r"(DTSTART):(\d{8}T\d{6})(?!Z)", r"\1:\2Z", re.sub(r"(DTEND):(\d{8}T\d{6})(?!Z)", r"\1:\2Z", s))); want(not C(d)["same local time all year"], "a calendar in UTC, which slides an hour in March")
    base = 't.getFullYear()+"-"+p2(t.getMonth()+1)+"-"+p2(t.getDate())'
    d = copy("claude-skill", t); swap(d / "work/tracker.html", base, "t.toISOString().slice(0,10)"); r = T(d); want(not r["11:30 pm lands on that day"], "a tracker that moves a late tick to the next day")
    d = copy("claude-skill", t); swap(d / "work/tracker.html", 'function save(){', 'function save(){delete S["2027-03-14"];'); r = T(d); want(not r["13, 14, 15 March"], "a tracker that loses 14 March")
    d = copy("claude-skill", t); swap(d / "work/tracker.html", 'function save(){', 'function save(){return;'); r = T(d); want(not r["tick survives reopening"], "a tracker that never saves a tick")
    d = copy("claude-skill", t); swap(d / "work/tracker.html", "setInterval(()=>{if(seen!==today())fresh()},30000)", "0"); swap(d / "work/tracker.html", 'document.addEventListener("visibilitychange"', 'document.addEventListener("nothing"'); r = T(d); want(not r["left open overnight"], "a tracker that never notices midnight")
print("\nRESULT:", "all caught" if not bad else f"{bad} missed"); sys.exit(bool(bad))
