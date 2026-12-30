#!/usr/bin/env python3
"""Real phone-width screenshots of the trackers. The page is opened Sunday 10 Jan 2027 at 10 pm, six of seven days ticked, left open, and looked at on Monday at 8 am.
  python3 check/shots.py      writes check/shots/*.png (needs playwright). No network."""
import json, re, sys
from datetime import date, datetime, timedelta
from pathlib import Path
H = Path(__file__).resolve().parent; sys.path.insert(0, str(H)); sys.dont_write_bytecode = True
import drivers, score_blocks_adapters as SB
from playwright.sync_api import sync_playwright
NY = drivers.NY; O = H / "shots"; I = H.parent
JOBS = {"plain-claude": (I / "runs/claude-plain", drivers.ADAPT["claude-plain"]), "plain-chatgpt": (I / "runs/chatgpt-plain", drivers.ADAPT["chatgpt-plain"]),
        "kit-claude": (I / "blocks/kit/claude", SB.KitClaude()), "kit-chatgpt": (I / "blocks/kit/chatgpt", SB.KitGPT())}
held = {}
with sync_playwright() as p:
    b = p.chromium.launch(args=drivers.ARGS)
    for name, (run, a) in JOBS.items():
        x = b.new_context(viewport={"width": 390, "height": 1190 if name.startswith('kit') else 760}, device_scale_factor=3, timezone_id="America/New_York", has_touch=True, is_mobile=True); x.route(re.compile("^https?:"), lambda r: r.abort()); drivers.web(x, run / "work/tracker.html"); x.add_init_script(drivers.AWAKE); g = x.new_page()
        url = drivers.PAGE; g.clock.install(time=datetime(2027, 1, 4, 21, 0, tzinfo=NY)); g.goto(url)
        for i in range(7):
            d = date(2027, 1, 4) + timedelta(i)
            if i: drivers.saved(g); g.clock.set_system_time(datetime(2027, 1, 4 + i, 21, 0, tzinfo=NY)); g.goto(url)
            if i not in (2,): drivers.tapped(g, lambda: a.tick(g, d)); g.wait_for_timeout(250)
        if name.startswith("kit"):      # the kit picture: Sunday evening, the week with the ticks on screen
            held[name] = a.count(g); g.locator("#week" if name == "kit-claude" else "main article >> nth=0").evaluate("e=>scrollTo(0,e.getBoundingClientRect().top+scrollY-(e.id=='week'?70:120))"); g.wait_for_timeout(150)
            g.screenshot(path=str(O / f"{name}.png")); print("shot", name, held[name], "ticks", g.evaluate("new Date().toString()")); x.close(); continue
        g.clock.fast_forward("11:00:00"); g.evaluate("document.dispatchEvent(new Event('visibilitychange'))"); g.clock.run_for(31000); g.evaluate("scrollTo(0,0)"); g.wait_for_timeout(150)
        g.screenshot(path=str(O / f"{name}.png")); held[name] = a.count(g); print("shot", name, held[name], "ticks", g.evaluate("new Date().toString()")); x.close()
    b.close()
(O / "ticks.json").write_text(json.dumps(held))
