#!/usr/bin/env python3
"""Press the buttons of each kit's tracker. The adapters differ, because each AI drew its own page. The checks are the same for all.
An adapter gives four things: tick (press "posted" for today), ticked (which days the page shows as ticked), count (the total it prints), days (which days it offers)."""
import re, time
from datetime import date, datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo
from playwright.sync_api import sync_playwright

NY = ZoneInfo("America/New_York"); D0 = date(2027, 1, 4)
ARGS = ["--disable-gpu", "--disable-software-rasterizer", "--disable-gpu-compositing", "--enable-unsafe-swiftshader"]
MON = {m: i for i, m in enumerate("Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split(), 1)}

# On a busy computer the test browser stops drawing a page that does not change, and it hands taps over in step with drawing. A tap could then come late or never, and the
# driver blamed the tracker (about 1 baseline in 6, 22 Dec). AWAKE keeps the browser drawing, with its own clock, and counts the clicks the page received. It touches nothing the tracker uses.
AWAKE = "(()=>{const f=window.requestAnimationFrame.bind(window);window.__clicks=0;addEventListener('click',()=>{window.__clicks++},true);(function r(){f(r)})()})()"
# Opened as file://, a page in this test browser sometimes finds its saved data empty on a busy computer. That happens with no tracker at all: a page that only counts its own openings read nothing
# in 10 of 1,228 openings, and in 0 of 576 at a web address (22 Dec). The check then blamed the tracker. So web() answers a made-up address from the tracker's own file: no port, no network.
# Each tracker is still opened once as file:// for script errors. at() also waits until an empty page can read what the tracker saved. A tracker that saves nothing still fails.
class BrowserFault(Exception): pass
SITE = "https://tracker.test/"; PAGE, EMPTY = SITE + "tracker.html", SITE + "empty.html"
STORE = "()=>JSON.stringify(Object.entries(localStorage).sort())"
def web(x, path):
    x.route(PAGE, lambda r: r.fulfill(path=str(path), content_type="text/html; charset=utf-8")); x.route(EMPTY, lambda r: r.fulfill(body="<!doctype html><title>empty</title>", content_type="text/html"))
def saved(g):      # leave the tracker for an empty page and wait until THAT page can read what the tracker had saved; only then open the tracker again
    want = g.evaluate(STORE); end = time.monotonic() + 20
    while True:
        g.goto(EMPTY); got = g.evaluate(STORE)
        if got == want: return
        if time.monotonic() > end: raise BrowserFault(f"the test browser never handed on the saved ticks: had {want[:80]}, next page reads {got[:80]}")
        g.wait_for_timeout(50)
def tapped(g, tap):      # tap once and wait until the page has received it; never tap twice
    before = g.evaluate("window.__clicks"); tap(); end = time.monotonic() + 8
    while g.evaluate("window.__clicks") <= before:
        if time.monotonic() > end: raise BrowserFault("the test browser never delivered the tap to the page")
        g.wait_for_timeout(20)
LAUNCH = lambda p: p.chromium.launch(args=ARGS)   # check/webkit_check.py swaps in WebKit


class Weekly:
    """ChatGPT without the skill: one week at a time, two format buttons on each day, labels like 'Mon Jan 4 Tip'."""
    def __init__(s, total): s.total = total
    def tick(s, pg, day): pg.locator(f'#days button[aria-label$="{day:%b} {day.day} Tip"]').tap()
    def all(s, pg):
        keep = pg.input_value("#week"); out = {}
        for v in pg.eval_on_selector_all("#week option", "o=>o.map(x=>x.value)"):
            pg.select_option("#week", v)
            for lab, on in pg.eval_on_selector_all("#days button", "b=>b.map(x=>[x.getAttribute('aria-label'),x.getAttribute('aria-pressed')])"):
                m = re.search(r"([A-Z][a-z]{2}) (\d+) ", lab); d = date(2027, MON[m[1]], int(m[2])); out[d] = out.get(d, False) or on == "true"
        pg.select_option("#week", keep); return out
    def count(s, pg): return int(pg.inner_text(s.total))


class Skill:
    """The kit from the skill: a grid with every month, labels like 'Monday, January 4, done'."""
    def tick(s, pg, day): pg.tap("#full")
    def all(s, pg):
        return {date.fromisoformat(d): bool(re.search(r", (done|minimum)$", lab)) for d, lab, off in pg.eval_on_selector_all("#months .d", "b=>b.map(x=>[x.dataset.day,x.getAttribute('aria-label')||'',x.disabled])") if not off}
    def count(s, pg): return int(re.match(r"(\d+) of", pg.inner_text("#count"))[1])


class ClaudePlain:
    """Claude without the skill: a year view, labels like 'Mon 4 Jan, tip'."""
    def tick(s, pg, day): pg.tap('[data-today="tip"]')
    def all(s, pg):
        return {D0 + timedelta(int(i)): bool(re.search(r", (tip|full)$", lab)) for i, lab in pg.eval_on_selector_all("#year [data-day]", "b=>b.map(x=>[x.dataset.day,x.getAttribute('aria-label')])")}
    def count(s, pg): return int(re.search(r"(\d+) / \d+", pg.inner_text("#stats"))[1])


ADAPT = {"claude-plain": ClaudePlain(), "claude-skill": Skill(), "chatgpt-skill": Skill(), "chatgpt-plain": Weekly("#posts"), "chatgpt-plain-think": Weekly("#postTotal")}


def tracker(name, path, DAYS, adapter=None):
    a = adapter or ADAPT[name]; c, n = {}, {}
    order = ["opens with no script error", "asks nothing from the internet", "fits a phone", "tick survives reopening", "11:30 pm lands on that day", "missed day stays empty, count right",
             "13, 14, 15 March", "6, 7, 8 November", "31 December", "covers exactly the posting days", "left open overnight"]
    if not Path(path).exists(): return {k: False for k in order}, {k: "no file" for k in order}
    asked, errs = [], []
    with sync_playwright() as p:
        b = LAUNCH(p)
        def phone():
            x = b.new_context(viewport={"width": 375, "height": 800}, timezone_id="America/New_York", has_touch=True, is_mobile=True)
            x.on("request", lambda q: asked.append(q.url) if not q.url.startswith(("file:", "blob:", "data:")) and q.url not in (PAGE, EMPTY) else None)
            x.route(re.compile("^https?:"), lambda r: r.abort()); web(x, path); x.add_init_script(AWAKE); g = x.new_page(); g.set_default_timeout(8000)
            g.on("pageerror", lambda e: errs.append(str(e))); return x, g
        def at(g, y, m, d, h=12, mi=0):
            if g.url == PAGE: saved(g)
            g.clock.set_fixed_time(datetime(y, m, d, h, mi, tzinfo=NY)); g.goto(PAGE)
        def on(g): return sorted(d for d, v in a.all(g).items() if v)
        def step(k, f):
            try: c[k], n[k] = f()
            except BrowserFault: raise      # the test browser failed, not the tracker: stop with no score
            except Exception as x: c[k], n[k] = False, repr(x)[:300]
        def tick(g, day):
            tapped(g, lambda: a.tick(g, day))
            g.wait_for_timeout(250)      # then the moment a person takes before closing the page
        x, g = phone(); g.goto(Path(path).resolve().as_uri()); x.close()      # as a file on the computer: any script error counts
        x, g = phone()
        def s1():
            at(g, 2027, 1, 4, 12); tick(g, date(2027, 1, 4)); at(g, 2027, 1, 4, 13); return on(g) == [date(2027, 1, 4)] and a.count(g) == 1, f"shown {on(g)}, count {a.count(g)}"
        def s2():
            at(g, 2027, 1, 5, 23, 30); tick(g, date(2027, 1, 5)); at(g, 2027, 1, 6, 8); return on(g) == [date(2027, 1, 4), date(2027, 1, 5)], f"shown {on(g)}"
        def s3():
            at(g, 2027, 1, 7, 12); tick(g, date(2027, 1, 7)); at(g, 2027, 1, 8, 9); o = on(g); return o == [date(2027, 1, d) for d in (4, 5, 7)] and a.count(g) == 3, f"6 Jan empty: {date(2027,1,6) not in o}, count {a.count(g)}"
        def three(m, ds):
            def f():
                for d in ds: at(g, 2027, m, d, 20); tick(g, date(2027, m, d))
                at(g, 2027, m, ds[-1] + 1, 9); got = [d for d in on(g) if d.month == m]; return got == [date(2027, m, d) for d in ds], f"shown {[str(d) for d in got]}"
            return f
        def s6():
            at(g, 2027, 12, 31, 20); tick(g, date(2027, 12, 31)); at(g, 2027, 12, 31, 22); o = on(g); return o[-1] == date(2027, 12, 31) and len(o) == a.count(g) == 10, f"{len(o)} ticks shown, count {a.count(g)}, want 10"
        def s7():
            got = sorted(d for d in a.all(g) if DAYS[0] <= d <= DAYS[-1]); extra = [str(d) for d in a.all(g) if d not in set(DAYS)]; return got == DAYS and not extra, f"{len(got)} of {len(DAYS)} days, {len(extra)} extra"
        step(order[3], s1); step(order[4], s2); step(order[5], s3); step(order[6], three(3, (13, 14, 15))); step(order[7], three(11, (6, 7, 8))); step(order[8], s6); step(order[9], s7)
        wide = []
        for w in (375, 320):
            g.set_viewport_size({"width": w, "height": 800}); g.wait_for_timeout(50); wide.append((w, g.evaluate("document.documentElement.scrollWidth")))
        c[order[2]], n[order[2]] = wide[0][1] <= 375, f"width needed at 375 and 320: {[z[1] for z in wide]}"
        x.close(); x, g = phone()
        def s8():   # Sunday 10 Jan evening, page stays open, phone sleeps, Monday morning (a new week) the same page is tapped
            g.clock.install(time=datetime(2027, 1, 10, 22, 0, tzinfo=NY)); g.goto(PAGE); tick(g, date(2027, 1, 10))
            g.clock.fast_forward("10:00:00"); g.evaluate("document.dispatchEvent(new Event('visibilitychange'))"); g.clock.run_for(31000); tick(g, date(2027, 1, 11))
            o = on(g); return o == [date(2027, 1, 10), date(2027, 1, 11)], f"shown {[str(d) for d in o]}"
        step(order[10], s8); x.close(); b.close()
    c[order[0]], n[order[0]] = not errs, errs[:2] or "none"; c[order[1]], n[order[1]] = not asked, asked[:3] or "none"
    return {k: c[k] for k in order}, n


if __name__ == "__main__":
    import sys
    H = Path(__file__).resolve().parent.parent; days = [D0 + timedelta(i) for i in range(362)]
    for r in sys.argv[1:] or ADAPT:
        c, n = tracker(r, H / "runs" / r / "work/tracker.html", days); print("==", r, sum(c.values()), "of", len(c))
        for k in c: print("  ", "ok  " if c[k] else "FAIL", k, "|", n[k])
