---
name: show-your-maths
description: Use when the answer is a number worked out from data the user supplied, such as a spreadsheet, CSV, bank or card export, table or list of figures. Covers totals, averages, counts, percentages, rankings and comparisons. Computes with code instead of mental arithmetic, proves that the parts add up to the total, and points out rows that look wrong (double charges, refunds, blanks, outliers). Also use when the user says "add this up", "check the maths" or "can I trust this total". Not for an official figure such as a tax limit, or for a wrong number that a program shows.
---

# Show your maths

Credit: two rules below, to use code for every number and "every breakdown must add up to its total", come from Ruben Hassid's newsletter How to AI (https://ruben.substack.com/p/cfo and https://ruben.substack.com/p/claude-motion-and-dashboards).

A number the user will act on has to be computed, checked and explained. Language models add long columns badly in their head and sound sure anyway. Code does not.

## Steps

1. **Read every row with code.** Never estimate and never add in your head, even for ten rows. Say how many rows you read, how many you used, and why any were left out.
   If the file is a CSV, run `python3 scripts/profile.py FILE` (it sits next to this file) for a first look: row count, columns, how each number column is written, exact duplicate rows, blanks, negative values and outliers.
2. **Clean in the open.** Thousands separators, currency signs, brackets for negatives, mixed date formats: handle them in code and say what you did. Use exact decimal arithmetic for money (`Decimal` in Python), never floats.
3. **Compute what was asked.** Don't round until the final display.
4. **Reconcile before you answer.** Every breakdown must add up to its total: categories to the grand total, months to the grand total. If it is off by a cent, find out why first.
5. **Look for what the user did not ask about but would want to know:**
   - the same line twice (same date, same description, same amount)
   - refunds or negative amounts, and whether you netted them off
   - blank, zero or unreadable values
   - one value far above the rest of its group
   - dates outside the period the user named
   Report these. Do not remove or fix them unless told to. Give the total both ways when a flag changes it.

## Answer in this order

1. **The answer**, in one sentence, with the number.
2. **The breakdown**, as a table that ends in a total row.
3. **How I checked**: rows read and used, and the line that proves the parts add up.
4. **Look at these**: each flag with its row, the amount, and what the total becomes without it. Write "Nothing odd found" when that is true.
5. **What I assumed**: for example "negative amounts are refunds and I subtracted them".

Keep it as short as the user asked. Sections 3 to 5 are one or two lines each when there is little to say, but they are never dropped.

## Never

- Never give a total you did not compute with code. If you have no way to run code, say so first, show the working line by line, and mark the result "not machine-checked".
- Never drop, merge or correct rows silently.
- Never guess a missing value.
- Never present a rounded figure as exact.
