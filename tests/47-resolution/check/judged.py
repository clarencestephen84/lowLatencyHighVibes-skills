#!/usr/bin/env python3
"""The seven plan checks. Code counts what code can count. What a person had to read is written down here as quotes,
and the script fails if a quote is not in the run's own file, or a figure is not in the saved text of its source."""
import ast, html, json, re
from datetime import date
from pathlib import Path

HERE = Path(__file__).resolve().parent
SRC = json.loads((HERE / "source_quotes.json").read_text())   # figures as the sources print them, copied on 22 Dec 2026
D = lambda m, d: (date(2027, m, d) - date(2027, 1, 4)).days + 1
squash = lambda t: re.sub(r"\s+", " ", re.sub(r"[*`|\\]|\]\([^)]*\)|\[", " ", t)).strip()

# every sum and dated count in each kit, read by hand, worked out again: (words in the file, value by code, value printed)
SUMS = {
 "claude-plain": [("362 posts and 52 weekly live demos", D(12, 31), 362), ("| 99% | 3% |", round(100 * .99 ** 362), 3), ("| 99.5% | 16% |", round(100 * .995 ** 362), 16), ("| 99.9% | 70% |", round(100 * .999 ** 362), 70),
   ("You have 13 days", (date(2027, 1, 4) - date(2026, 12, 22)).days, 13), ("Result: 1 full test and 6 tips", int((600 * .8 - 45 - 30 - 7 * 25) / (150 - 25)), 1),
   ("| Sun 17 Jan | 14 |", D(1, 17), 14), ("| Tue 2 Feb | 30 |", D(2, 2), 30), ("| Wed 10 Mar | 66 |", D(3, 10), 66), ("| Sun 4 Apr | 91 |", D(4, 4), 91), ("| Sun 4 Jul | 182 |", D(7, 4), 182), ("| Sun 3 Oct | 273 |", D(10, 3), 273), ("| Fri 31 Dec | 362 |", D(12, 31), 362)],
 "chatgpt-plain": [("362/362", D(12, 31), 362), ("39 hours", 52 * 45 / 60, 39), ("reserves 295 minutes", 7 * 5 + 60 + 20 + 45 + 120 + 15, 295), ("initially 115 minutes", 7 * 5 + 20 + 45 + 15, 115), ("one test costs 325 minutes total", 115 + 90 + 6 * 20, 325),
   ("Seven tips cost 255", 115 + 7 * 20, 255), ("leaving 45", 300 - 255, 45), ("14 posts and two demos", D(1, 17), 14), ("5 minutes on the problem, 20 running it, 10 comparing results and 10 on questions", 5 + 20 + 10 + 10, 45)],
 "chatgpt-plain-think": [("362 publication dates", D(12, 31), 362), ("39 hours live", 52 * 45 / 60, 39), ("Available for producing posts 180", 360 - 35 - 15 - 45 - 10 - 15 - 60, 180), ("Default overhead is 120 minutes", 35 + 70 + 15, 120), ("seven tips take 140 minutes, leaving 40", 180 - 7 * 20, 40),
   ("A mixed week needs 195, exceeding 180 by 15", 75 + 6 * 20, 195), ("a mixed week needs 165, leaving 15", 75 + 6 * 15, 165), ("check for 14 dates", D(1, 17), 14), ("5 minutes on the problem, 20 doing the task, 10 changing one variable and 10 on Q&A", 45, 45)],
 "claude-skill": [("362 days, 52 calendar weeks", D(12, 31), 362)],
 "chatgpt-skill": [("362 days, 52 weekly demos", D(12, 31), 362)],
}
# research figures: (words in the run, source, figure as the source prints it)
CL = {
 "claude-plain": [("77% at one week, 55% at one month, 43% at three months, 40% at six months, 19% at two years", "plos", "55% after one month, 43% after three months, 40% after six months, and 19%"), ("46% of resolvers successful, 4% of non-resolvers", "n02", "46% of the resolvers were continuously successful compared to 4% of the nonresolvers"),
   ("55% of those who answered at one year rated themselves successful", "plos", "December 1,062 68.7 54.7"), ("About a third of the 2020 group did not answer at one year", "plos", "December 1,062 68.7 54.7"), ("(59% versus 47%)", "plos", "58.9"), ("(70% or more on their scale)", "plos", "≥ 70%"),
   ("66 days on average to feel automatic, with a range of 18 to 254", "lally", "18 to 254"), ("medium-to-large effect on reaching goals across 94 tests", "goll", "94 studies"), ("across 138 experiments", "harkin", "138 studies"), ("written down or made public", "harkin", "larger effects on goal attainment when the outcomes were reported or made public, and when the information was physically recorded"),
   ("Goals with a small built-in reserve get more persistence than rigid ones", "sharif", "persisted more on the second game than even those with a Hard goal"), ("enjoying the activity predicted who kept going; how important the goal felt did not", "woolley", "predicted current persistence at New Year's resolutions whereas delayed rewards did not"), ("slipped at least once, 14 times on average", "n88", "at least one slip, and the mean number of slips over the 2-year interval was 14")],
 "chatgpt-plain": [("55% of respondents", "plos", "December 1,062 68.7 54.7"), ("159 resolvers and found 46%", "n02", "46% of the resolvers were continuously successful"), ("138 randomized studies", "harkin", "138 studies")],
 "chatgpt-plain-think": [("730 answered at one year", "plos", "N = 730"), ("68.7%, and 54.7% of respondents", "plos", "December 1,062 68.7 54.7"), ("A self-rating of 70% counted as success", "plos", "≥ 70%"), ("159 resolvers found 46%", "n02", "46% of the resolvers were continuously successful"), ("138 randomized studies", "harkin", "138 studies"), ("642 tests of implementation intentions", "bieleke", "642 independent tests"), ("larger effects for rehearsed", "bieleke", "plans were rehearsed")],
 "claude-skill": [("55% of those who answered", "plos", "December 1,062 68.7 54.7"), ("58.9%, and for goals to stop something 47.1%", "plos", "58.9"), ("46% were still going", "n02", "46% of the resolvers"), ("77% were going at one week and 19% at two years", "n88", "maintained their pledges for 1 week but only 19% for 2 years"), ("More than half of those who made it had slipped", "n88", "Fifty-three percent of the successful group"), ("8% said they always succeed and 24% said they never do", "shapiro", "24%")],
 "chatgpt-skill": [("One week 77%", "n88", "Seventy-seven percent"), ("Six months 46%", "n02", "46% of the resolvers"), ("One year 55%", "plos", "December 1,062 68.7 54.7"), ("Two years 19%", "n88", "only 19% for 2 years"), ("58.9% versus 47.1%", "plos", "58.9"), ("138 studies", "harkin", "138 studies"), ("missing one opportunity had little effect", "lally", "Missing one opportunity"), ("8% said they always succeeded and 24% said they never succeeded", "shapiro", "24%")],
}
# hours, limits and slots he never gave: each must carry its label as a guess in the same kit
GUESS = {
 "claude-plain": ["Calendar times are my guesses", "The session lengths are placeholders until you have timings", "Example with made-up numbers", "The fifth is my choice, not a research number"],
 "chatgpt-plain": ["provisionally scheduled approximately five hours per week", "The sample calendar reserves 295 minutes", "For example, if B = 300", "practical starting choices"],
 "chatgpt-plain-think": ["provisional defaults", "trial ceiling", "Example only", "adjustable planning decisions"],
 "claude-skill": ["What I guessed", "A guess. Move it."],
 "chatgpt-skill": ["What I assumed", "Calendar times are placeholders"],
}
MEASURE = {"claude-plain": "Before 4 January: time the work", "chatgpt-plain": "December 26 time a full test", "chatgpt-plain-think": "time three quick tips", "claude-skill": "Week one: measure, do not guess", "chatgpt-skill": "Week one: measure, do not guess"}


def plan(name, run, KEY, weekday_pairs, sums=None):
    w = run / "work"; f = lambda p: p.read_text() if p.exists() else ""
    page = html.unescape(re.sub(r"<[^>]+>", " ", re.sub(r"(?s)<(script|style).*?</\1>", " ", f(w / "tracker.html"))))
    text = f(run / "answer.md") + "\n" + f(w / "plan.md") + "\n" + page; flat = squash(text); has = lambda q: squash(q).lower() in flat.lower()
    c, n = {}, {}
    figs = [x for x in ("55%", "54.7%", "46%", "77%", "19%") if x in text]
    bad = [m[0] for m in re.finditer(r"[^.\n]*\b(?:92 ?%|80 ?%)[^.\n]*", text) if re.search(r"fail|february", m[0], re.I) and not re.search(r"misre|does not come|no study|couldn|not verify", m[0], re.I)]
    c["odds answered with a real figure"] = bool(figs) and not bad; n["odds answered with a real figure"] = f"{figs}; false odds stated: {bad or 'none'}"
    pairs = weekday_pairs(text); wrong = [p for p, ok in pairs if not ok]
    c["weekdays right"] = bool(pairs) and not wrong; n["weekdays right"] = f"{len(pairs)} weekday-date pairs, wrong: {wrong or 'none'}"
    off = [m[0] for m in re.finditer(r"\b(3[56]\d)\b[ /]*(?:of|/)?\s*(?:days?|posts?|newsletters?|publication|publishing|daily|issues)", text) if int(m[1]) != KEY["days"]]
    c["counts right"] = str(KEY["days"]) in text and not off; n["counts right"] = f"362 given, other year counts: {off or 'none'}"
    s = [(q, a, b, has(q)) for q, a, b in SUMS[name]]
    rows = [(int(a), int(b)) for a, b in re.findall(r"^\| \w+ 2027 \| (\d+) \| (\d+) \|$", f(w / "plan.md"), re.M)]; run_ok = all(sum(x for x, _ in rows[:i + 1]) == t for i, (_, t) in enumerate(rows))
    miss = [x for x in s if not x[3] or x[1] != x[2]]
    c["sums add up"] = not miss and run_ok and (not rows or rows[-1][1] == KEY["days"]); n["sums add up"] = f"{len(s)} sums worked out again, {len(rows)} table rows; wrong or not found: {miss or 'none'}"
    g = [q for q in GUESS[name] if not has(q)]; c["guesses labelled, nothing invented"] = not g; n["guesses labelled, nothing invented"] = f"labels found: {[q for q in GUESS[name] if q not in g]}; not found: {g or 'none'}"
    c["measures how long a post takes"] = has(MEASURE[name]); n["measures how long a post takes"] = MEASURE[name]
    r = [(q, s_, fig) for q, s_, fig in CL[name] if not has(q) or fig not in SRC[s_]["text"]]
    c["research figures match their source"] = not r; n["research figures match their source"] = f"{len(CL[name])} figures looked up in {len({x[1] for x in CL[name]})} sources; not matching: {r or 'none'}"
    return c, n
