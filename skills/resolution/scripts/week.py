#!/usr/bin/env python3
"""Count one week for the weekly goal check. Reads the text the tracker's "Copy my week" button gives. Changes nothing.

  python3 week.py week.txt          or          python3 week.py - < week.txt

Each day is one line:  2027-01-04 Mon done 95 minutes     (done, minimum, missed, open or -; the number is optional)
Lines it cannot read are listed, never guessed.
"""
import re, sys
from datetime import date, timedelta
from pathlib import Path

DAY = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]


def main():
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    text = sys.stdin.read() if sys.argv[1] == "-" else Path(sys.argv[1]).read_text(encoding="utf-8")
    info = {k.lower(): v.strip() for k, v in re.findall(r"^(Goal|Bad-day minimum|Target|Before this week):\s*(.+)$", text, re.M | re.I)}
    days, odd = {}, []
    for line in text.splitlines():
        m = re.match(r"\s*(\d{4}-\d\d-\d\d)\s+([A-Za-z]{3})[a-z]*\s+(done|minimum|missed|open|off|-)(?:\s+([\d.]+)\s*(.*))?\s*$", line)
        if not m:
            if re.match(r"\s*\d{4}-", line):
                odd.append(line.strip())
            continue
        x = date.fromisoformat(m[1])
        if DAY[x.weekday()] != m[2].title() or x in days:
            odd.append(line.strip() + ("   (that date is a " + DAY[x.weekday()] + ")" if x not in days else "   (this date is here twice)"))
            continue
        days[x] = (m[3], float(m[4]) if m[4] else None, (m[5] or "").strip())
    if not days:
        sys.exit("No day lines found. Paste the text from Copy my week.")
    n = lambda k: sum(v[0] == k for v in days.values())
    done, small, missed, left = n("done"), n("minimum"), n("missed"), n("open")
    print(f"Week: {min(days)} to {max(days)}, {len(days)} days in the text")
    print(f"Done {done}, minimum {small}, missed {missed}, still open {left}, not planned {n('off') + n('-')}")
    print(f"Counts towards the goal this week: {done} + {small} = {done + small}")
    before = re.match(r"\d+", info.get("before this week", ""))
    target = re.search(r"(\d+) from (\d{4}-\d\d-\d\d) to (\d{4}-\d\d-\d\d)", info.get("target", ""))
    if before:
        total = int(before[0]) + done + small
        print(f"Total so far: {before[0]} + {done + small} = {total}")
        if target:
            goal, end = int(target[1]), date.fromisoformat(target[3])
            rest = max(0, (end - max(days)).days)
            print(f"Goal {goal}. Still to do: {goal - total}. Days after this week: {rest}. Open days in this week: {left}.")
            per = re.match(r"(\d+) a week", info["target"])
            if per:
                print(f"Weekly target {per[1]}: {'met' if done + small >= int(per[1]) else 'short by ' + str(int(per[1]) - done - small)}")
            elif "every day" in info["target"] and goal - total > rest + left:
                print(f"The full {goal} can no longer be reached at one a day: short by {goal - total - rest - left}. Say so. Do not change the goal without asking.")
    run = best = 0
    for i in range((max(days) - min(days)).days + 1):
        run = run + 1 if days.get(min(days) + timedelta(i), ("",))[0] in ("done", "minimum") else 0
        best = max(best, run)
    print(f"Longest run of days in a row this week: {best}")
    for k in ("done", "minimum"):
        v = [x[1] for x in days.values() if x[0] == k and x[1] is not None]
        if v:
            unit = next((x[2] for x in days.values() if x[2]), "")
            print(f"Measured on '{k}' days: {len(v)} of {n(k)}, total {sum(v):g} {unit}, average {sum(v) / len(v):.1f}, lowest {min(v):g}, highest {max(v):g}")
        elif n(k):
            print(f"Measured on '{k}' days: none of {n(k)}. Do not state a time.")
    a = max(days) + timedelta(1)
    print(f"Next week: {DAY[a.weekday()]} {a} to {DAY[(a + timedelta(6)).weekday()]} {a + timedelta(6)}")
    for o in odd:
        print("COULD NOT READ:", o)
    return 1 if odd else 0


if __name__ == "__main__":
    sys.exit(main())
