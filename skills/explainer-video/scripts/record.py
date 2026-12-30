#!/usr/bin/env python3
"""Turns one HTML page with animation into an MP4, one exact frame at a time.

  python3 record.py scenes.html video.mp4 --seconds 60
  python3 record.py scenes.html --layout --seconds 60      # no video: report small or badly placed text

Needs two programs already on this machine: ffmpeg, and Chrome, Chromium or Edge.
If one is missing it says so and stops. It installs nothing and the page gets no internet.

The page: CSS animations with delays counted from 0, and, if needed, a function window.seek(seconds)
that draws anything CSS cannot (a number counting up). Nothing may depend on the real clock.
Python standard library only. Linux, macOS, or WSL on Windows.
"""
import argparse, base64, glob, json, os, re, shutil, signal, subprocess, sys, tempfile, time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

NAMES = ["google-chrome", "google-chrome-stable", "chromium", "chromium-browser", "microsoft-edge", "chrome"]
PLACES = ["/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
          "/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge",
          "~/.cache/ms-playwright/chromium-*/chrome-linux*/chrome",
          "~/.cache/ms-playwright/chromium_headless_shell-*/chrome-*/*headless*shell",
          "~/Library/Caches/ms-playwright/chromium-*/chrome-mac*/*.app/Contents/MacOS/*"]
SEEK = """(async t => { if (!window.__ready) { await document.fonts.ready; window.__ready = 1; }
  if (window.seek) await window.seek(t);
  for (const a of document.getAnimations({subtree: true})) { a.pause(); a.currentTime = t * 1000; }
  await new Promise(r => requestAnimationFrame(() => r())); })(%s)"""
LAYOUT = """(() => { const W = innerWidth, H = innerHeight, out = [];
  const seen = e => { let o = 1; for (; e; e = e.parentElement) { const s = getComputedStyle(e);
    if (s.visibility == 'hidden' || s.display == 'none') return 0; o *= +s.opacity; } return o; };
  const walk = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT); let n;
  while (n = walk.nextNode()) { const text = n.data.trim(); if (!text) continue;
    const e = n.parentElement; if (['SCRIPT', 'STYLE'].includes(e.tagName) || seen(e) < .5) continue;
    const r = document.createRange(); r.selectNodeContents(n); const b = r.getBoundingClientRect();
    if (!b.width || b.right < 0 || b.left > W || b.bottom < 0 || b.top > H) continue;
    let px = parseFloat(getComputedStyle(e).fontSize);
    const svg = e.ownerSVGElement; if (svg) px *= e.getScreenCTM().a;
    out.push([text.slice(0, 50), Math.round(px), b.left < W * .05 || b.right > W * .95 || b.top < H * .05 || b.bottom > H * .95]); }
  return out; })()"""


# What is really open: a browser that cannot read the file shows its own error page, and that page records just as well.
OPENED = """(() => ({at: location.href, doc: document.URL, any: !!document.body && (document.body.innerText.trim() != ''
  || !!document.body.querySelector('svg, canvas, img, video, div, span'))}))()"""


class NotShown(Exception):
    """The browser runs but does not show the page."""


class Browser:
    """Talks to Chrome through a pipe (two file handles), so no port is opened."""
    def __init__(self, exe, page, width, height, sandbox=True):
        self.home = tempfile.mkdtemp(prefix="record-")
        tmp = os.path.join(self.home, "tmp"); os.mkdir(tmp)      # the browser's own temporary files, so they go too
        r_in, self.w = os.pipe()
        self.r, w_out = os.pipe()
        def wire():
            a, b = os.dup(r_in), os.dup(w_out)      # copies first, so 3 and 4 cannot overwrite each other
            os.dup2(a, 3); os.dup2(b, 4)
        cmd = [exe, "--headless", "--remote-debugging-pipe", "--disable-gpu", "--hide-scrollbars", "--mute-audio",
               "--no-first-run", "--disable-extensions", "--disable-background-networking", "--disable-dev-shm-usage",
               "--force-color-profile=srgb", f"--user-data-dir={self.home}"] + ([] if sandbox else ["--no-sandbox"]) + ["about:blank"]
        self.p = subprocess.Popen(cmd, preexec_fn=wire, close_fds=False, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                                  start_new_session=True, env={**os.environ, "TMPDIR": tmp})
        os.close(r_in); os.close(w_out)
        self.buf, self.n, self.session = b"", 0, None
        try:
            tab = self.call("Target.createTarget", url="about:blank")["targetId"]
            self.session = self.call("Target.attachToTarget", targetId=tab, flatten=True)["sessionId"]
            self.call("Emulation.setDeviceMetricsOverride", width=width, height=height, deviceScaleFactor=1, mobile=False)
            self.call("Network.enable")
            self.call("Network.setBlockedURLs", urls=["http://*", "https://*", "ws://*", "wss://*"])
            self.call("Page.enable")
            error = self.call("Page.navigate", url=page.as_uri()).get("errorText")
            if error:
                raise NotShown(f"it could not open the page ({error})")
            self.wait("Page.loadEventFired")
            now = self.js(OPENED)
            if not (now["at"].startswith("file:") and now["doc"].startswith("file:")):
                raise NotShown("it shows its own error page, not yours")
            if not now["any"]:
                raise NotShown("the page opened but is empty")
        except BaseException:
            self.close()
            raise

    def read(self):
        while b"\0" not in self.buf:
            chunk = os.read(self.r, 1 << 20)
            if not chunk:
                raise RuntimeError("the browser closed")
            self.buf += chunk
        raw, self.buf = self.buf.split(b"\0", 1)
        return json.loads(raw)

    def call(self, method, **params):
        self.n += 1
        msg = {"id": self.n, "method": method, "params": params}
        if self.session:
            msg["sessionId"] = self.session
        data = json.dumps(msg).encode() + b"\0"
        while data:
            data = data[os.write(self.w, data):]
        while True:
            m = self.read()
            if m.get("id") == self.n:
                if "error" in m:
                    raise RuntimeError(f"{method}: {m['error'].get('message')}")
                return m["result"]

    def wait(self, event):
        while self.read().get("method") != event:
            pass

    def js(self, code):
        r = self.call("Runtime.evaluate", expression=code, awaitPromise=True, returnByValue=True)
        if "exceptionDetails" in r:
            d = r["exceptionDetails"]
            sys.exit("The page has a script error: " + (d.get("exception", {}).get("description") or d.get("text", ""))[:300])
        return r["result"].get("value")

    def close(self):
        try:
            os.killpg(self.p.pid, signal.SIGKILL)      # the browser and every helper process it started
        except OSError:
            self.p.kill()
        self.p.wait()
        os.close(self.w); os.close(self.r)
        for _ in range(20):                            # a helper can still be writing for a moment
            shutil.rmtree(self.home, ignore_errors=True)
            if not os.path.exists(self.home):
                break
            time.sleep(.1)


def find_browsers():
    found = [shutil.which(n) for n in NAMES if shutil.which(n)]
    for pattern in PLACES:
        found += [h for h in sorted(glob.glob(os.path.expanduser(pattern)), reverse=True) if os.access(h, os.X_OK)]
    if found:
        return found
    sys.exit("STOP: no Chrome, Chromium or Edge found. Install one yourself, then run this again. Nothing was installed.")


def start(browsers, page, w, h):
    """The first browser that starts. Inside another sandbox (Codex, a container) Chrome cannot start its own,
    so each is tried a second time without it: the page is a local file and gets no internet."""
    why, shown = [], True
    for exe in list(browsers):
        for sandbox in (True, False):
            try:
                b = Browser(exe, page, w, h, sandbox)
                browsers[:] = [exe]           # the next workers go straight to the one that works
                return b
            except NotShown as e:
                why.append(f"{exe}: {e}"); shown = False
                break                         # it runs, so a second try would show the same
            except Exception as e:
                why.append(f"{exe}: {e}")
    why = "\n  ".join(dict.fromkeys(why))
    if not shown:
        sys.exit(f"STOP: no browser here could show {page}. Nothing was recorded.\n  {why}\n"
                 "Check that the file can be read and is not empty. Some browsers cannot see /tmp or hidden folders: "
                 "move the page to an ordinary folder in your home folder and run this again.")
    sys.exit(f"STOP: a browser was found but none would start. Nothing was recorded.\n  {why}")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("page"); ap.add_argument("out", nargs="?")
    ap.add_argument("--seconds", type=float, required=True)
    ap.add_argument("--fps", type=int, default=30)
    ap.add_argument("--width", type=int, default=1080); ap.add_argument("--height", type=int, default=1920)
    ap.add_argument("--min-type", type=int, default=60, help="smallest type size in px (default 60)")
    ap.add_argument("--layout", action="store_true"); ap.add_argument("--workers", type=int, default=4)
    a = ap.parse_args()
    signal.signal(signal.SIGTERM, lambda *_: sys.exit("Stopped."))      # so the temporary folders go too
    page = Path(a.page).resolve()
    if not page.is_file():
        sys.exit(f"STOP: no such page: {page}")
    if os.name == "nt":
        sys.exit("STOP: this helper runs on Linux, macOS or WSL, not in plain Windows.")
    browsers = find_browsers()
    if a.layout:
        b, found = start(browsers, page, a.width, a.height), {}
        try:
            for i in range(int(a.seconds * 2)):
                b.js(SEEK % (i / 2))
                for text, px, outside in b.js(LAYOUT):
                    for bad, what in ((px < a.min_type, f"type {px} px, under {a.min_type}"), (outside, "inside the outer 5% of the frame")):
                        if bad:
                            found.setdefault((re.sub(r"\d", "#", text), what), []).append((i / 2, text))
        finally:
            b.close()
        # one sighting is a word flying in or out; two or more is where it sits. Counting numbers are grouped.
        found = {k: v for k, v in found.items() if len(v) > 1}
        for (_, what), at in found.items():
            print(f"LOOK  {at[0][0]:5.1f} s to {at[-1][0]:.1f} s  {what}:  {at[-1][1]}")
        print(f"Layout: {len(found)} thing(s) to look at. Text drawn as a picture or on a canvas is not checked.")
        return
    if not a.out:
        sys.exit("STOP: give the name of the video to write, or --layout.")
    if not shutil.which("ffmpeg"):
        sys.exit("STOP: ffmpeg is not installed, so no video can be made. Install it yourself, then run this again.")
    total = round(a.seconds * a.fps)
    k = max(1, min(a.workers, os.cpu_count() or 1))
    start(browsers, page, a.width, a.height).close()      # settle on one browser before the workers start
    frames = Path(tempfile.mkdtemp(prefix="frames-"))
    def work(j):
        b = start(browsers, page, a.width, a.height)
        try:
            for i in range(total * j // k, total * (j + 1) // k):
                b.js(SEEK % (i / a.fps))
                shot = b.call("Page.captureScreenshot", format="jpeg", quality=95)["data"]
                (frames / f"{i:06d}.jpg").write_bytes(base64.b64decode(shot))
        finally:
            b.close()
    try:
        with ThreadPoolExecutor(k) as pool:
            list(pool.map(work, range(k)))
        r = subprocess.run(["ffmpeg", "-y", "-v", "error", "-framerate", str(a.fps), "-i", str(frames / "%06d.jpg"),
                            "-vf", "scale=out_range=tv:out_color_matrix=bt709,format=yuv420p", "-c:v", "libx264", "-crf", "18",
                            "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", "-color_range", "tv",
                            "-movflags", "+faststart", a.out], capture_output=True, text=True)
    finally:
        shutil.rmtree(frames, ignore_errors=True)
    if r.returncode:
        sys.exit("STOP: ffmpeg failed: " + r.stderr[-400:])
    print(f"Wrote {a.out}: {total} frames at {a.fps} a second. Now run check_video.py on it.")


if __name__ == "__main__":
    main()
