#!/usr/bin/env python3
"""Checks a finished video file and makes one picture of its frames to look at.

  python3 check_video.py video.mp4 --seconds 60
  python3 check_video.py video.mp4 --seconds 60 --width 1080 --height 1920 --sheet frames.png

Prints size, length, codec, frame rate and every stretch where the picture stands still for more
than 5 seconds, or for the whole video (a browser error page does that), then saves a sheet with one frame every 5 seconds. Needs ffmpeg and ffprobe.
It cannot read the words: open the sheet and do that. Python standard library only.
"""
import argparse, json, shutil, subprocess, sys
from pathlib import Path

ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
ap.add_argument("video"); ap.add_argument("--seconds", type=float, default=60)
ap.add_argument("--width", type=int, default=1080); ap.add_argument("--height", type=int, default=1920)
ap.add_argument("--sheet", default="frames.png")
a = ap.parse_args()
for tool in ("ffmpeg", "ffprobe"):
    if not shutil.which(tool):
        sys.exit(f"STOP: {tool} is not installed, so the video was NOT checked. Say so.")
if not Path(a.video).is_file():
    sys.exit(f"STOP: no such file: {a.video}")
p = subprocess.run(["ffprobe", "-v", "error", "-show_format", "-show_streams", "-of", "json", a.video], capture_output=True, text=True)
info = json.loads(p.stdout or "{}")
v = next((s for s in info.get("streams", []) if s.get("codec_type") == "video"), None)
if not v:
    sys.exit("PROBLEM  the file does not open as a video")
length, bad = float(info["format"]["duration"]), 0


def say(ok, text):
    global bad
    bad += not ok
    print(("ok       " if ok else "PROBLEM  ") + text)


say((v["width"], v["height"]) == (a.width, a.height), f"size {v['width']} x {v['height']} (wanted {a.width} x {a.height})")
say(abs(length - a.seconds) <= 5, f"length {length:.1f} s (wanted {a.seconds:.0f}, within 5)")
say(v["codec_name"] == "h264" and v.get("pix_fmt") == "yuv420p", f"codec {v['codec_name']}, {v.get('pix_fmt')} (h264 and yuv420p play almost everywhere)")
n, d = map(int, v["avg_frame_rate"].split("/"))
say(n / max(d, 1) >= 23, f"{n / max(d, 1):.0f} frames a second")
print("         sound: " + ("yes" if any(s.get("codec_type") == "audio" for s in info["streams"]) else "none"))
w, h = 108, 192
raw = subprocess.run(["ffmpeg", "-v", "error", "-i", a.video, "-vf", f"fps=1,scale={w}:{h},format=gray", "-f", "rawvideo", "-"], capture_output=True).stdout
pics = [raw[i:i + w * h] for i in range(0, len(raw) - w * h + 1, w * h)]
still = [sum(abs(x - y) > 12 for x, y in zip(p, q)) < w * h * .001 for p, q in zip(pics, pics[1:])]
# A browser's error page records as one still picture. A short video of it has no stretch over 5 s, so look at the whole video too.
raw = subprocess.run(["ffmpeg", "-v", "error", "-i", a.video, "-vf", f"fps=5,scale={w}:{h},format=gray", "-f", "rawvideo", "-"], capture_output=True).stdout
fine = [raw[i:i + w * h] for i in range(0, len(raw) - w * h + 1, w * h)]
moves = any(sum(abs(x - y) > 12 for x, y in zip(fine[0], q)) >= w * h * .001 for q in fine[1:]) if fine else False
say(moves, "the picture moves" if moves else "NOTHING moves in the whole video. This is one still picture, perhaps a browser error page: open the sheet")
run, stretches = 0, []
for i, s in enumerate(still + [False]):
    if s:
        run += 1
    else:
        if run > 5:
            stretches.append((i - run, i))
        run = 0
say(not stretches, "no stretch over 5 s without movement" if not stretches else "stands still: " + ", ".join(f"{x} s to {y} s" for x, y in stretches))
subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", a.video, "-vf", f"fps=1/5:round=up,scale=360:-2,tile=6x{max(1, -(-int(length) // 30))}:padding=8", "-frames:v", "1", a.sheet])
print(f"\nSaved {a.sheet}, one frame every 5 seconds. Open it and read every word and number.")
print(f"Summary: {'all file checks passed' if not bad else str(bad) + ' problem(s)'}. The words were not checked.")
sys.exit(1 if bad else 0)
