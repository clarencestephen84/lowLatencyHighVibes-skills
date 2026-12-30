---
name: explainer-video
description: Use when the user wants a short explainer video, animated clip, reel, short, or "a video for my phone" on any subject, as a finished MP4 file. Writes a storyboard, builds the scenes as one animated HTML page, records it frame by frame, joins the frames with ffmpeg, then checks the finished file and every number on screen before saying it is done. Also use for "turn this into a video", "make a 60-second video about..." or "animate this fact sheet".
---

# Explainer video

You can hand back a real video file. You draw it as an animated web page, photograph the page once per frame, and join the photographs. It costs nothing and uses no stock footage.

## Check first

Run `command -v ffmpeg`. The recorder also needs Chrome, Chromium or Edge. The recorder finds the browser itself, so do not test it by hand. If either is missing, say which one, say how the user can install it, and stop. Do not install anything without asking.

## Steps

1. **Pin the facts.** List every figure the video will show, each with its source: a file the user gave, or a page you opened. Work out every sum with code, not in your head, and follow the source's rounding rule. If the user's own request holds a figure or a belief the sources contradict, use the source, and plan a scene that shows the correct figure.
2. **Write the storyboard** in `storyboard.md`: 6 to 8 scenes, one idea each, in this order:
   - Scene 1 (under 4 seconds): the surprise, as a number or a question. No title card, no logo. The picture and the first words are on screen from the very first frame: nothing is blank in the first second.
   - Middle: one step of the answer per scene. Keep the thing being explained (the coin, the bill, the bar) on screen from scene to scene and change it, so the viewer sees what happened to it.
   - Last: the answer in one line, held for at least 4 seconds, with the source and its date. The source is the agency, company or person that published the figure ("Source: Social Security Administration, October 2026"), never the name of a file such as facts.md. If the file does not say who published it, leave the source line off, say so in your answer and ask. Do not invent one.
   For each scene write: start and end second, the words on screen (12 at most), the figures, what is drawn, and what moves.
   Then choose the **cast**: one character or object the viewer would know at a glance (a person, a house, a bus, a dog), drawn from simple shapes. It appears in at least half the scenes and reacts: happy at the good news, surprised at the catch.
3. **Give people time to read.** Allow one second plus a third of a second per word after the words have arrived. If it does not fit, cut words, not seconds.
4. **Build one page**, `scenes.html`, 1080 by 1920:
   - Type 60 px or larger, key numbers 160 px or larger. Only a source line or a small label may be smaller. Aim for 40 px or larger everywhere; in our test one source line came out at 39.
   - Keep words and numbers at least 90 px from the sides and 160 px from the top and bottom: phone apps cover those areas.
   - Warm and bright beats dark and plain. One background, three or four colours with one meaning each, strong contrast, one typeface already on the machine.
   - Draw the cast and the props with SVG shapes. Every scene has a picture as well as words, and the picture shows the idea: a level dropping in a tank, two bars in true proportion, a door closing.
   - Fill the frame. Words and picture together take up most of the height between the margins. No scene is only a card of numbers.
   - Lines arrive one at a time, in the order they should be read, with a small bounce or slide.
   - Move with CSS animations whose delays count from second 0. For what CSS cannot do, such as a number counting up, define `window.seek(seconds)` and draw from that value only. No timers, no clock, no random values.
   - Something moves at least every 3 seconds. Each scene leaves fully before the next one's words arrive.
5. **Check the layout before recording**: `python3 scripts/record.py scenes.html --layout --seconds 60` (the scripts sit next to this file). Fix each `LOOK` line or be able to say why it is fine.
6. **Record**: `python3 scripts/record.py scenes.html video.mp4 --seconds 60`. This takes several minutes. Let it finish.
7. **Check the finished file**: `python3 scripts/check_video.py video.mp4 --seconds 60 --sheet frames.png`. Fix every `PROBLEM`.
8. **Look at it.** Open `frames.png`. Then pull second 0 and second 1, which must not be empty, and the settled moment of each scene at full size with `ffmpeg -ss SECOND -i video.mp4 -frames:v 1 scene-N.png` and open each. Ask: does anything overlap, run off, or sit half gone? Can it be read at the size of a phone? Is any scene half empty, or only text? Would someone who does not care about the subject keep watching? If not, fix the weakest two scenes and record again.
9. **Compare every figure on screen with step 1's list**, one by one. Any mismatch: fix the page, record again, repeat steps 7 to 9.

## Say when done

- The file name, its length, size and frame rate, copied from the checker, and whether it has sound.
- The answer the video gives, in one sentence, and any figure of the user's that you corrected.
- How it was made, in one line.
- Every attempt that failed or was thrown away, one line each: a recording that stopped, a version you replaced, a tool that would not start. "None" if there were none.
- A table: figure on screen, where it comes from.
- What you did not check, and anything the viewer could misread.

## When you cannot

- **The recorder does not start.** Use another free way that is already on the machine to photograph the page or draw the frames. Then do steps 7 to 9 the same way.
- **You cannot run programs at all.** Say so first. Give the storyboard and the one-page animation, and tell the user to open it in a browser and record the screen. Never say a video was made.

## Never

- Never say the video is done before you have opened frames of the finished file.
- Never put a figure on screen that is not in your list from step 1.
- Never use a real company's or agency's logo, or music, footage or a voice the user has no right to.
- Never install a program, use a paid service, or send the user's facts to a website without asking.
