#!/usr/bin/env python3
"""First look at a CSV before any sums. Standard library only.
Usage: python3 profile.py FILE.csv"""
import csv, sys, collections, statistics
from decimal import Decimal, InvalidOperation

def to_number(text):
    t = text.strip()
    if not t:
        return None
    neg = t.startswith("(") and t.endswith(")")
    t = t.strip("()").replace(",", "").replace("$", "").replace("€", "").replace("£", "").strip()
    try:
        n = Decimal(t)
    except InvalidOperation:
        return None
    return -n if neg else n

def main(path):
    with open(path, newline="", encoding="utf-8-sig") as f:
        rows = list(csv.reader(f))
    if not rows:
        print("Empty file."); return
    header, data = rows[0], rows[1:]
    print(f"Rows: {len(data)} (plus 1 header row). Columns: {len(header)}: {', '.join(header)}")
    short = [i + 2 for i, r in enumerate(data) if len(r) != len(header)]
    if short:
        print(f"Rows with the wrong number of fields (file line numbers): {short[:20]}")
    seen = collections.defaultdict(list)
    for i, r in enumerate(data):
        seen[tuple(r)].append(i + 2)
    dups = {k: v for k, v in seen.items() if len(v) > 1}
    print(f"Exact duplicate rows: {len(dups)} set(s)")
    for k, lines in list(dups.items())[:25]:
        print(f"  lines {lines}: {' | '.join(k)}")
    for c, name in enumerate(header):
        cells = [r[c] for r in data if c < len(r)]
        blanks = sum(1 for x in cells if not x.strip())
        nums = [to_number(x) for x in cells]
        good = [n for n in nums if n is not None]
        if cells and len(good) >= 0.9 * (len(cells) - blanks) and good:
            neg = [n for n in good if n < 0]
            med = statistics.median(good)
            big = sorted((n for n in good if med > 0 and n > 5 * med), reverse=True)[:5]
            commas = sum(1 for x in cells if "," in x)
            print(f"Number column '{name}': {len(good)} values, {blanks} blank, {len(cells) - blanks - len(good)} unreadable, "
                  f"sum {sum(good)}, min {min(good)}, median {med}, max {max(good)}")
            print(f"  negative values: {len(neg)} (sum {sum(neg) if neg else 0}); written with thousands commas: {commas}")
            if big:
                print(f"  more than 5x the median: {', '.join(str(b) for b in big)}")
        else:
            kinds = collections.Counter(cells)
            if len(kinds) <= 25:
                print(f"Text column '{name}': {len(kinds)} different values, {blanks} blank: "
                      + ", ".join(f"{k or '(blank)'} x{v}" for k, v in kinds.most_common()))
            else:
                print(f"Text column '{name}': {len(kinds)} different values, {blanks} blank. First: {cells[0]!r}, last: {cells[-1]!r}")

if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    main(sys.argv[1])
