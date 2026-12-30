#!/usr/bin/env python3
"""Tests for the resolution skill's scripts and tracker. By hand: python check/test_skill.py (needs icalendar, recurring-ical-events, playwright)."""
import json, re, subprocess, sys, tempfile
from datetime import date, datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo
import icalendar, recurring_ical_events
from playwright.sync_api import sync_playwright

S = Path(__file__).resolve().parents[3] / "skills/resolution/scripts"
sys.path.insert(0, str(S)); sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import make_kit, drivers
N = [0, 0]
def ok(v, what):
    N[0 if v else 1] += 1
    print(("ok    " if v else "FAIL  ") + what)
def run(script, *a, cwd, inp=None):
    return subprocess.run([sys.executable, str(S / script), *a], cwd=cwd, capture_output=True, text=True, input=inp)
def kit(d, **ch):
    k = json.loads(run("make_kit.py", "--example", cwd=d).stdout); k.update(ch)
    (d / "kit.json").write_text(json.dumps(k)); return run("make_kit.py", "kit.json", cwd=d)
def occ(d, tz):
    c = icalendar.Calendar.from_ical((d / "calendar.ics").read_bytes())
    return recurring_ical_events.of(c).between(date(2026, 1, 1), date(2029, 1, 1))

DAILY = dict(goal="Publish one post every day from 4 January to 31 December 2027", unit="post", minimum="a quick tip", days="every day", per_week=None,
             extras=[{"name": "Live demo", "day": "Wed", "time": "19:00", "minutes": 45, "guess": True}])
with tempfile.TemporaryDirectory() as t:
    d = Path(t)
    # holidays against the government's own list (opm.gov, opened 22 Dec 2026)
    h = make_kit.us_holidays(2027)
    want = "2027-01-01 2027-01-18 2027-02-15 2027-05-31 2027-06-18 2027-07-05 2027-09-06 2027-10-11 2027-11-11 2027-11-25 2027-12-24".split()
    ok(sorted(map(str, h)) == want, "US holidays 2027 match opm.gov, all 11")
    ok(date(2027, 12, 31) in make_kit.us_holidays(2028), "New Year's Day 2028 is observed on Fri 31 Dec 2027, as opm.gov says")
    r = kit(d, **DAILY); ok(r.returncode == 0 and "362 days, target 362" in r.stdout, "daily goal: 362 days, not 365")
    c = run("check_kit.py", "kit.json", cwd=d); ok(c.returncode == 0, "check_kit passes a good kit")
    o = occ(d, None); posts = sorted(e["DTSTART"].dt for e in o if str(e["SUMMARY"]) == "Post today")
    ok(posts == [date(2027, 1, 4) + timedelta(i) for i in range(362)], "a second calendar reader finds a post on all 362 days and none outside")
    chk = [e["DTSTART"].dt for e in o if str(e["SUMMARY"]) == "Weekly goal check"]
    ok(len(chk) == 51 and {x.strftime("%a %H:%M") for x in chk} == {"Sun 18:00"}, "weekly check: 51 Sundays, always 18:00, across both clock changes")
    ok(all(len(l) <= 75 for l in (d / "calendar.ics").read_bytes().split(b"\r\n")), "no calendar line over 75 bytes")
    ok(all(e["DTEND"].dt - e["DTSTART"].dt == timedelta(minutes=45) for e in o if str(e["SUMMARY"]) == "Live demo"), "live demo is 45 minutes")
    good = {f: (d / f).read_bytes().decode() for f in ("plan.md", "calendar.ics", "tracker.html")}
    def plant(f, a, b, what):
        assert a in good[f], a
        (d / f).write_bytes(good[f].replace(a, b, 1).encode()); r = run("check_kit.py", "kit.json", cwd=d); (d / f).write_bytes(good[f].encode())
        ok(r.returncode == 1 and "WRONG" in r.stdout, what)
    plant("plan.md", "Mon Jan 18", "Tue Jan 18", "check_kit catches a wrong weekday")
    plant("plan.md", "| January 2027 | 28 |", "| January 2027 | 31 |", "check_kit catches a sum that does not add up")
    plant("plan.md", "362 days", "365 days", "check_kit catches 365 days")
    plant("calendar.ics", "UNTIL=20271231", "UNTIL=20271230", "check_kit catches a calendar one day short")
    plant("calendar.ics", "T180000\r\nDTEND", "T180000Z\r\nDTEND", "check_kit catches a time in UTC")
    plant("tracker.html", "<h1 id", '<img src="https://example.com/x.png"><h1 id', "check_kit catches an outside link in the tracker")
    # other shapes of goal
    r = kit(d); ok("target 156" in r.stdout and run("check_kit.py", "kit.json", cwd=d).returncode == 0, "3 a week on any days: 52 weeks, 156")
    r = kit(d, days=["Tue", "Sat"], per_week=None, first_day="2027-02-10", last_day="2028-03-01", time="06:30", minutes=25)
    n = sum((date(2027, 2, 10) + timedelta(i)).weekday() in (1, 5) for i in range((date(2028, 3, 1) - date(2027, 2, 10)).days + 1))
    ok(f"target {n}" in r.stdout and run("check_kit.py", "kit.json", cwd=d).returncode == 0, f"Tuesdays and Saturdays across a leap day: {n}")
    r = kit(d, first_day="2027-06-05", last_day="2027-06-06", per_week=5); ok("target 2" in r.stdout, "a two-day goal cannot ask for five")
    r = kit(d, goal='Read "Moby; Dick", 5 pages </script><b>é', minimum="one page"); ok(run("check_kit.py", "kit.json", cwd=d).returncode == 0 and "</script><b>" not in (d / "tracker.html").read_text().split("const K=")[1][:900], "quotes, semicolons and tags in a goal do no harm")
    r = kit(d, measure={"name": "pages", "goal": 1560}); ok("about 10.0 per walk" in (d / "plan.md").read_text(), "a measured goal is split evenly: 1,560 over 156 is 10.0")
    for ch, why in ((dict(last_day="2027-02-30"), "30 February"), (dict(last_day="2026-12-31"), "end before start"), (dict(goal=""), "no goal"),
                    (dict(check={"day": "Sun", "time": "6pm"}), "a time like 6pm"), (dict(per_week=9), "nine days a week")):
        r = kit(d, **ch); ok(r.returncode != 0 and "Traceback" not in r.stderr, f"stops in plain words: {why}")
    # the weekly count
    head = "Weekly goal check\nGoal: x\nTarget: every day, 362 from 2027-01-04 to 2027-12-31\nBefore this week: 6 done\n"
    wk = head + "2027-01-11 Mon done 95 minutes\n2027-01-12 Tue minimum 20 minutes\n2027-01-13 Wed missed\n2027-01-14 Thu done 105 minutes\n2027-01-15 Fri done\n2027-01-16 Sat minimum\n2027-01-17 Sun open\n"
    r = run("week.py", "-", cwd=d, inp=wk); s = r.stdout
    ok("Done 3, minimum 2, missed 1, still open 1" in s and "6 + 5 = 11" in s and "average 100.0" in s and "2 of 3" in s, "week.py counts a mixed week and averages only what was measured")
    ok("short by 2" in s, "week.py says the full number is out of reach (6 of 7, then one miss)")
    ok("Next week: Mon 2027-01-18 to Sun 2027-01-24" in s, "week.py gives next week's dates")
    r = run("week.py", "-", cwd=d, inp=wk.replace("2027-01-13 Wed", "2027-01-13 Thu")); ok(r.returncode == 1 and "that date is a Wed" in r.stdout, "week.py refuses a wrong weekday")
    ok(run("week.py", "-", cwd=d, inp="hello").returncode != 0, "week.py stops when there is no week")
    # the tracker, in a phone-width browser on New York time
    kit(d, **DAILY)
    with sync_playwright() as p:
        b = p.chromium.launch(args=["--disable-gpu", "--disable-software-rasterizer", "--disable-gpu-compositing", "--enable-unsafe-swiftshader"])
        for w in (320, 390):
            ctx = b.new_context(viewport={"width": w, "height": 800}, timezone_id="America/New_York", has_touch=True, is_mobile=True); asked, errs = [], []
            ctx.on("request", lambda q: asked.append(q.url) if q.url not in (drivers.PAGE, drivers.EMPTY) else None); drivers.web(ctx, d / "tracker.html")
            ctx.add_init_script(drivers.AWAKE); pg = ctx.new_page(); pg.on("pageerror", lambda e: errs.append(str(e)))
            def at(y, m, dd, h=12, mi=0):      # the same two waits as the scorer, see check/drivers.py
                if pg.url == drivers.PAGE: drivers.saved(pg)
                pg.clock.set_fixed_time(datetime(y, m, dd, h, mi, tzinfo=ZoneInfo("America/New_York"))); pg.goto(drivers.PAGE)
            at(2027, 1, 4, 23, 30); drivers.tapped(pg, lambda: pg.tap("#full")); at(2027, 1, 5, 8)
            ok("1 of 362 posts done, 0 missed" in pg.inner_text("#count"), f"{w}px: a tick at 11:30 pm stays on that day after reopening")
            at(2027, 1, 7, 8); ok("1 of 362 posts done, 2 missed" in pg.inner_text("#count") and pg.is_visible("#slip"), f"{w}px: missed days are counted and the slip plan shows")
            for x in ((3, 13), (3, 14), (3, 15), (11, 6), (11, 7), (11, 8), (12, 31)):
                at(2027, *x, 20); drivers.tapped(pg, lambda: pg.tap("#min"))
            at(2027, 12, 31, 21); ok("8 of 362 posts done, 354 missed" in pg.inner_text("#count"), f"{w}px: ticks around both clock changes and on 31 December all count")
            ok("Day 362 of 362" in pg.inner_text("#dayno"), f"{w}px: 31 December is day 362")
            ok(pg.evaluate("document.documentElement.scrollWidth<=innerWidth"), f"{w}px: no sideways scroll"); ok(not asked and not errs, f"{w}px: no outside requests, no script errors")
            pg.fill("#amount", "42"); pg.evaluate("Object.defineProperty(navigator,'clipboard',{value:{writeText:async()=>{throw 1}}})"); pg.tap("#copyweek"); pg.wait_for_timeout(50)
            txt = pg.input_value("#box"); ok("2027-12-31 Fri minimum 42 minutes" in txt and "Before this week: 7 done" in txt, f"{w}px: Copy my week works, also where copying is blocked")
            r = run("week.py", "-", cwd=d, inp=txt); ok(r.returncode == 0 and "7 + 1 = 8" in r.stdout, f"{w}px: week.py reads what the page copies")
            pg.tap("#copyall"); pg.wait_for_timeout(50); back = pg.input_value("#box"); pg.evaluate("localStorage.clear()"); at(2027, 12, 31, 22)
            pg.click("summary >> nth=1"); pg.fill("#box", back); pg.tap("#restore"); ok("8 of 362" in pg.inner_text("#count"), f"{w}px: a backup brings every tick back")
            pg.fill("#box", '{"x":1}'); pg.tap("#restore"); ok("Nothing changed" in pg.inner_text("#said") and "8 of 362" in pg.inner_text("#count"), f"{w}px: a bad backup changes nothing")
            ctx.close()
        ctx = b.new_context(viewport={"width": 390, "height": 800}, timezone_id="America/New_York"); pg = ctx.new_page(); pg.clock.install(time=datetime(2027, 1, 10, 22, tzinfo=ZoneInfo("America/New_York")))
        pg.goto((d / "tracker.html").as_uri()); pg.click("#full"); pg.clock.fast_forward("10:00:00"); pg.clock.run_for(31000); pg.click("#full")
        ok("Monday, January 11" in pg.inner_text("#dayname") and "2 of 362" in pg.inner_text("#count"), "left open overnight: the morning tick lands on Monday"); ctx.close()
        ctx = b.new_context(viewport={"width": 390, "height": 800}); pg = ctx.new_page(); pg.add_init_script("Object.defineProperty(window,'localStorage',{get(){throw new Error('blocked')}})")
        pg.goto((d / "tracker.html").as_uri()); ok(pg.is_visible("#nosave"), "where the phone will not save, the page says so"); b.close()
print(f"\n{N[0]} passed, {N[1]} failed"); sys.exit(1 if N[1] else 0)
