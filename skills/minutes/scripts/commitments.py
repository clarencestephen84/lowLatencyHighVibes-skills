#!/usr/bin/env python3
"""List the lines of a transcript that sound like a promise, a request, a date, a change or a parked idea.

  python3 commitments.py FILE [--date YYYY-MM-DD]

--date is the day of the meeting. With it, a six-week calendar is printed so weekdays can be checked.
Reads one text file (.txt, .md, .vtt, .srt). Changes nothing. A safety net: it can miss lines, so read the file too.
"""
import argparse, datetime, re, sys
from pathlib import Path

DAY = r"(?:mon|tues|wednes|thurs|fri|satur|sun)day"
MONTH = r"(?:january|february|march|april|may|june|july|august|september|october|november|december)"
KINDS = [
    ("NO NAME?", r"\b(some(body|one)|anyone|we) (really )?(needs?|has|have|should|ought|must|could)\b|\bneeds? to (be|go|get)\b|\bhas to (be|go)\b"),
    ("PROMISE", r"\b(i'?ll|i will|i can|i'?m going to|leave it with me|let me)\b"),
    ("REQUEST", r"\b(can|could|will|would) you\b|\bplease\b"),
    ("CHANGE", r"\b(instead|scrap|scratch that|actually|changed?|rather than|not the|no longer|move[ds]? (it|to))\b"),
    ("PARKED", r"\b(park|for now|next time|later|come back to|not saying no|leave it)\b"),
    ("DATE", rf"\b({DAY}|{MONTH}|tomorrow|tonight|next (week|month|meeting)|end of|this week|\d{{1,2}}(st|nd|rd|th))\b"),
    ("NUMBER", r"[$£€]\s?\d|\b(dollars?|pounds?|euros?|percent|free|price|cost|budget)\b"),
]


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("file")
    ap.add_argument("--date", help="day of the meeting, YYYY-MM-DD")
    a = ap.parse_args()
    p = Path(a.file)
    if not p.is_file():
        sys.exit(f"No such file: {p}")
    day = None
    if a.date:
        try:
            day = datetime.date.fromisoformat(a.date)
        except ValueError:
            sys.exit("--date must look like 2027-01-31")
    lines = p.read_text(encoding="utf-8", errors="replace").splitlines()
    hits = 0
    for n, line in enumerate(lines, 1):
        low = line.lower().replace("\u2019", "'")
        kinds = [k for k, rx in KINDS if re.search(rx, low)]
        if kinds:
            hits += 1
            print(f"line {n:<4} {'+'.join(kinds):<24} {line.strip()}")
    print(f"\n{len([l for l in lines if l.strip()])} lines with text read, {hits} listed.")
    if day:
        print(f"\nMeeting day: {day:%A %d %B %Y}. Weeks from there, Monday first:")
        monday = day - datetime.timedelta(days=day.weekday())
        for w in range(6):
            week = [monday + datetime.timedelta(days=7 * w + i) for i in range(7)]
            print("  " + "  ".join(f"{d:%a %d %b}" for d in week))


if __name__ == "__main__":
    main()
