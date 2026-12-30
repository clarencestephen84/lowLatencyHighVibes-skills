---
name: check-my-page
description: Opens a finished web page in a real browser at phone and desktop width, looks at the screenshots, reads the console for errors, tries the main action with a normal, an empty and a silly input, checks that numbers which should add up do, fixes what is wrong, then reports what was tested and what was not. Use after building a new page, calculator, form or small web tool, or after changing how one works or is laid out, before saying it is done. Also use when the user says "make me a web page", "build me a little tool", "does this page work", "check my page" or "will it work on my phone". Not for a small edit to wording, a colour or a link.
---

# Check my page

Code that reads well can still be a page that is cut off on a phone, shows `NaN`, or is a cent out. You cannot know until you open it and use it. Do this before you tell the user the page is done.

If the same message asks you to build or change a page, do that first, then run these steps before you answer.

**Small edit?** If only wording, a colour or a link changed and nobody asked for a check, do not run these steps. Look at the changed line once, and say the page was not re-tested.

## Steps

1. **Write down your cases before you look.** At least three, each with the result you expect, worked out separately from the page (by hand or in a few lines of code):
   - a normal input
   - an empty input (nothing typed, or a required box left blank)
   - a silly input (a negative number, zero, letters in a number box, a huge number, a very long name)
   - if the page shows parts of a total, one where the parts do not divide evenly, so plain rounding would leave them a cent out
2. **Open the page.** Run `python3 scripts/look.py PAGE.html` (it sits next to this file). It uses a browser that is already on the computer (Playwright, Chrome, Chromium or Edge), saves `look-shots/phone.png` (375 px wide) and `look-shots/desktop.png` (1280 px wide), and prints a report. It installs nothing.
3. **Look at both screenshots.** Open the image files and look. Check that nothing is cut off, overlapping or running off the right edge, that the text is readable, that buttons are big enough for a thumb, and that the main thing is easy to find.
4. **Read the report.** Deal with every line that is not clean: errors, files that failed to load, sideways scrolling, text under 12 px, tap targets under 40 px tall, inputs without a label, `NaN` or `undefined` on screen. If the page needs the internet (a font or library from another site), either build it in or tell the user it will not work offline.
5. **Try the main action with each case.** Run it again with steps, one case at a time:
   `python3 scripts/look.py PAGE.html --out look-shots/normal --js "type('#amount','250'); click('Calculate')"`
   `type`, `click` and `await sleep(ms)` are provided; any other JavaScript works too. Each run starts from a clean page with nothing remembered. Then compare the text on screen with the result you expected in step 1:
   - the normal case gives your number exactly
   - parts add up to the total, to the cent (add them yourself)
   - bad input gives a plain message that says what to fix: no `NaN`, no blank, no result that looks valid
   - the longest name and the biggest number still fit on the phone screenshot
6. **Fix what is wrong, then run every case again**, not only the one that failed. A fix for one case often breaks another.
7. **Report in your answer**, in a few lines:
   - **Tested:** each case, what you typed, what came out, pass or fail
   - **Looked at:** the phone and desktop screenshots, and what you saw
   - **Fixed:** what you changed because of the checks
   - **Not tested:** everything you could not check (a real phone, other browsers, a screen reader, printing)
   Leave the screenshots in `look-shots/` and tell the user they are there.

## If no browser can be used

`look.py` says so and exits with code 2. This also happens when a browser is installed but the session is locked down. Then:

1. Say it in the first line of your report: "I could not open this page in a browser."
2. Run the page's own calculation code outside the browser, if a JavaScript runtime such as `node` is there. Copy the functions out as they are, do not rewrite them, then run every case and print what comes out next to what you expected. Finding that a function exists is not a test.
3. If you cannot run code at all, walk each case through the code by hand, line by line, and write down the values.
4. Read the layout rules for the phone: a viewport meta tag, no fixed width over 375 px, no font under 12 px, no button or input under 40 px tall, long words allowed to wrap.
5. In the report, mark each case "run outside the browser" or "checked by reading, not by opening", and give the user the three cases to try themselves. It takes one minute.

## Never

- Never say "done", "works" or "tested" about a page you did not open, unless you also say you did not open it.
- Never describe a screenshot you did not open and look at.
- Never install a browser or a package, or switch off a sandbox, without asking the user first.
- Never change a case to make it pass. Fix the page.
- Never delete or overwrite the user's files to make room for your checks.
