---
name: screenshot-to-site
description: Rebuild a web page from a screenshot as a real, working page, then photograph the result, compare it with the screenshot and fix the biggest differences first. Use when the user gives a screenshot, mockup or picture of a page and says "rebuild this", "make this a website", "turn this screenshot into a page", "copy this design", "match this picture" or "my old site is gone and this is all I have". Also for a photo of a sketch.
---

# Screenshot to site

A page that looks right to you can be 40 px off by the footer. So measure the picture before you build, and compare after.

Rebuild only pages the user owns or may copy. A design, a logo and photos can belong to someone else. If the page is clearly another company's, say this in one line and ask before you build. Leave out sign-in and payment forms that imitate a real company.

The helper `scripts/pixels.py` sits next to this file. It needs only `python3`. It installs nothing.

## Steps

1. **Look at every picture.** Open each one. If it is long, look at it in parts at full size: small text is misread when a tall picture is shrunk. Write down all the words exactly as shown, the sections in order, what looks clickable, and which parts are photos.
2. **Measure.** Run `python3 scripts/pixels.py measure SHOT.png` for each picture. It prints the size, the flat colours, and the top, height, left and right of every line of text and rule. From that, work out:
   - the picture's scale: a phone picture 750 to 1300 px wide was taken at 2x or 3x, so divide by that
   - the column: its left edge, its right edge, its width
   - each type size: line spacing is the distance between the tops of two lines in one paragraph; font size is usually that divided by 1.4 to 1.7
   - the gaps between sections, and what changes between the computer picture and the phone picture
3. **Build the structure first**, in one `index.html` with its styles inside: real headings, real text, real links and buttons, one set of content for all widths. Then the styles, from your measurements. One `@media` rule, or a few, turns the computer look into the phone look.
   - For fonts, name the likely one, a common fallback, and always end with `serif` or `sans-serif`: without that, each browser fills a missing font its own way. Compare letter shapes and line ends with the picture to choose. If it looks like a free web font, load that font and tell the user the page needs the internet for it. The wrong font moves every line, so settle this first.
   - Fonts: one name can cover several files. Get the complete one, with the optical size axis (opsz) if the font has it, and check it by measuring how wide a few lines of the picture are.
   - For a photo, draw a plain box of the same size and label it as a placeholder.
   - Point unknown links at `#` or the matching section and list them; never guess an address.
4. **Photograph and compare.** Run `python3 scripts/pixels.py try index.html SHOT.png` for each picture. It takes the picture at the right width, prints the match, saves a difference picture in `pixel-check/`, and lists where the two part, from the top down.
   Leave each photo out with `--skip LEFT,TOP,WIDTH,HEIGHT` (its box in the screenshot): your placeholder cannot match it.
   A screenshot from another browser or computer may use other fonts and draw letters differently, so the match can stay low on a good rebuild. When every line starts and ends within 1 or 2 px, stop, whatever the score says.
   Read "ink match", not "all pixels": an empty page can score over 90% on "all pixels", because most of a page is background.
5. **Fix from the top down.** The first wrong line moves everything under it, so fix that one first. A line that ends at another place means the font, the size, the weight or the letter spacing is off. A line that starts too low means a gap or a line height is off. Open the difference picture and your page's picture as well: the numbers do not tell you what a shape is.
6. **Repeat steps 4 and 5, five rounds at most.** Check every size in each round, because a fix for one can break the other. Stop when a round gains under 1 point. In my test the best page reached 90% within 2 px (69% ink match), so do not promise a full match. Keep the best version, not the last one.
7. **Read the words once more**, your page against the pictures, line by line. A wrong name costs almost no pixels.
8. **Report**, in a few lines:
   - the ink match at each size, first round and last round, and how many rounds
   - what does not match, and why
   - placeholders, links without an address, and words you could not read
   - what you did not check

## If the helper cannot take the picture

It says so and exits with code 2: no browser would run. If you have your own way to photograph a page, use it at the same width and run `python3 scripts/pixels.py compare SHOT.png YOURS.png`. If not, check your measurements against your styles by arithmetic, and say in your first line that you did not see the page.

If the picture is a photo of a sketch, skip the pixel match. Follow its order, words and proportions, choose plain styles, and compare by eye.

## Never

- Never put the screenshot, or a cut-out of it, in the page as a picture. The words must be text and the links must be links.
- Never look for the original site or its code unless the user asks. The picture is the source.
- Never report a match you did not measure, or give "all pixels" as the score.
- Never fix the page in place with one position per line of text to win pixels. It breaks at every other width.
- Never install a browser or a package, or switch off a sandbox, without asking first.
- Never overwrite a page the user already has. Use a new folder if `index.html` exists.
