#!/usr/bin/env python3
"""Check a year-in-review page card by card: is every number on a card one that the code computed FOR THAT CARD?

  python3 check_cards.py index.html facts.json [share.png]
  python3 check_cards.py --self-test

facts.json is the list your own code wrote while it computed the numbers, never typed by hand:
  [{"card": "Busiest day", "shown": ["14 March", "1,204"], "value": 1204, "how": "rows per day, last part-day left out"}]
A card is a <section>, an <article>, or any element with class "card" or a data-card attribute.
A card is tied to a fact by data-card="Busiest day" or, without that, by the fact's name in the card's own words.
One card may be tied to several facts. A fact whose card is "*" holds what may stand on any card: the year, the period. A number that is right somewhere else but not for this card is reported as
ON THE WRONG CARD. Text outside every card may use any fact.
What it cannot see: two numbers swapped inside one card, a right number with a wrong label, numbers a script writes
later, numbers spelled as words, and numbers inside a picture.
Reads files only. Python standard library only. No network.
"""
import json, re, struct, sys, tempfile
from html.parser import HTMLParser
from pathlib import Path

NUM = re.compile(r"(?<![\w.])\d[\d,]*(?:\.\d+)?")
VOID = {"area", "base", "br", "col", "embed", "hr", "img", "input", "link", "meta", "source", "track", "wbr"}
STOP = {"the", "a", "an", "of", "and", "in", "by", "to", "per", "for", "this", "that", "all", "our", "my", "we", "with", "from"}


class Page(HTMLParser):
    def __init__(self):
        super().__init__(); self.stack, self.cards, self.loose, self.skip, self.here = [], [], [], 0, None

    def say(self, text):
        text = re.sub(r"\s+", " ", text).strip()
        if text and not self.skip:
            (self.here["text"] if self.here else self.loose).append(text)

    def handle_starttag(self, tag, attrs):
        a = {k: v or "" for k, v in attrs}
        opens = self.here is None and (tag in ("section", "article") or "data-card" in a or "card" in a.get("class", "").split())
        if opens and tag not in VOID:
            self.here = {"name": a.get("data-card", ""), "text": []}; self.cards.append(self.here)
        if tag in ("script", "style", "template"):
            self.skip += 1
        for k in ("alt", "aria-label"):
            if a.get(k):
                self.say(a[k])
        if tag not in VOID:
            self.stack.append((tag, opens))

    def handle_endtag(self, tag):
        if tag in ("script", "style", "template"):
            self.skip = max(0, self.skip - 1)
        while any(t == tag for t, _ in self.stack):
            t, opened = self.stack.pop()
            if opened:
                self.here = None
            if t == tag:
                break

    def handle_data(self, data):
        self.say(data)


def nums(s):
    return [x.replace(",", "").rstrip(".") for x in NUM.findall(str(s))]


def words(s):
    return {w.rstrip("s") for w in re.findall(r"[a-z]+", str(s).lower())} - STOP


def fact_nums(f):
    shown = f.get("shown", "")
    return {n for s in [f.get("value", "")] + (shown if isinstance(shown, list) else [shown]) for n in nums(s)}


def tie(card, facts):
    """The facts this card is about. Facts for "*" are added by check()."""
    if card["name"]:
        return [f for f in facts if str(f.get("card", "")).strip().lower() == card["name"].strip().lower()]
    have = words(" ".join(card["text"]))
    return [f for f in facts if words(f.get("card", "")) and words(f.get("card", "")) <= have]


def check(raw, facts, names=None):
    """names: optional list, one fact name per card in page order, for a page that has no data-card attributes."""
    p = Page(); p.feed(raw); p.close()
    if names:
        assert len(names) == len(p.cards), f"{len(names)} names for {len(p.cards)} cards"
        for c, n in zip(p.cards, names):
            c["name"] = n
    anywhere = {n for f in facts if f.get("card") == "*" for n in fact_nums(f)}
    every = {n for f in facts for n in fact_nums(f)}
    total, bad, untied = 0, [], []
    for i, c in enumerate(p.cards, 1):
        mine = tie(c, facts); ok = anywhere | {n for f in mine for n in fact_nums(f)}
        label = f"card {i} ({c['name'] or (c['text'] or ['empty'])[0][:40]})"
        found = [(n, t) for t in c["text"] for n in nums(t)]
        total += len(found)
        if found and not mine:
            untied.append(label)
        for n, t in found:
            if n not in ok:
                bad.append((n, label, "ON THE WRONG CARD" if n in every else "NO FACT", t[:80]))
    for t in p.loose:
        for n in nums(t):
            total += 1
            if n not in every:
                bad.append((n, "outside the cards", "NO FACT", t[:80]))
    return {"cards": len(p.cards), "total": total, "bad": bad, "untied": untied}


def picture(p):
    head = p.read_bytes()[:24] if p.is_file() else b""
    if head[:8] != b"\x89PNG\r\n\x1a\n":
        return f"! {p.name} is missing or is not a PNG"
    w, h = struct.unpack(">II", head[16:24])
    return f"{w} x {h} px" + ("" if min(w, h) >= 1000 else "   ! make the short side at least 1000 px")


def self_test():
    facts = [{"card": "Top complaint", "shown": ["623,580"], "value": 623580}, {"card": "Busiest day", "shown": ["24 February", "22,805"], "value": 22805}]
    page = '<main><section{a}><h2>Top complaint</h2><b>{x}</b></section><section{b}><h2>Busiest day</h2><b>{y}</b><p>24 February</p></section></main>'
    tests = []
    for how, a, b in (("tied by words", "", ""), ("tied by data-card", ' data-card="Top complaint"', ' data-card="Busiest day"')):
        good = check(page.format(a=a, b=b, x="623,580", y="22,805"), facts)
        swap = check(page.format(a=a, b=b, x="22,805", y="623,580"), facts)
        made = check(page.format(a=a, b=b, x="623,581", y="22,805"), facts)
        tests += [(f"right page passes, {how}", not good["bad"] and not good["untied"] and good["total"] == 3),
                  (f"two numbers swapped between cards fail, {how}", [x[2] for x in swap["bad"]] == ["ON THE WRONG CARD"] * 2),
                  (f"an invented number fails, {how}", [x[2] for x in made["bad"]] == ["NO FACT"])]
    lost = check('<section><h2>Mystery</h2><b>22,805</b></section>', facts)
    tests.append(("a card tied to no fact fails", bool(lost["untied"]) and len(lost["bad"]) == 1))
    for name, ok in tests:
        print(("pass  " if ok else "FAIL  ") + name)
    print(f"SELF-TEST {sum(ok for _, ok in tests)} of {len(tests)} passed")
    return all(ok for _, ok in tests)


def main():
    if sys.argv[1:] == ["--self-test"]:
        sys.exit(0 if self_test() else 1)
    if len(sys.argv) < 3:
        sys.exit(__doc__)
    page, facts = Path(sys.argv[1]), Path(sys.argv[2])
    for p in (page, facts):
        if not p.is_file():
            sys.exit(f"No such file: {p}")
    try:
        data = json.loads(facts.read_text(encoding="utf-8"))
    except ValueError as e:
        sys.exit(f"{facts.name} is not valid JSON: {e}")
    raw = page.read_text(encoding="utf-8")
    r = check(raw, data)
    print(f"CARDS     {r['cards']} on the page, {len(data)} facts on file")
    print(f"NUMBERS   {r['total']} on the page, {r['total'] - len(r['bad'])} match their own card, {len(r['bad'])} do not")
    for label in r["untied"]:
        print(f"  ? {label}: no fact has this card's name. Add data-card=\"the fact's name\"")
    for n, label, why, t in r["bad"][:60]:
        print(f"  ! {n}  {why}  {label}: {t}")
    if re.search(r"<script", raw, re.I):
        print("  note: numbers a script writes later are not seen here. Check those by eye.")
    outside = re.findall(r"""(?:src|href)\s*=\s*["'](https?://[^"']+)|url\(["']?(https?://[^"')]+)""", raw)
    print(f"OUTSIDE   {len(outside)} links or files from the internet")
    print("PHONE     " + ("viewport tag present" if re.search(r"name=[\"']?viewport", raw) else "! no viewport tag: phones will shrink the page"))
    if len(sys.argv) > 3:
        print("PICTURE   " + picture(Path(sys.argv[3])))
    print("RESULT    " + ("every number matches its own card" if not r["bad"] else f"{len(r['bad'])} number(s) to fix"))
    sys.exit(1 if r["bad"] else 0)


if __name__ == "__main__":
    main()
