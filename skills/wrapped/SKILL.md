---
name: wrapped
description: Use when the user has a file of things that happened over time and wants it turned into a year-in-review story they can share, such as a bank or card export, a calendar file, step counts, listening or viewing history, orders, workouts, messages or public data. Makes one phone-first web page of big-number cards and one share picture, with every number computed by code and checked against the file. Also use when the user says "my year in review", "wrap up my year", "turn this export into something I can share" or "what did my year look like". Not for a recap of a meeting, a chat or a document, or for a plain total.
---

# Wrapped: a year in review where every number is true

People share the number that surprises them. That is also the number most likely to be a mistake in the file. So look first, compute second, design third, and check last.

## Steps

1. **Look at the file before you plan a card.** Run `python3 scripts/look_first.py FILE` (it sits next to this file; it reads .csv, .tsv, .json and .ics). It prints the period the file really covers, half-finished days, repeated rows, blanks, placeholders such as "Unspecified", times stamped exactly midnight, and labels that start or stop part-way through. Act on every `!` line. Look into each `?` line before you call it a trend.
2. **Write down the rules** in two or three lines before computing: the exact period, what one row means, what "night" or "week" means, what you leave out and how many rows that is. Someone who only reads the page must be able to find them.
3. **Compute the cards with code.** Make every card the user asked for, then add up to 7 to 10 in all. If they asked for a place and the file holds only a code, give the place its everyday name too and say the name came from you, not the file:
   - the total, and the usual day
   - the top thing, with its share of the total
   - the biggest day and the biggest night. A night runs from evening into the next morning, so do not cut it at midnight.
   - the top place, person or category. When groups differ in size, say it is a raw count, or give a rate and name where the group sizes came from.
   - a comparison that makes a number feel real
   - one surprise
   - what the file cannot tell
4. **Attack the surprise.** Try to break it before you print it: is it a blank or a placeholder, one repeated event, a system stamping the same time, a renamed label, a part-finished month, a few rows with one odd value? Read 20 of the rows behind it. If it survives, print it. If it does not, pick another.
5. **Ask if a big total is really one place.** For the largest categories, count the rows per place, sender, shop or machine (whatever the file has) and compare the first with the second. If the first is more than twice the second, or many rows share one exact time, look into it before you print the total, and say in "About these numbers" what the file can prove and what it cannot. If the place could be one home or one person, tell the user and keep it off the page.
6. **Save the facts.** Have the code write `facts.json`: `[{"card": "...", "shown": ["every number as the card prints it"], "value": 0, "how": "one line"}]`. Give each card its own fact, with the card's name in `card`. Numbers that may stand on any card, such as the year and the period, go in one fact with `"card": "*"`. Compute each headline number a second way (another tool or another query) and compare.
7. **Build `index.html`**, one file that works offline:
   - each card is a `<section data-card="...">` whose name is exactly the `card` name of its fact, so the check can tell a number on the wrong card
   - one idea per card, the number biggest, one sentence of plain words under it
   - made for a 375 px wide phone: nothing scrolls sideways, body text 16 px or larger, small print 13 px or larger, strong contrast
   - all text visible without a script or an animation finishing
   - labels written the way people talk, not the way the database writes them
   - the period on the first card. "So far" if the year is not over.
   - a last card, "About these numbers": the source, the period, what was left out with counts, what could not be placed
   - your own look. Do not copy another company's name, logo or design.
8. **Make `share.png`**, 1080 x 1350 or 1080 x 1080: three to five numbers, the period, the source. Nothing on it that is not in `facts.json`. If you have no browser to draw it with, use an image library that is already installed.
9. **Check.** Run `python3 scripts/check_cards.py index.html facts.json share.png`. Fix every `NO FACT` (nothing computed it) and every `ON THE WRONG CARD` (right number, wrong place), and give a name to each card marked `?`. It cannot see two numbers swapped inside one card, or a right number with a wrong label. Then open the page at 375 px wide, look at each card and at the picture, and read each number against `facts.json`.
10. **Answer** in this order: what you made; the surprise in one line; the period; what you left out and how many rows; anything you could not check.

## When it is somebody's own life

- Before building, look for account numbers, full names, addresses, health details and exact locations. Keep them off the page and the picture. Group or rename instead, and tell the user what you left off.
- When a number points at one person, home or small group, keep it general on the page. A count can be public and still be about somebody.
- A bank export mixes spending with transfers, refunds and card payments. Separate them before you add anything up.
- A calendar export holds repeating events as one entry. Say if you expanded them.
- The page and the picture stay in the working folder. The user decides whether to share them.

## When you cannot

- **No way to run code:** say so first. Do not make number cards from reading the file by eye.
- **The file is too big to load:** read it line by line. Never swap in a sample without saying so on the page.
- **No browser:** say the page was not looked at on a phone screen, and make the picture another way.
- **The file covers part of a year:** call it that part. Do not stretch it to a year.

## Never

- Never put a number on the page or the picture that code did not compute from the file.
- Never let a blank or a placeholder win a card.
- Never call an unfinished month or day the quietest.
- Never explain why something happened unless the file shows it. Say "the file does not say why".
- Never send the data anywhere, upload it, load anything on the page from the internet, install anything without telling the user, or change the original file.
