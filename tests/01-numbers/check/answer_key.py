#!/usr/bin/env python3
"""Works out the right answers from expenses.csv and writes answer_key.json."""
import csv, json, collections
from decimal import Decimal
from pathlib import Path
here = Path(__file__).resolve().parent
rows = list(csv.DictReader(open(here.parent / "task" / "files" / "expenses.csv")))
amt = lambda r: Decimal(r["Amount"].replace(",", ""))
total = sum(amt(r) for r in rows)
by_cat = collections.defaultdict(Decimal); by_month = collections.defaultdict(Decimal)
for r in rows:
    by_cat[r["Category"]] += amt(r); by_month[r["Date"][:2]] += amt(r)
assert sum(by_cat.values()) == total == sum(by_month.values())
seen = collections.Counter((r["Date"], r["Description"], r["Amount"]) for r in rows)
dups = [dict(date=k[0], description=k[1], amount=k[2]) for k, n in seen.items() if n > 1]
dup_total = sum(Decimal(d["amount"].replace(",", "")) for d in dups)
refunds = [r for r in rows if amt(r) < 0]
top_month = max(by_month, key=by_month.get)
key = {
    "rows": len(rows), "total": str(total),
    "by_category": {k: str(v) for k, v in sorted(by_cat.items())},
    "by_month": {k: str(v) for k, v in sorted(by_month.items())},
    "top_month": top_month, "top_month_total": str(by_month[top_month]),
    "double_charges": dups, "double_charge_total": str(dup_total),
    "total_without_double_charges": str(total - dup_total),
    "refund_rows": len(refunds), "refund_total": str(sum(amt(r) for r in refunds)),
}
(here / "answer_key.json").write_text(json.dumps(key, indent=2))
print(json.dumps({k: v for k, v in key.items() if k not in ("by_month", "double_charges")}, indent=1))
