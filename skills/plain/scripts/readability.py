#!/usr/bin/env python3
"""Measure how hard a text is to read, before and after a rewrite. Standard library only.

Usage:
  python3 readability.py FILE                   figures for one file
  python3 readability.py BEFORE AFTER           before and after, side by side
  python3 readability.py --facts BEFORE AFTER   also list every number, date and money
                                                amount in BEFORE that is missing from AFTER,
                                                and any that are new in AFTER
  add --grade 8 to be told whether AFTER meets a target grade level

What it prints
  Grade level         Flesch-Kincaid: 0.39 x (words / sentences) + 11.8 x (syllables / words) - 15.59.
                      About the US school grade needed to follow the text. 8 is a common target.
  Sentence figures    average length, and the share of sentences over 25 words.
  Passive voice       an estimate: a form of "to be" followed by a past participle.
  Stock phrases       worn phrases and habits that make text sound machine-written.

How it counts (so you know what the figures can and cannot tell you)
  Words      runs of letters. Figures, money, dates, times, phone numbers, web and email
             addresses are left out of the word and syllable counts in both files.
  Sentences  split at . ! ? and at line breaks. A bullet is its own sentence. A line with
             no end punctuation that is six words or fewer, or all capitals, is a heading
             and is left out. Paragraphs broken across lines at a fixed width are rejoined.
  Syllables  counted by rule, not from a dictionary: groups of vowels, minus silent
             endings (-e, -es, -ed), plus split vowel pairs (-ia-, -io-, -ua-), with a short
             list of exceptions. Checked against the CMU Pronouncing Dictionary it gets
             92.6% of 121,686 words exactly right. The misses are mostly names and rare
             words, off by one syllable, so everyday prose fares better than that.
             Read grade levels to the nearest whole grade, not to the decimal.
  Passive    misses some (irregular verbs not on its list) and over-counts some
             ("is tired"). Use it to compare two versions, not as an exact count.
  --facts    compares figures, not meaning. "21 days" survives even if the rewrite
             changed what the 21 days run from. Read the sentences it prints.
"""
import re
import sys

# ---------------------------------------------------------------- stock phrases
STOCK_PHRASES = [
    "delve", "navigate the complexities", "navigating the", "it's important to note",
    "it is important to note", "it's worth noting", "it is worth noting", "important to remember",
    "in today's", "rest assured", "seamless", "leverage", "furthermore", "moreover",
    "in conclusion", "in summary", "to summarize", "crucial", "robust", "streamline",
    "elevate", "empower", "unlock", "foster", "tapestry", "ever-evolving", "ever-changing",
    "game-changer", "at the end of the day", "when it comes to", "we understand that",
    "i hope this helps", "hope this helps", "let me know if", "feel free to", "hesitate to",
    "thank you for your understanding", "thank you for your cooperation", "we appreciate your",
    "we value", "what you need to know", "the bottom line", "key takeaways", "in a nutshell",
    "dive in", "deep dive", "testament to", "plays a crucial role", "a wide range of",
    "peace of mind", "we're here to help", "we are here to help",
]
HABITS = [
    ("em dash used as a pause", r"\s?—\s?|\s–\s|\s--\s"),
    ("not just X but Y", r"\bnot (?:just|only|merely)\b[^.!?\n]{1,60}\bbut\b"),
    ("whether you're X or Y", r"\bwhether you(?:'re|’re| are)\b[^.!?\n]{1,60}\bor\b"),
    ("emoji or tick symbol", r"[\U0001F300-\U0001FAFF\u2600-\u27BF\u2B50\u2B55]"),
]
OPENERS = r"^(sure|certainly|of course|absolutely|here(?:'s| is| are)|below is|i(?:'ve| have) (?:rewritten|simplified|put)|this is (?:a|the) (?:plain|simpl|rewrit)|plain[- ](?:language|english) version)"
CLOSERS = r"(let me know|hope this helps|feel free to|happy to (?:help|adjust|revise)|would you like me|i can also|if you(?:'d| would) like(?: me)?,? i)"
TRIPLE = r"\b((?:[\w$'’-]+ ){0,3}[\w$'’-]+), ((?:[\w$'’-]+ ){0,3}[\w$'’-]+),? (?:and|or) ((?:[\w$'’-]+ ){0,2}[\w$'’-]+)"

# ---------------------------------------------------------------- text handling
MONTHS = {m: i + 1 for i, m in enumerate(
    ["january", "february", "march", "april", "may", "june", "july", "august",
     "september", "october", "november", "december"])}
MONTHS.update({k[:3]: v for k, v in list(MONTHS.items())})
MONTHS["sept"] = 9
MONTH_RE = r"(?:Jan(?:uary)?|Feb(?:ruary)?|Mar(?:ch)?|Apr(?:il)?|May|Jun(?:e)?|Jul(?:y)?|Aug(?:ust)?|Sep(?:t(?:ember)?)?|Oct(?:ober)?|Nov(?:ember)?|Dec(?:ember)?)"
URL_RE = r"(?:https?://\S+|\b[\w.+-]+@[\w-]+(?:\.[\w-]+)+|\b[\w-]+(?:\.[\w-]+)*\.(?:com|org|net|gov|edu|example|io|co|uk|us)\b(?:/\S*)?)"
PHONE_RE = r"(?:\+?1[ .-])?\(?\b\d{3}\)?[ .-]\d{3}[ .-]\d{4}\b"
TIME_RE = r"\b\d{1,2}(?::\d{2})?\s?(?:a\.m\.?|p\.m\.?|am\b|pm\b)|\b\d{1,2}:\d{2}\b"
BULLET_RE = r"^\s*(?:[-*•–·]+|\d{1,2}[.)]|\(?[a-zA-Z0-9]{1,2}\)|#+|>)\s+"
ABBREVIATIONS = ["a.m.", "p.m.", "e.g.", "i.e.", "etc.", "vs.", "mr.", "mrs.", "ms.", "dr.",
                 "no.", "inc.", "ltd.", "co.", "st.", "ave.", "u.s.", "sec.", "para.", "approx."]


def read(path):
    try:
        with open(path, encoding="utf-8-sig") as f:
            return f.read()
    except OSError as e:
        sys.exit(f"Cannot read {path}: {e.strerror}. Check the file name and try again.")


# "February 12, 2027 — Submit Form PE-2 ..." on a line of its own is a label, not the first
# line of a wrapped paragraph, however long it is. (Added 2026-12-22, see findings.md.)
DATE_LABEL_RE = r"^" + MONTH_RE + r" \d{1,2}, \d{4} [—–-] "


def units(text):
    """Split text into (unit, is_heading) pairs: sentences, bullets and headings, in order."""
    lines, out = text.replace("\r", "").split("\n"), []
    # A file is treated as hard-wrapped (line breaks inside sentences) when no line is
    # over 100 characters and at least 3 long lines stop mid-sentence.
    def runs_on(i):
        return bool(len(lines[i].strip()) >= 55 and not re.search(r"[.!?:]$", lines[i].strip())
                    and i + 1 < len(lines) and lines[i + 1].strip() and not re.match(BULLET_RE, lines[i + 1]))
    wrapped_file = max((len(l) for l in lines), default=0) <= 100 and sum(runs_on(i) for i in range(len(lines))) >= 3
    joined = []
    for i, raw in enumerate(lines):
        line = raw.strip()
        if not line:
            joined.append("")
            continue
        if wrapped_file and joined and joined[-1] and not re.match(BULLET_RE, raw) \
                and not re.match(DATE_LABEL_RE, joined[-1]) \
                and (len(lines[i - 1].strip()) >= 55 or line[0].islower()) and not re.search(r":$", joined[-1]):
            joined[-1] += " " + line          # a paragraph that was hard-wrapped
        else:
            joined.append(line)
    for line in joined:
        line = re.sub(BULLET_RE, "", line)
        line = re.sub(r"[*_`#]+", "", line).strip()
        if not line:
            continue
        safe = line
        for ab in ABBREVIATIONS:
            safe = re.sub(r"(?<![A-Za-z])" + re.escape(ab), lambda m: m.group(0).replace(".", "\x00"), safe, flags=re.I)
        safe = re.sub(r"(?<=\d)\.(?=\d)", "\x00", safe)
        safe = re.sub(URL_RE, lambda m: m.group(0).replace(".", "\x00"), safe)
        parts = re.split(r"(?<=[.!?])[\"')\]”’]*\s+(?=[\"'(\[“‘$]?[A-Z0-9])", safe)
        for p in parts:
            p = p.replace("\x00", ".").strip()
            if not p:
                continue
            no_stop = not re.search(r"[.!?:;,][\"')\]”’]*$", p)
            heading = no_stop and (len(word_list(p)) <= 6 or p.upper() == p)
            out.append((p, heading))
    return out


def word_list(sentence):
    s = re.sub(URL_RE, " ", sentence)
    s = re.sub(PHONE_RE, " ", s)
    s = re.sub(TIME_RE, " ", s)
    s = re.sub(r"\(s\)", "s", s)
    s = re.sub(r"\S*\d\S*", " ", s)           # anything with a digit in it
    return re.findall(r"[A-Za-z]+(?:['’][A-Za-z]+)*", s)


SYLLABLE_EXCEPTIONS = {
    "the": 1, "people": 2, "area": 3, "areas": 3, "idea": 3, "ideas": 3, "create": 2, "created": 3,
    "creates": 2, "hundred": 2, "business": 2, "businesses": 3, "something": 2, "sometimes": 2,
    "someone": 2, "therefore": 2, "thereafter": 3, "everyone": 3, "everything": 3, "every": 2,
    "didnt": 2, "doesnt": 2, "isnt": 2, "wasnt": 2, "hasnt": 2, "havent": 2, "wouldnt": 2,
    "couldnt": 2, "shouldnt": 2, "mustnt": 2, "neednt": 2, "arent": 1, "werent": 1,
    "being": 2, "doing": 2, "going": 2, "seeing": 2, "paid": 1, "said": 1, "queue": 1,
    "evening": 2, "naked": 2, "wicked": 2, "sacred": 2, "beloved": 3, "used": 1, "based": 1,
    "does": 1, "goes": 1, "anyone": 3, "anything": 3, "somewhere": 2, "elsewhere": 2,
    "whereas": 2, "herein": 2, "hereby": 2, "thereof": 2, "notwithstanding": 4,
    "residential": 4, "reliable": 4, "science": 2, "quiet": 2, "client": 2, "clients": 2,
    "diet": 2, "poem": 2, "real": 1, "really": 2, "usual": 3, "usually": 4, "via": 2,
}


def syllables(word):
    w = re.sub(r"[^a-z]", "", word.lower())
    if not w:
        return 0
    if w in SYLLABLE_EXCEPTIONS:
        return SYLLABLE_EXCEPTIONS[w]
    v = re.sub(r"y(?=[aeiou])", "j", w)                 # y before a vowel acts as a consonant
    n = len(re.findall(r"[aeiouy]+", v))
    if re.search(r"[^aeiouy]e$", v) and not re.search(r"[^aeiouyl]le$", v):
        n -= 1                                          # silent final e (take, while), not table
    elif re.search(r"[^aeiouy]es$", v) and not re.search(r"(?:[sxzcg]|ch|sh)es$", v) \
            and not re.search(r"[^aeiouyl]les$", v):
        n -= 1                                          # silent -es (takes, rules), not prices
    elif re.search(r"[^aeiouytd]ed$", v) and not re.search(r"[^aeiouyl]led$", v):
        n -= 1                                          # silent -ed (received), not accepted
    m = re.search(r"^(.*[^aeiouy]e)(?:ly|ment|ments|ful|fully|less|ness)$", v)
    if m and not re.search(r"[^aeiouyl]le$", m.group(1)) and len(re.findall(r"[aeiouy]+", m.group(1))) > 1:
        n -= 1                                          # silent e inside (statement, completely)
    n += len(re.findall(r"(?<![tscgx])i[ao]", v))       # medi-a, peri-od, not -tion
    n += len(re.findall(r"(?<![qg])ua", v))             # annu-al, not quality
    n += len(re.findall(r"eo(?!u)|iu|uou", v))          # vide-o, medi-um, continu-ous
    if len(v) > 5 and re.search(r"[^aeiou]ier$|iest$|iet", v):
        n += 1                                          # earli-er, soci-ety
    if v.endswith("ism"):
        n += 1
    return max(n, 1)


BE = r"(?:am|is|are|was|were|be|been|being|isn't|aren't|wasn't|weren't)"
IRREGULAR = ("given taken made paid sent known done held kept left lost met put read set shown sold "
             "told written seen found built bought brought caught chosen drawn driven eaten fallen "
             "forgotten frozen gotten hidden hit hurt laid led let meant overdue run said spent "
             "stolen sworn taught thought thrown understood withdrawn won worn born borne begun "
             "broken cut dealt felt forbidden grown heard owed spoken split spread struck sued").split()
PASSIVE_RE = re.compile(
    r"\b" + BE + r"\b(?:\s+(?:not|also|so|then|still|now|never|always|\w+ly)){0,2}\s+"
    r"(\w{2,}ed|" + "|".join(IRREGULAR) + r")\b", re.I)
NOT_PARTICIPLES = {"need", "feed", "speed", "indeed", "proceed", "exceed", "succeed", "red", "bed", "hundred"}


def passives(sentence):
    return [m.group(0) for m in PASSIVE_RE.finditer(sentence) if m.group(1).lower() not in NOT_PARTICIPLES]


def measure(text):
    us = units(text)
    sents = [u for u, heading in us if not heading and word_list(u)]
    counts = [len(word_list(s)) for s in sents]
    words = sum(counts)
    syl = sum(syllables(w) for s in sents for w in word_list(s))
    n = len(sents)
    longest = max(sents, key=lambda s: len(word_list(s))) if sents else ""
    passive = [(s, passives(s)) for s in sents if passives(s)]
    return {
        "words": words, "sentences": n, "headings_left_out": sum(1 for _, h in us if h),
        "syllables": syl,
        "grade": round(0.39 * words / n + 11.8 * syl / words - 15.59, 1) if n and words else None,
        "avg_sentence_words": round(words / n, 1) if n else None,
        "long_sentences": sum(1 for c in counts if c > 25),
        "long_share": round(100 * sum(1 for c in counts if c > 25) / n) if n else None,
        "longest_words": max(counts) if counts else 0, "longest": longest,
        "passive_sentences": len(passive),
        "passive_share": round(100 * len(passive) / n) if n else None,
        "passive_examples": [p[0] for _, p in passive],
    }


def _key_words(item):
    stop = {"the", "and", "for", "you", "your", "our", "with", "that", "this", "any", "will", "not", "from"}
    return {re.sub(r"(es|s)$", "", w) for w in re.findall(r"[a-z]{3,}", item.lower()) if w not in stop}


def stock_hits(text, source=None):
    """Return (phrase hits, habit hits, three-item lists). Each hit is (label, excerpt)."""
    low = text.lower().replace("’", "'")
    flat = re.sub(r"\s+", " ", text)
    def excerpt(start, end, s=flat):
        a, b = max(0, start - 30), min(len(s), end + 30)
        return ("..." if a else "") + s[a:b].strip() + ("..." if b < len(s) else "")
    phrases, habits, triples = [], [], []
    lowflat = flat.lower().replace("’", "'")
    for p in STOCK_PHRASES:
        for m in re.finditer(r"(?<![a-z])" + re.escape(p), lowflat):
            phrases.append((p, excerpt(m.start(), m.end())))
    for label, rx in HABITS:
        for m in re.finditer(rx, flat, re.I):
            habits.append((label, excerpt(m.start(), m.end())))
    src_words = _key_words(source) if source is not None else None
    for line, _ in units(text):
        for m in re.finditer(TRIPLE, line):
            items = [m.group(1), m.group(2), m.group(3)]
            if re.match(r"\d", m.group(2)):
                continue                                # a year after a date, not a list item
            if re.match(r"(?:or|and|nor|including|such|which|who|that|but|so|then|if|when|as|because|we|you|it|they|this|please)\b", m.group(2), re.I):
                continue                                # a clause, not a list
            inherited = src_words is not None and all(_key_words(i) & src_words or not _key_words(i) for i in items)
            triples.append(("list of three" + (" (items are in the original)" if inherited else ""),
                            m.group(0).strip(), inherited))
    us = [u for u, _ in units(text)]
    first, last = (us[0], us[-1]) if us else ("", "")
    opener = bool(re.search(OPENERS, first.strip().lower().replace("’", "'")))
    closer = bool(re.search(CLOSERS, last.lower().replace("’", "'")))
    return {"phrases": phrases, "habits": habits, "triples": triples,
            "first_line": first, "last_line": last, "added_intro": opener, "added_signoff": closer}


# ---------------------------------------------------------------- figures (--facts)
UNITS_W = {"two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "seven": 7, "eight": 8, "nine": 9,
           "ten": 10, "eleven": 11, "twelve": 12, "thirteen": 13, "fourteen": 14, "fifteen": 15,
           "sixteen": 16, "seventeen": 17, "eighteen": 18, "nineteen": 19}
TENS_W = {"twenty": 20, "thirty": 30, "forty": 40, "fifty": 50, "sixty": 60, "seventy": 70,
          "eighty": 80, "ninety": 90}
ONES_W = dict(UNITS_W, one=1)
ORD_W = {"third": 3, "fourth": 4, "fifth": 5, "sixth": 6, "seventh": 7, "eighth": 8, "ninth": 9,
         "tenth": 10, "eleventh": 11, "twelfth": 12, "fifteenth": 15, "twentieth": 20, "thirtieth": 30}
WEAK_W = {"one": 1, "first": 1, "second": 2, "a single": 1, "once": 1, "twice": 2}


def _dec(s):
    s = s.replace(",", "")
    if "." in s:
        s = s.rstrip("0").rstrip(".")
    return s or "0"


def figures(text):
    """Find figures. Returns {canonical: [shown, context, weak]} keeping the first sighting."""
    text = re.sub(r"(?m)^\s*\d{1,2}[.)]\s+", "", text)      # list numbering is not a figure
    flat = re.sub(r"\s+", " ", text)
    found, masked = {}, list(flat)

    def note(kind, value, m, weak=False):
        key = f"{kind}:{value}"
        a, b = max(0, m.start() - 40), min(len(flat), m.end() + 40)
        ctx = ("..." if a else "") + flat[a:b].strip() + ("..." if b < len(flat) else "")
        if key not in found or (found[key][2] and not weak):
            found[key] = [m.group(0).strip(), ctx, weak]

    def sweep(rx, handler, flags=re.I):
        for m in re.finditer(rx, "".join(masked), flags):
            if handler(m) is not False:
                for i in range(m.start(), m.end()):
                    masked[i] = " "

    def date_handler(month, day, year):
        def h(m):
            mo = MONTHS.get(m.group(month).lower().rstrip(".")[:9]) or MONTHS.get(m.group(month).lower()[:3])
            d = int(m.group(day)) if day else None
            y = m.group(year) if year and m.group(year) else None
            if not mo or (d is not None and not 1 <= d <= 31):
                return False
            note("date", f"{y or '----'}-{mo:02d}-{d:02d}" if d else f"{y}-{mo:02d}", m)
        return h

    sweep(URL_RE, lambda m: None)
    sweep(PHONE_RE, lambda m: note("phone", re.sub(r"\D", "", m.group(0))[-10:], m))
    sweep(r"\$\s?(\d[\d,]*(?:\.\d+)?)", lambda m: note("money", _dec(m.group(1)), m))
    sweep(r"\b(\d[\d,]*(?:\.\d+)?)\s?(?:dollars|usd)\b", lambda m: note("money", _dec(m.group(1)), m))
    sweep(r"\b(" + MONTH_RE + r")\.? (\d{1,2})(?:st|nd|rd|th)?(?:,? (\d{4}))?\b(?!:\d)", date_handler(1, 2, 3))
    sweep(r"\b(\d{1,2})(?:st|nd|rd|th)? (?:of )?(" + MONTH_RE + r")\b\.?(?:,? (\d{4}))?", date_handler(2, 1, 3))
    sweep(r"\b(" + MONTH_RE + r")\.?,? (\d{4})\b", date_handler(1, None, 2))
    sweep(r"\b(\d{4})-(\d{2})-(\d{2})\b",
          lambda m: note("date", f"{m.group(1)}-{m.group(2)}-{m.group(3)}", m))
    sweep(r"\b(\d{1,2})/(\d{1,2})/(\d{4}|\d{2})\b",
          lambda m: note("date", f"{m.group(3) if len(m.group(3)) == 4 else '20' + m.group(3)}-{int(m.group(1)):02d}-{int(m.group(2)):02d}", m))

    def time_handler(m):
        t = m.group(0).lower().replace(".", "").replace(" ", "")
        mm = re.match(r"(\d{1,2})(?::(\d{2}))?(am|pm)?", t)
        note("time", f"{int(mm.group(1))}:{mm.group(2) or '00'}{mm.group(3) or ''}", m)
    sweep(TIME_RE, time_handler)
    sweep(r"\b(\d+(?:\.\d+)?)\s?(?:%|percent\b)", lambda m: note("percent", _dec(m.group(1)), m))
    sweep(r"\b[A-Za-z]{1,6}-\d[\dA-Za-z]*(?:-[\dA-Za-z]+)*\b|\b\d+[A-Z]\b",
          lambda m: note("code", m.group(0).upper(), m), flags=0)
    sweep(r"\b(\d[\d,]*(?:\.\d+)?)(?:st|nd|rd|th)?\b", lambda m: note("number", _dec(m.group(1)), m))
    tens = "|".join(TENS_W)
    sweep(r"\b(" + tens + r")(?:[- ](" + "|".join(ONES_W) + r"))?\b",
          lambda m: note("number", str(TENS_W[m.group(1).lower()] + (ONES_W[m.group(2).lower()] if m.group(2) else 0)), m))
    sweep(r"\b(" + "|".join(UNITS_W) + r")\b", lambda m: note("number", str(UNITS_W[m.group(1).lower()]), m))
    sweep(r"\b(" + "|".join(ORD_W) + r")\b", lambda m: note("number", str(ORD_W[m.group(1).lower()]), m))
    sweep(r"\b(" + "|".join(WEAK_W) + r")\b", lambda m: note("number", str(WEAK_W[m.group(1).lower()]), m, True))
    return found


def compare_figures(before, after):
    """Return (missing, different, new). Each is a list of (kind, shown, context, note)."""
    a, b = figures(before), figures(after)
    missing, different, new = [], [], []
    for key, (shown, ctx, weak) in a.items():
        if key in b or weak:
            continue
        kind, value = key.split(":", 1)
        alt = None
        if kind == "money" and f"number:{value}" in b:
            alt = f"found without a currency sign: {b['number:' + value][1]}"
        elif kind == "date" and not value.startswith("----") and f"date:----{value[4:]}" in b:
            alt = f"found without the year: {b['date:----' + value[4:]][1]}"
        elif kind == "date" and value.startswith("----") and any(k.startswith("date:") and k.endswith(value[4:]) for k in b):
            continue
        elif kind == "number" and f"money:{value}" in b:
            alt = f"found as a money amount: {b['money:' + value][1]}"
        (different if alt else missing).append((kind, shown, ctx, alt or ""))
    for key, (shown, ctx, weak) in b.items():
        if key in a or weak:
            continue
        kind, value = key.split(":", 1)
        if kind == "money" and f"number:{value}" in a:
            continue
        if kind == "number" and f"money:{value}" in a:
            continue
        if kind == "date" and value.startswith("----") and any(k.startswith("date:") and k.endswith(value[4:]) for k in a):
            continue
        if kind == "date" and not value.startswith("----") and f"date:----{value[4:]}" in a:
            continue
        new.append((kind, shown, ctx, ""))
    return missing, different, new


# ---------------------------------------------------------------- printing
def show_one(name, text, source=None):
    m = measure(text)
    if not m["sentences"]:
        print(f"{name}: no sentences found. Is the file empty?")
        return m
    print(f"{name}")
    print(f"  Words: {m['words']}   Sentences: {m['sentences']}   Headings left out: {m['headings_left_out']}")
    print(f"  Grade level (Flesch-Kincaid): {m['grade']}")
    print(f"  Average sentence length: {m['avg_sentence_words']} words")
    print(f"  Sentences over 25 words: {m['long_sentences']} of {m['sentences']} ({m['long_share']}%)")
    print(f"  Passive voice (estimate): {m['passive_sentences']} of {m['sentences']} sentences ({m['passive_share']}%)")
    print(f"  Longest sentence: {m['longest_words']} words: \"{m['longest'][:110]}{'...' if len(m['longest']) > 110 else ''}\"")
    show_stock(text, source)
    return m


def show_stock(text, source=None):
    s = stock_hits(text, source)
    own_triples = [t for t in s["triples"] if not t[2]]
    total = len(s["phrases"]) + len(s["habits"])
    print(f"  Stock phrases and habits: {total}" + ("" if total else " (none found)"))
    for label, ex in s["phrases"] + s["habits"]:
        print(f"    - {label}: \"{ex}\"")
    print(f"  Lists of three: {len(s['triples'])}" + (f", of which {len(own_triples)} not taken from the original" if source is not None else ""))
    for label, ex, _ in s["triples"]:
        print(f"    - {label}: \"{ex}\"")
    if s["added_intro"]:
        print(f"  Opens like a chat reply, not like the document: \"{s['first_line'][:100]}\"")
    if s["added_signoff"]:
        print(f"  Ends like a chat reply, not like the document: \"{s['last_line'][:100]}\"")
    return s


def show_compare(before_name, before, after_name, after):
    a, b = measure(before), measure(after)
    if not a["sentences"] or not b["sentences"]:
        print("One of the files has no sentences. Is it empty?")
        return
    rows = [("Words", "words", ""), ("Sentences", "sentences", ""),
            ("Grade level (Flesch-Kincaid)", "grade", ""), ("Average sentence length", "avg_sentence_words", " words"),
            ("Sentences over 25 words", "long_share", "%"), ("Longest sentence", "longest_words", " words"),
            ("Passive voice (estimate)", "passive_share", "% of sentences")]
    print(f"{'':32}{'BEFORE':>12}{'AFTER':>12}{'CHANGE':>12}")
    for label, k, unit in rows:
        d = round(b[k] - a[k], 1)
        pct = "%" if unit.startswith("%") else ""
        print(f"{label:32}{str(a[k]) + pct:>12}{str(b[k]) + pct:>12}{('+' if d > 0 else '') + str(d):>12}"
              f"{' points' if pct else unit}{unit[1:] if pct else ''}")
    print(f"BEFORE = {before_name}   AFTER = {after_name}")
    print(f"Longest sentence in AFTER ({b['longest_words']} words): \"{b['longest'][:140]}{'...' if len(b['longest']) > 140 else ''}\"")
    print("AFTER:")
    show_stock(after, before)


def show_facts(before, after):
    missing, different, new = compare_figures(before, after)
    total = len([k for k, v in figures(before).items() if not v[2]])
    print(f"\nFigures in BEFORE (numbers, dates, money, times, phone numbers, codes): {total}")
    print(f"Missing from AFTER: {len(missing)}" + ("" if missing else " (every figure is still there)"))
    for kind, shown, ctx, _ in missing:
        print(f"  - {kind} {shown}   in BEFORE: \"{ctx}\"")
    if different:
        print(f"In AFTER but written differently (check each one): {len(different)}")
        for kind, shown, ctx, alt in different:
            print(f"  - {kind} {shown}   {alt}")
    print(f"New in AFTER, not in BEFORE (check none was invented): {len(new)}")
    for kind, shown, ctx, _ in new:
        print(f"  - {kind} {shown}   in AFTER: \"{ctx}\"")
    print("This compares figures, not meaning. Read each sentence that carries a figure.")


def main(argv):
    args = [a for a in argv if not a.startswith("--")]
    facts = "--facts" in argv
    target = None
    if "--grade" in argv:
        i = argv.index("--grade")
        try:
            target = float(argv[i + 1])
            args.remove(argv[i + 1])
        except (IndexError, ValueError):
            sys.exit("--grade needs a number, for example --grade 8")
    if "--help" in argv or "-h" in argv or not args or len(args) > 2 or (facts and len(args) != 2):
        print(__doc__.strip())
        return 0 if ("--help" in argv or "-h" in argv) else 2
    if len(args) == 1:
        m = show_one(args[0], read(args[0]))
        after = m
    else:
        before, after_text = read(args[0]), read(args[1])
        show_compare(args[0], before, args[1], after_text)
        if facts:
            show_facts(before, after_text)
        after = measure(after_text)
    if target is not None and after.get("grade") is not None:
        ok = after["grade"] <= target
        print(f"\nTarget grade {target:g}: {'met' if ok else 'NOT met'} (measured {after['grade']}).")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
