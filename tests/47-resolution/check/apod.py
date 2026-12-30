#!/usr/bin/env python3
"""Count the days with no picture in NASA's Astronomy Picture of the Day list. By hand: python3 check/apod.py [saved-list.html]
With no file it fetches the archived list (30 December 2025) from web.archive.org."""
import json, re, sys, urllib.request
from datetime import date, timedelta
from pathlib import Path
URL = "https://web.archive.org/web/20251230200626id_/https://apod.nasa.gov/apod/archivepixFull.html"
if len(sys.argv) > 1: t = Path(sys.argv[1]).read_text(errors="ignore")
else: t = urllib.request.urlopen(urllib.request.Request(URL, headers={"User-Agent": "Mozilla/5.0"}), timeout=60).read().decode("utf-8", "ignore")
have = set()
for y, m, d in re.findall(r'href="ap(\d\d)(\d\d)(\d\d)\.html"', t):
    have.add(date(int(y) + (1900 if int(y) >= 90 else 2000), int(m), int(d)))
a, b = min(have), max(have); every = [a + timedelta(i) for i in range((b - a).days + 1)]
out = {"first": str(a), "last": str(b), "days": len(every), "with_picture": len(have), "without": [str(x) for x in every if x not in have]}
print(json.dumps(out, indent=1)); Path(__file__).with_name("apod.json").write_text(json.dumps(out, indent=1))
