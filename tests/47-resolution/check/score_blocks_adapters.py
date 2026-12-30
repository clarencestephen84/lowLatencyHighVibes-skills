"""How to press the buttons of the two trackers the free block made. Used by score_blocks.py and shots.py."""
import re
from datetime import date
import drivers


class KitGPT:
    """Week by week, one card for each day, buttons Done, Minimum and Empty."""
    def tick(s, pg, day): pg.locator("main article", has_text=re.compile(rf"{day:%b} {day.day}(?!\d)")).get_by_role("button", name="Done", exact=True).tap()
    def all(s, pg):
        res = {}
        while pg.locator("#prev").is_enabled(): pg.tap("#prev")
        while True:
            for lab, on in pg.eval_on_selector_all("main article", "a=>a.map(x=>[x.querySelector('strong').textContent,!!x.querySelector('.done[aria-pressed=true],.minimum[aria-pressed=true]')])"):
                m = re.search(r"([A-Z][a-z]{2}) (\d+)$", lab); res[date(2027, drivers.MON[m[1]], int(m[2]))] = on
            if not pg.locator("#next").is_enabled(): break
            pg.tap("#next")
        pg.tap("#now"); return res
    def count(s, pg): return int(re.search(r"(\d+) / 362 reading", pg.inner_text("#stats"))[1])


class KitClaude:
    """The clean re-run (22 Dec, 21:33): a Today card with Done, Minimum and Empty, and a month of day buttons whose labels carry the date and the mark."""
    def tick(s, pg, day):
        assert f"{day.day} {day:%B %Y}" in pg.inner_text("#todayLine"), "the page does not show this day as today"
        pg.tap('#choices [data-set="d"]')
    def all(s, pg):
        res = {}; start = pg.inner_text("#monthTitle")
        while pg.locator("#prevM").is_enabled(): pg.tap("#prevM")
        while True:
            for lab in pg.eval_on_selector_all("#month .day", "b=>b.map(x=>x.getAttribute('aria-label'))"):
                m = re.match(r"\w{3} (\d+) (\w{3}): ([^,]+)", lab)
                if m[3] != "outside the plan": res[date(2027, drivers.MON[m[2]], int(m[1]))] = m[3] in ("done", "minimum (5 min)")
            if not pg.locator("#nextM").is_enabled(): break
            pg.tap("#nextM")
        while pg.inner_text("#monthTitle") != start: pg.tap("#prevM")
        return res
    def count(s, pg): m = re.search(r"(\d+) done, (\d+) minimum", pg.inner_text("#stats")); return int(m[1]) + int(m[2])
