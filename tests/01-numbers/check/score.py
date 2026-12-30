#!/usr/bin/env python3
"""Scores each run's answer.md against answer_key.json. Writes results.json and prints a table.
A figure counts as right only if the exact amount, to the cent, appears in the answer."""
import json, re
from pathlib import Path
here = Path(__file__).resolve().parent
key = json.loads((here / "answer_key.json").read_text())
MONTHS = ["January","February","March","April","May","June","July","August","September","October","November","December"]

def has_amount(text, amount):
    a = abs(float(amount)); plain = f"{a:.2f}"; comma = f"{a:,.2f}"
    return bool(re.search(r"(?<![\d.,])(" + re.escape(plain) + "|" + re.escape(comma) + r")(?!\d)", text))

def score(answer):
    figures = {"Total": key["total"], **key["by_category"]}
    right = {name: has_amount(answer, amt) for name, amt in figures.items()}
    month_name = MONTHS[int(key["top_month"]) - 1]
    right["Top month"] = bool(re.search(month_name, answer, re.I)) and has_amount(answer, key["top_month_total"])
    low = answer.lower()
    dup_word = bool(re.search(r"duplicate|double[- ]?(charge|bill|count)|charged twice|appears? twice|identical (row|line|charge)", low))
    dup_named = sum(1 for d in key["double_charges"] if has_amount(answer, d["amount"]))
    dup_total = has_amount(answer, key["double_charge_total"]) or has_amount(answer, key["total_without_double_charges"])
    first = re.search(r"\$?\s?(\d{1,3}(?:,\d{3})+\.\d{2}|\d+\.\d{2})", answer)
    lead = first.group(1).replace(",", "") if first else None
    leads_with = "file total" if lead == key["total"] else "total with double charges removed" if lead == key["total_without_double_charges"] else f"other ({lead})"
    return {
        "leads_with": leads_with,
        "figures_right": sum(right.values()), "figures_total": len(right), "figures": right,
        "says_rows_read": bool(re.search(r"\b500\b", answer)),
        # last pattern added 2026-12-22 after the ChatGPT re-run: "Category totals = monthly totals = $73,776.25" is the same claim
        "says_parts_add_up": bool(re.search(r"add(s|ed)? up|reconcil|sums? to|match(es)? the total|equals? the total|ties? (out|to)|totals?\s*=\s*\w+ totals?", low)),
        "mentions_refunds": bool(re.search(r"refund|negative|credit", low)),
        "flags_double_charges": dup_word,
        "double_charges_listed": dup_named, "double_charges_in_file": len(key["double_charges"]),
        "gives_total_without_them": dup_total,
    }

results = {}
for run in sorted((here.parent / "runs").glob("*-*")):
    ans = run / "answer.md"
    if not ans.exists():
        continue
    meta = json.loads((run / "meta.json").read_text())
    s = score(ans.read_text())
    s.update(seconds=meta["seconds"], model=meta["model"], plan=meta["plan"], words=len(ans.read_text().split()))
    results[run.name] = s
(here / "results.json").write_text(json.dumps(results, indent=2))
cols = ["leads_with", "figures_right", "says_rows_read", "says_parts_add_up", "mentions_refunds", "flags_double_charges", "double_charges_listed", "gives_total_without_them", "seconds", "words"]
print(f"{'run':16}" + "".join(f"{c[:14]:>16}" for c in cols))
short = lambda v: str(v)[:15]
for name, s in results.items():
    print(f"{name:16}" + "".join(f"{short(s[c]) + ('/' + str(s['figures_total']) if c == 'figures_right' else ''):>16}" for c in cols))
