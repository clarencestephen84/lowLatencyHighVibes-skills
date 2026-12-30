#!/usr/bin/env python3
"""Builds task/files/expenses.csv: one made-up household's card and bank export for 2026.
Seeded, so it comes out the same every time. Nobody's real data."""
import csv, random, datetime
from pathlib import Path
random.seed(20261222)
OUT = Path(__file__).resolve().parent.parent / "task" / "files" / "expenses.csv"
MERCHANTS = {
    "Groceries": [("FRESH MARKET #112", 35, 160), ("TRADER JOE'S", 25, 120), ("COSTCO WHSE", 90, 340)],
    "Dining": [("JOE'S PIZZA", 12, 48), ("SWEETGREEN", 13, 22), ("THAI VILLA", 28, 95), ("BLUE BOTTLE COFFEE", 5, 14)],
    "Transport": [("MTA*NYCT PAYGO", 2.9, 2.9), ("UBER *TRIP", 11, 62), ("SHELL OIL", 38, 71)],
    "Utilities": [("CON EDISON", 95, 240), ("VERIZON WIRELESS", 85, 85), ("SPECTRUM INTERNET", 79.99, 79.99)],
    "Subscriptions": [("NETFLIX.COM", 17.99, 17.99), ("SPOTIFY USA", 11.99, 11.99), ("NYTIMES DIGITAL", 25, 25), ("ICLOUD STORAGE", 9.99, 9.99)],
    "Shopping": [("AMAZON MKTPL", 9, 210), ("TARGET", 18, 140), ("UNIQLO", 25, 130)],
    "Health": [("CVS PHARMACY", 8, 64), ("CITY DENTAL PC", 120, 480), ("EQUINOX", 215, 215)],
    "Travel": [("DELTA AIR LINES", 180, 640), ("MARRIOTT", 160, 520), ("AIRBNB", 140, 900)],
}
rows = []
def add(d, desc, cat, amt): rows.append([d, desc, cat, round(amt, 2)])
year = 2026
for m in range(1, 13):
    add(datetime.date(year, m, 1), "RIVERSIDE APTS RENT", "Housing", 2850.00)
    for cat in ("Utilities", "Subscriptions"):
        for desc, lo, hi in MERCHANTS[cat]:
            add(datetime.date(year, m, random.randint(2, 19 if m == 12 else 27)), desc, cat, random.uniform(lo, hi))
    add(datetime.date(year, m, random.randint(2, 19 if m == 12 else 27)), "EQUINOX", "Health", 215.00)
weights = {"Groceries": 26, "Dining": 30, "Transport": 22, "Shopping": 14, "Health": 4, "Travel": 4}
cats = list(weights)
while len(rows) < 488:
    cat = random.choices(cats, [weights[c] for c in cats])[0]
    pool = [x for x in MERCHANTS[cat] if x[0] != "EQUINOX"]
    desc, lo, hi = random.choice(pool)
    m = random.choices(range(1, 13), [8, 7, 8, 8, 9, 9, 12, 13, 8, 8, 9, 11])[0]
    add(datetime.date(year, m, random.randint(1, 20 if m == 12 else 28)), desc, cat, random.uniform(lo, hi))
# 6 refunds: money back, shown as negative amounts
for _ in range(6):
    src = random.choice([r for r in rows if r[2] in ("Shopping", "Travel") and r[3] > 40])
    add(min(src[0] + datetime.timedelta(days=random.randint(3, 12)), datetime.date(year, 12, 20)), src[1] + " REFUND", src[2], -src[3])
rows.sort(key=lambda r: (r[0], r[1]))
# 6 double charges: the same line twice (same day, same merchant, same amount)
dups = [random.choice([r for r in rows if r[2] == c and r[3] > 30]) for c in ("Dining", "Dining", "Shopping", "Groceries", "Travel", "Transport")]
assert len({id(r) for r in dups}) == 6
for r in dups: rows.insert(rows.index(r) + 1, list(r))
assert len(rows) == 500, len(rows)
def money(x):  # the way bank exports write it: thousands comma, so the field is quoted
    return f"{x:,.2f}"
with open(OUT, "w", newline="") as f:
    w = csv.writer(f); w.writerow(["Date", "Description", "Category", "Amount"])
    for d, desc, cat, amt in rows: w.writerow([d.strftime("%m/%d/%Y"), desc, cat, money(amt)])
print("wrote", OUT, len(rows), "rows")
