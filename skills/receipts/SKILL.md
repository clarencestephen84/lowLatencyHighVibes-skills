---
name: receipts
description: Checks figures that have to be current against the page of the body that sets them, and gives each one with the period it applies to, a link and an exact quote, marked "confirmed on the page" or "could not confirm". Use when the user is about to act on an official figure (file, pay, claim, sign, apply or publish), such as a tax limit, a benefit amount, a contribution cap or a filing deadline, or asks about several at once. Also use when the user says "give me official sources" or "is this figure still current". Not for a total worked out from the user's own data, for where a statement in a chat came from, or for a quick question about a shop price, a fee or opening hours.
---

# Receipts

A figure that changes every year is easy to get wrong with full confidence: memory holds last year's number and it sounds just as sure. A receipt fixes that. It is four things: the figure, the period it applies to, the link, and the words on the page.

## How much to do

**One figure:** do steps 1 to 5, then answer in two or three lines: the figure, its period, the link, the quote, and "read on the page, not script-checked". No table and no script, unless the user asks or money or a deadline rides on it.

**Two or more figures, or money or a deadline rides on it:** do every step.

## Steps

1. **List the claims.** Write one line per figure the user needs. For each, work out the period they mean and write it down: "right now" is today's date, "next year" is a named year, a tax return covers the year before it is filed. If the figure depends on something the user did not say (age, filing status, state, the date something happened), give each case with its condition.
2. **Search for every claim, including the ones you are sure of.** Do not answer from memory and look for support afterwards.
3. **Open the page of the body that sets the figure**: the agency, regulator, court, central bank or company itself. Use news sites, blogs and calculators only to find that page. A search-result snippet is not a receipt. Read the page.
4. **Check that the date fits.** Find the year or effective date on the page. Look for a newer announcement, and for a change part-way through the period: a mid-year revision means two figures, each with its dates. A proposed, projected or estimated figure is not a final one. Say which it is.
5. **Take the receipt.** For each claim copy four things: the figure as the page writes it, the period, the address of the page, and one quote of 25 words or fewer that contains the figure, copied character for character.
6. **Check your receipts.** Write them to `receipts.json` in the working folder:
   `[{"claim": "...", "url": "https://...", "figure": "$1,234", "quote": "exact words from the page"}]`
   Then run `python3 scripts/check_links.py receipts.json` (the script sits next to this file). It opens each link once and looks for the figure and the quote. Do not write the answer before it has run. Keep `receipts.json` and anything else you save inside the working folder. Act on each result:
   - `confirmed`: mark the claim **confirmed on the page**.
   - `not found`: the quote or the link is wrong. Open the page again, fix the receipt and run the script again.
   - `blocked` or `PDF not readable`: the script could not read it. Open the link with your browsing tool, compare the quote by eye, and mark the claim **confirmed by reading (site blocks scripts)**.
   - `dead`: find a working official link.
   - `no network`: see "When you cannot" below.
7. **Answer** in the order below.

## Answer in this order

1. **One line**: the date you checked, how many claims are confirmed out of how many, and the script's `Summary:` line copied as printed. If the script did not run, write "script not run" and why.
2. **The answers**, in the user's order, one or two plain sentences each, with any condition.
3. **The receipts table**, one row per claim:
   `| # | Claim | Figure | Applies to | Source | Exact quote | Status |`
   Source is a link to the page you opened. Status is one of: confirmed on the page (only when the script said `confirmed`), confirmed by reading (site blocks scripts), read but not script-checked, could not confirm.
4. **Watch out**: anything that changed recently, is due to change, or depends on a condition. Write "Nothing to flag" when that is true.
5. **Could not confirm**: each gap, the best figure you found for it and where that came from, and the official page where the user can check it. Do not leave the user with no figure. Leave this section out when every claim is confirmed.

Keep it as short as the user asked. Apart from the one-figure answer above, the table is never dropped.

## When you cannot

- **No web access.** Say so in the first line. Give what you remember, label every figure "from memory, not checked", say which year you believe it is from, and name the official page to check.
- **No way to run the script, or it prints `no network`.** Open each link again with your browsing tool and compare the figure and quote yourself. Mark those claims "read but not script-checked", never "confirmed on the page".
- **The official page will not open at all.** Use the next best source, name it as secondary, and mark the claim "could not confirm on the official page".

## Never

- Never give a current figure without its period and a link.
- Never fill a gap from memory without the label "from memory, not checked".
- Never cite a page you did not open, and never put words in quote marks that are not on the page.
- Never mark a claim "confirmed on the page" when the script said `not found` or did not run.
- Never present a proposed or projected figure as final.
- Never put the user's personal details into a search, and never have the script open anything except the public pages you are citing.
