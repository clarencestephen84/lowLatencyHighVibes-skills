#!/usr/bin/env python3
"""Look at an export before you build anything from it. Reads one file, prints plain text, changes nothing.

  python3 look_first.py FILE              (.csv, .tsv, .json holding a list of records, or .ics calendar)
  python3 look_first.py FILE --date COLUMN    use this column as "when it happened"

Prints: rows, the period the file really covers, half-finished first and last days, missing days, rows per month,
repeated rows and ids, blanks and placeholders like "Unspecified", the biggest labels in each column, labels that
are spelled two ways, and labels that start or stop part-way through (often a rename, not a real change).
Python standard library only. No network.
"""
import argparse, csv, datetime as dt, json, re, sys
from collections import Counter, defaultdict
from pathlib import Path

PLACEHOLDERS = {"", "n/a", "na", "none", "null", "nan", "unknown", "unspecified", "other", "-", "--", "?", "not available", "0 unspecified", "tbd", "unspecified unspecified"}
FORMATS = ["%Y-%m-%d", "%m/%d/%Y", "%d/%m/%Y", "%m/%d/%y", "%d/%m/%y", "%d.%m.%Y", "%d-%m-%Y", "%Y/%m/%d", "%d %b %Y", "%b %d, %Y", "%d %B %Y", "%B %d, %Y", "%Y%m%d"]
ISO = re.compile(r"(\d{4})-(\d\d)-(\d\d)(?:[T ](\d\d):(\d\d)(?::(\d\d))?)?")
CAP = 200_000   # stop collecting different values of a column past this many: it is an id or free text


def records(path):
    ext = path.suffix.lower()
    if ext == ".ics":
        text = re.sub(r"\r?\n[ \t]", "", path.read_text(encoding="utf-8", errors="replace"))
        for block in re.findall(r"BEGIN:VEVENT(.*?)END:VEVENT", text, flags=re.S):
            row = {"start": "", "end": "", "summary": "", "location": "", "repeats": ""}
            for name, key in (("DTSTART", "start"), ("DTEND", "end"), ("SUMMARY", "summary"), ("LOCATION", "location"), ("RRULE", "repeats")):
                m = re.search(rf"^{name}[^:\n]*:(.*)$", block, flags=re.M)
                if m:
                    v = m.group(1).strip()
                    d = re.fullmatch(r"(\d{4})(\d\d)(\d\d)(?:T(\d\d)(\d\d)(\d\d)Z?)?", v)
                    row[key] = (f"{d[1]}-{d[2]}-{d[3]}" + (f"T{d[4]}:{d[5]}:{d[6]}" if d[4] else "")) if d else v
            yield row
    elif ext == ".json":
        data = json.loads(path.read_text(encoding="utf-8"))
        if isinstance(data, dict):
            data = max((v for v in data.values() if isinstance(v, list)), key=len, default=[])
        for r in data:
            if isinstance(r, dict):
                yield {k: "" if v is None else (v if isinstance(v, str) else json.dumps(v)) for k, v in r.items()}
    else:
        with open(path, newline="", encoding="utf-8-sig", errors="replace") as f:
            sample = f.read(20000); f.seek(0)
            try:
                dialect = csv.Sniffer().sniff(sample, delimiters=",;\t|")
            except csv.Error:
                dialect = csv.excel_tab if ext == ".tsv" else csv.excel
            for r in csv.DictReader(f, delimiter=dialect.delimiter):
                yield {(k or "extra"): (v if isinstance(v, str) else " ".join(v or [])) for k, v in r.items()}


def reader_for(samples):
    """Return a function text -> (date, has_time, datetime) for a column whose samples are dates, else None."""
    samples = [s for s in samples if s.strip()]
    if not samples:
        return None
    if sum(bool(ISO.match(s)) for s in samples) >= 0.95 * len(samples):
        def iso(s):
            m = ISO.match(s)
            if not m:
                return None
            try:
                return dt.datetime(*(int(x or 0) for x in m.groups()))
            except ValueError:
                return None
        return iso
    for fmt in FORMATS:
        n = 0
        for s in samples:
            for part in (s.strip(), s.strip().split(" ")[0]):
                try:
                    dt.datetime.strptime(part, fmt); n += 1; break
                except ValueError:
                    pass
        if n >= 0.95 * len(samples):
            def other(s, fmt=fmt):
                for part in (s.strip(), s.strip().split(" ")[0]):
                    try:
                        return dt.datetime.strptime(part, fmt)
                    except ValueError:
                        pass
                return None
            other.fmt = fmt
            return other
    return None


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("file"); ap.add_argument("--date")
    a = ap.parse_args()
    path = Path(a.file)
    if not path.is_file():
        sys.exit(f"No such file: {path}")
    if path.suffix.lower() not in (".csv", ".tsv", ".txt", ".json", ".ics"):
        sys.exit(f"This helper reads .csv, .tsv, .json and .ics. Turn {path.suffix or 'this file'} into a CSV first, then run it again.")

    first = []
    for r in records(path):
        first.append(r)
        if len(first) >= 2000:
            break
    if not first:
        sys.exit("The file has no rows I can read.")
    cols = list(first[0])
    dates = {c: f for c in cols if (f := reader_for([str(r.get(c, "")) for r in first]))}
    if a.date and a.date not in dates:
        sys.exit(f"Column {a.date!r} does not look like dates. Date columns: {', '.join(dates) or 'none'}")
    when = a.date or next(iter(dates), None)

    n = 0
    counts = {c: Counter() for c in cols}; full = set()
    # columns whose first rows are all different are probably ids: only remember what was seen, to find repeats
    ids = {c: set() for c in cols if c not in dates and len(first) > 20 and len({r.get(c) for r in first}) == len(first)}
    seen, repeats = set(), 0
    per_day = Counter(); midnights = Counter(); months = defaultdict(Counter); midnight = 0; bad_dates = 0; lo = hi = None
    has_time = False
    days = {}      # text of a day -> date, so each day is parsed once
    plain = [c for c in cols if c not in dates and c not in ids]
    for r in records(path):
        n += 1
        row = tuple(r.values())
        h = hash(row)
        if h in seen:
            repeats += 1
        else:
            seen.add(h)
        for c, s in ids.items():
            s.add(r.get(c))
        month = None
        if when:
            text = str(r.get(when) or "")
            if ISO.match(text) and len(text) in (10, 16, 19):
                if text[:10] not in days:
                    d = dates[when](text)
                    days[text[:10]] = d.date() if d else None
                day, clock = days[text[:10]], text[11:]
            else:
                d = dates[when](text)
                day, clock = (d.date(), f"{d:%H:%M:%S}") if d else (None, "")
            if day is None:
                bad_dates += 1
            else:
                per_day[day] += 1
                month = f"{day.year}-{day.month:02d}"
                if clock.strip("0:"):
                    has_time = True
                else:
                    midnight += 1
                    midnights[day] += 1
                stamp = (day, clock)
                if lo is None or stamp < lo:
                    lo = stamp
                if hi is None or stamp > hi:
                    hi = stamp
        for c in plain:
            if c not in full:
                v = r.get(c) or ""
                counts[c][v] += 1
                if month:
                    months[c, month][v] += 1
                if len(counts[c]) > CAP:
                    full.add(c)
    if when and lo is None:
        sys.exit(f"No readable dates in column {when!r}.")
    if when:
        lo, hi = (dt.datetime.combine(d, dt.time(*(int(x) for x in (t or "0:0").split(":")[:2]))) for d, t in (lo, hi))
    empty = Counter()
    for c in plain:
        for v, k in counts[c].items():
            if v.strip().lower() in PLACEHOLDERS:
                empty[c, v.strip()] += k

    print(f"FILE      {path.name}\nROWS      {n:,}   COLUMNS  {len(cols)}: {', '.join(cols)}")
    if when:
        fmt = getattr(dates[when], "fmt", None)
        print(f"\nPERIOD    by column '{when}': {lo:%Y-%m-%d %H:%M} to {hi:%Y-%m-%d %H:%M}")
        if fmt and fmt[1] in "dm" and fmt[3:5] in ("%m", "%d"):
            print(f"  ! dates read as {fmt}. Day and month can be swapped: check one you know.")
        span = (hi.date() - lo.date()).days + 1
        print(f"  {span} calendar days, {len(per_day)} of them have rows")
        gaps = [lo.date() + dt.timedelta(i) for i in range(span) if lo.date() + dt.timedelta(i) not in per_day]
        if gaps:
            print(f"  ! {len(gaps)} days have no rows, first: {', '.join(map(str, gaps[:8]))}")
        for y in sorted({lo.year, hi.year}):
            if lo.date() > dt.date(y, 1, 1) and lo.year == y:
                print(f"  ! {y} starts late: the first row is {lo:%d %B}")
            if hi.date() < dt.date(y, 12, 31) and hi.year == y:
                print(f"  ! {y} is not complete: the last row is {hi:%d %B}. Do not call {hi:%B} the quietest month, and say 'so far'.")
        if has_time:
            usual = sorted(per_day.values())[len(per_day) // 2]
            print(f"  usual day {usual:,} rows. First day {per_day[lo.date()]:,}, last day {per_day[hi.date()]:,} (last row at {hi:%H:%M})")
            if hi.hour < 22:
                print("  ! the last day looks cut short. Leave it out of 'quietest day' and of daily averages.")
            pile, k = midnights.most_common(1)[0] if midnights else (None, 0)
            if k >= 50 and k > per_day[pile] * 0.05:
                print(f"  ! {k:,} rows on {pile} are stamped exactly 00:00:00. That looks like a batch added by a system, not real activity at midnight. Leave them out of 'busiest hour' and check that day.")
            if midnight > n / 1440 * 5:
                print(f"  ! {midnight:,} rows are stamped exactly 00:00:00. That is usually 'time not recorded', not midnight. Leave them out of 'busiest hour'.")
        if bad_dates:
            print(f"  ! {bad_dates:,} rows have no readable date")
        pm = Counter()
        for d, k in per_day.items():
            pm[d.strftime("%Y-%m")] += k
        print("  rows per month: " + ", ".join(f"{m} {k:,}" for m, k in sorted(pm.items())))
        top = per_day.most_common(3); low = sorted(per_day.items(), key=lambda x: x[1])[:3]
        print("  busiest days: " + ", ".join(f"{d} {k:,}" for d, k in top) + " | quietest: " + ", ".join(f"{d} {k:,}" for d, k in low))
    else:
        print("\nPERIOD    no date column found. Ask what period this covers. Do not guess.")

    print(f"\nREPEATS   rows identical in every column: {repeats:,}")
    for c, s in ids.items():
        if n * 0.9 <= len(s) < n:
            print(f"  ! '{c}' looks like an id but {n - len(s):,} rows repeat an earlier one")
        elif len(s) == n:
            print(f"  '{c}' is different in every row")
    if any(c in full for c in cols):
        print("  not counted (too many different values): " + ", ".join(c for c in cols if c in full))

    print("\nBLANKS AND PLACEHOLDERS")
    if not empty:
        print("  none")
    for (c, v), k in empty.most_common(20):
        print(f"  {c}: {k:,} rows are {v!r} ({k / n:.1%})" if v else f"  {c}: {k:,} rows are blank ({k / n:.1%})")

    print("\nBIGGEST LABELS (a placeholder is not a winner)")
    ms = sorted({m for _, m in months})
    for c in cols:
        if c in full or c in dates or c in ids or len(counts[c]) > max(50, n * 0.5):
            continue
        print(f"  {c} ({len(counts[c]):,} different): " + ", ".join(f"{v or '(blank)'} {k:,}" for v, k in counts[c].most_common(6)))
        same = defaultdict(list)
        for v in counts[c]:
            same[re.sub(r"[^a-z0-9]", "", v.lower())].append(v)
        for vs in [vs for key, vs in same.items() if key and len(vs) > 1][:6]:
            print("    ! spelled more than one way: " + " / ".join(f"{v} {counts[c][v]:,}" for v in vs))
        if len(ms) >= 6:
            notes = []
            for v, k in counts[c].most_common(400):
                if k < max(30, n * 0.0005):
                    break
                peak = max(months[c, m][v] for m in ms)
                busy = [m for m in ms if months[c, m][v] >= peak * 0.05]
                if busy[0] > ms[1]:
                    notes.append(f"    ? '{v}' ({k:,}) hardly appears before {busy[0]}")
                if busy[-1] < ms[-2]:
                    notes.append(f"    ? '{v}' ({k:,}) hardly appears after {busy[-1]}")
            for line in notes[:12]:
                print(line)
            if len(notes) > 12:
                print(f"    ? ... and {len(notes) - 12} more labels that start or stop part-way")
    print("\n'!' needs handling or a line on the page. '?' may be a season or a rename: look before you call it a trend.")


if __name__ == "__main__":
    main()
