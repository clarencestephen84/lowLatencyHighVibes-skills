#!/usr/bin/env python3
"""Measure a screenshot, and check a web page against it, pixel by pixel.

  python3 pixels.py measure SHOT.png              size, colours, and where every line of text and rule sits
  python3 pixels.py try PAGE.html SHOT.png        photograph PAGE at SHOT's width, then compare the two
  python3 pixels.py compare SHOT.png OTHER.png    compare two pictures you already have
  ... --skip LEFT,TOP,WIDTH,HEIGHT                leave a photo out of the comparison (can be given more than once)

"try" saves what your page looks like and a difference picture in ./pixel-check/ and lists the
biggest differences from the top down. It needs a Chrome, Chromium or Edge already on this computer. It installs
nothing, and it uses a throwaway browser profile, so your own browser data is not touched. Exit code 2 = no browser worked.
Reads ordinary PNG files (8 bits per colour, not interlaced). Python standard library only. No network calls of its own.
"""
import glob, os, re, shutil, struct, subprocess, sys, zlib
from collections import Counter
from pathlib import Path

TOL = 8       # two colours count as the same when red, green and blue are each within 8 of 255
GRID = 12     # px between the points looked at when searching for flat areas
FLAGS = ["--disable-gpu", "--disable-software-rasterizer", "--disable-gpu-compositing",
         "--enable-unsafe-swiftshader", "--hide-scrollbars", "--no-first-run"]


def read_png(path):
    """(width, height, rows): each row is width * 3 bytes of red, green, blue."""
    try:
        data = Path(path).read_bytes()
    except OSError as e:
        sys.exit(f"Cannot open {path}: {e.strerror}")
    if data[:8] != b"\x89PNG\r\n\x1a\n":
        sys.exit(f"{path} is not a PNG file. Save the screenshot as PNG first.")
    pos, body, w, h, depth, kind, lace, palette = 8, b"", 0, 0, 8, 2, 0, b""
    while pos < len(data):
        n, tag = struct.unpack(">I4s", data[pos:pos + 8])
        chunk = data[pos + 8:pos + 8 + n]
        if tag == b"IHDR":
            w, h, depth, kind, _, _, lace = struct.unpack(">IIBBBBB", chunk)
        elif tag == b"PLTE":
            palette = chunk
        elif tag == b"IDAT":
            body += chunk
        pos += 12 + n
    if depth != 8 or lace:
        sys.exit(f"{path}: this kind of PNG (depth {depth}, interlaced {bool(lace)}) is not supported. Save it again as a plain PNG.")
    bpp = {0: 1, 2: 3, 3: 1, 4: 2, 6: 4}[kind]
    raw, size, prev, rows = zlib.decompress(body), w * bpp, bytearray(w * bpp), []
    for y in range(h):
        start = y * (size + 1)
        how, line = raw[start], bytearray(raw[start + 1:start + 1 + size])
        if how == 1:
            for i in range(bpp, size):
                line[i] = (line[i] + line[i - bpp]) & 255
        elif how == 2:
            line = bytearray((a + b) & 255 for a, b in zip(line, prev))
        elif how == 3:
            for i in range(size):
                line[i] = (line[i] + ((line[i - bpp] if i >= bpp else 0) + prev[i]) // 2) & 255
        elif how == 4:
            for i in range(size):
                a, c = (line[i - bpp], prev[i - bpp]) if i >= bpp else (0, 0)
                b = prev[i]
                pa, pb, pc = abs(b - c), abs(a - c), abs(a + b - 2 * c)
                line[i] = (line[i] + (a if pa <= pb and pa <= pc else b if pb <= pc else c)) & 255
        prev = line
        if kind == 2:
            row = bytes(line)
        else:
            row = bytearray(w * 3)
            for k in range(3):
                src = {6: k, 4: 0, 0: 0}.get(kind)
                row[k::3] = line[src::bpp] if src is not None else bytes(palette[v * 3 + k] for v in line)
            row = bytes(row)
        rows.append(row)
    return w, h, rows


def write_png(path, w, h, rows):
    chunk = lambda tag, d: struct.pack(">I", len(d)) + tag + d + struct.pack(">I", zlib.crc32(tag + d))
    Path(path).write_bytes(b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0))
                           + chunk(b"IDAT", zlib.compress(b"".join(b"\0" + bytes(r) for r in rows), 6)) + chunk(b"IEND", b""))


def pixels(row):
    return list(zip(row[0::3], row[1::3], row[2::3]))


def near(p, q):
    return abs(p[0] - q[0]) <= TOL and abs(p[1] - q[1]) <= TOL and abs(p[2] - q[2]) <= TOL


def flat_colours(w, rows):
    """Colours that fill large flat areas (page, panels, bars), biggest first: {colour: share of the picture}."""
    grid = [[tuple(r[x * 3:x * 3 + 3]) for x in range(GRID // 2, w, GRID)] for r in rows[GRID // 2::GRID]]
    c, n = Counter(), max(1, sum(map(len, grid)))
    for j in range(1, len(grid) - 1):
        up, mid, down = grid[j - 1:j + 2]
        for i in range(1, len(mid) - 1):
            if up[i - 1:i + 2] == mid[i - 1:i + 2] == down[i - 1:i + 2] == [mid[i]] * 3:
                c[mid[i]] += 1
    top = {k: v / n for k, v in c.most_common() if v / n >= 0.005}
    return top or {Counter(p for g in grid for p in g).most_common(1)[0][0]: 1.0}


def hexa(c):
    return "#%02x%02x%02x" % c


def bands(w, rows):
    """Runs of rows where something is drawn: a line of text, a rule, a panel edge. [top, bottom, left, right, colour]
    A row with nothing new on it is identical to the row above, whatever colour the panel under it is."""
    changed = [y for y in range(1, len(rows)) if rows[y] != rows[y - 1]]
    runs, out = [], []
    for y in changed:
        if runs and y - runs[-1][1] <= 3:
            runs[-1][1] = y
        else:
            runs.append([y, y])
    for top, end in runs:
        quiet = rows[top - 1]            # what the row looked like before anything was drawn
        base, left, right, c = pixels(quiet), w, 0, Counter()
        for y in range(top, max(end, top + 1)):
            if rows[y] == quiet:
                continue
            for x, (p, q) in enumerate(zip(pixels(rows[y]), base)):
                if p != q and not near(p, q):
                    left, right = min(left, x), max(right, x)
                    c[p] += 1
        if c:
            under = set(base)            # the page and panel colours the line sits on are not its own colour
            drawn = Counter({k: v for k, v in c.items() if k not in under}) or c
            out.append([top, max(end - 1, top), left, right, drawn.most_common(1)[0][0]])
    return out


def measure(path):
    w, h, rows = read_png(path)
    flats = flat_colours(w, rows)
    bs = bands(w, rows)
    print(f"{path}: {w} px wide, {h} px tall.")
    print("Flat areas (page, panels): " + ", ".join(f"{hexa(c)} {100 * v:.0f}%" for c, v in flats.items()))
    print("If a phone picture is about 750 to 1300 px wide, it was taken at 2x or 3x: divide every number by that.")
    tops = Counter(hexa(b[4]) for b in bs)
    print("Main colours of the lines below: " + ", ".join(f"{c} ({n})" for c, n in tops.most_common(8)))
    print("Things side by side share a row here: left and right are the outer edges of all of them.")
    print("\n   top  height    left   right  colour    gap above   (text height is what is inked, not the font size)")
    last = 0
    for t, b, l, r, c in bs:
        kind = "  rule" if b - t < 3 and r - l > 40 else ""
        print(f"{t:6} {b - t + 1:7} {l:7} {r + 1:7}  {hexa(c)} {t - last:9}{kind}")
        last = b + 1
    print(f"\nEmpty space under the last line: {h - last} px.")


def compare(shot, other, out=None, skip=()):
    w1, h1, a = read_png(shot)
    w2, h2, b = read_png(other)
    if w1 != w2:
        sys.exit(f"The widths differ ({w1} and {w2} px). Compare pictures of the same width.")
    flats = flat_colours(w1, a)
    for x, y, pw, ph in skip:        # paint the photo's box in the page colour in both pictures
        x, right = max(0, x), min(w1, x + pw)
        for rows in (a, b):
            for j in range(max(0, y), min(len(rows), y + ph)):
                rows[j] = rows[j][:x * 3] + bytes(next(iter(flats))) * (right - x) + rows[j][right * 3:]
    h, void, plain = max(h1, h2), [None] * w1, {}
    ink = same_ink = same = 0
    pic, cache = [], {}
    def flat(p):
        if p not in plain:
            plain[p] = any(near(p, f) for f in flats)
        return plain[p]
    def eq(p, q):
        k = (p, q)
        if k not in cache:
            cache[k] = p == q or near(p, q)
        return cache[k]
    for y in range(h):
        ra, rb = a[y] if y < h1 else None, b[y] if y < h2 else None
        line = bytearray(bytes((19, 21, 26)) * w1)
        pa = pixels(ra) if ra is not None else void
        if ra is not None and ra == rb:
            same += w1
            for x, p in enumerate(pa):
                if not flat(p):
                    ink += 1; same_ink += 1
                    line[x * 3:x * 3 + 3] = bytes((236, 235, 230))
        else:
            for x, (p, q) in enumerate(zip(pa, pixels(rb) if rb is not None else void)):
                match = p is not None and q is not None and eq(p, q)
                same += match
                if p is None or q is None:       # one picture is longer: only what is drawn there counts
                    if flat(q if p is None else p):
                        continue
                if not match or not flat(p):
                    ink += 1; same_ink += match
                    line[x * 3:x * 3 + 3] = bytes((236, 235, 230) if match else (77, 163, 255) if p is not None and not flat(p) else (255, 176, 66))
        pic.append(line)
    print(f"Ink match: {100 * same_ink / max(1, ink):.2f}%  (pixels with something drawn on them: same colour in the same spot)")
    print(f"All pixels: {100 * same / (w1 * h):.2f}%  (counts the empty background too, so it always looks high)")
    print(f"Height: the screenshot is {h1} px, the page is {h2} px ({h2 - h1:+d}).")
    if out:
        write_png(out, w1, h, pic)
        print(f"Difference picture: {out}  (white = same, blue = only in the screenshot, amber = only in your page, or a wrong background)")
    ba, bb = bands(w1, a), bands(w1, b)
    print(f"Lines of text and rules: {len(ba)} in the screenshot, {len(bb)} in the page.")
    print("\nWhere they part, from the top down. Fix the first one first: it often moves everything under it.")
    if len(ba) != len(bb):
        print("The number of lines differs, so some text wraps differently, or is missing. Trust this list only down to the first such place.")
    shown, drift = 0, 0
    for i, (p, q) in enumerate(zip(ba, bb), 1):
        move, notes = q[0] - p[0], []
        if move != drift:
            notes.append(f"starts {abs(move)} px too {'low' if move > 0 else 'high'}" if move else "is back in place")
        if q[1] - q[0] != p[1] - p[0]:
            notes.append(f"is {q[1] - q[0] + 1} px high, should be {p[1] - p[0] + 1}")
        if q[2] != p[2]:
            notes.append(f"left edge at {q[2]}, should be {p[2]}")
        if q[3] != p[3]:
            notes.append(f"right edge at {q[3] + 1}, should be {p[3] + 1}")
        if not near(q[4], p[4]):
            notes.append(f"colour {hexa(q[4])}, should be {hexa(p[4])}")
        drift = move
        if notes:
            print(f"  line {i}, at {p[0]} px: " + "; ".join(notes))
            shown += 1
            if shown == 15:
                print("  (more below; fix these and run it again)")
                break
    if not shown:
        print("  every line starts, ends and is coloured as in the screenshot")


def browsers():
    """Chrome-family programs already on this computer. Looks, never installs."""
    home, found = str(Path.home()), []
    caches = (home + "/.cache/ms-playwright", home + "/Library/Caches/ms-playwright", os.path.join(os.environ.get("LOCALAPPDATA", home), "ms-playwright"))
    for cache in caches:
        for pat in ("chromium_headless_shell-*/chrome-*/chrome-headless-shell*", "chromium-*/chrome-*/chrome", "chromium-*/chrome-*/chrome.exe",
                    "chromium-*/chrome-mac*/*.app/Contents/MacOS/*"):
            found += sorted(glob.glob(os.path.join(cache, pat)), reverse=True)
    found += [shutil.which(n) for n in ("google-chrome", "google-chrome-stable", "chrome", "chromium", "chromium-browser", "microsoft-edge", "msedge")]
    found += ["/Applications/Google Chrome.app/Contents/MacOS/Google Chrome", "/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge"]
    for root in (r"C:\Program Files", r"C:\Program Files (x86)"):
        found += [root + r"\Google\Chrome\Application\chrome.exe", root + r"\Microsoft\Edge\Application\msedge.exe"]
    return list(dict.fromkeys(b for b in found if b and os.path.isfile(b)))


def photograph(page, width, out, shot_height=0):
    """Full-page picture of PAGE at WIDTH px. A temporary copy next to the page reports its own height; it is removed after."""
    text = page.read_text(encoding="utf-8", errors="replace")
    tell = "<script>addEventListener('load',()=>setTimeout(()=>console.log('PAGE-HEIGHT:'+document.documentElement.scrollHeight+':'+document.documentElement.scrollWidth+':'+innerHeight+':'+Math.ceil(document.documentElement.getBoundingClientRect().height)),300))</script>"
    copy, frame = page.with_name(f"pixel-tmp-{os.getpid()}.html"), page.with_name(f"pixel-tmp-{os.getpid()}-frame.html")
    profile, raw, why = out.with_name(f"browser-tmp-{os.getpid()}"), out.with_name(f"raw-tmp-{os.getpid()}.png"), []
    def run(browser, height, shot):
        # Desktop Chrome will not make a window narrower than 500 px. A phone view is therefore the page in a
        # frame of the phone's width, cut out of the picture afterwards.
        target = copy
        if width < 500:
            frame.write_text(f"<!doctype html><style>*{{margin:0;padding:0}}body{{overflow:hidden}}iframe{{display:block;border:0;width:{width}px;height:{height}px}}</style><iframe src='{copy.name}'></iframe>")
            target = frame
        # Desktop Chrome also keeps 90 to 150 px of the window for itself, so ask for more height and cut it off after.
        shutil.rmtree(profile, ignore_errors=True)
        cmd = [browser, "--headless", *FLAGS, "--enable-logging=stderr", "--v=0", f"--user-data-dir={profile}", f"--window-size={max(500, width)},{height + 300}",
               "--virtual-time-budget=3000", f"--screenshot={shot}", target.resolve().as_uri()]
        try:
            r = subprocess.run(cmd, capture_output=True, text=True, errors="replace", timeout=90)
            return r.stderr + r.stdout
        except (OSError, subprocess.TimeoutExpired) as e:
            return f"FATAL {type(e).__name__}"
    try:
        copy.write_text(text + tell, encoding="utf-8")
        for browser in browsers():
            log = run(browser, 600, raw)
            m = re.search(r"PAGE-HEIGHT:(\d+):(\d+):(\d+):(\d+)", log)
            if not m:
                why.append(f"{browser}: " + next((l.strip()[-140:] for l in log.splitlines() if re.search(r"FATAL|sandbox|denied|not permitted|cannot", l, re.I)), "did not report back"))
                continue
            tall = int(m.group(1))
            if tall <= int(m.group(3)):      # a page shorter than the window reports the window's height, not its own
                tall = min(tall, max(int(m.group(4)), shot_height))
            if raw.exists():
                raw.unlink()
            run(browser, tall, raw)
            if not raw.exists():
                why.append(f"{browser}: saved no picture"); continue
            w, h, rows = read_png(raw)
            write_png(out, width, min(h, tall), [r[:width * 3] for r in rows[:tall]])
            print(f"Browser: {browser}\nYour page at {width} px wide: {out} ({tall} px tall)")
            print("Sideways scroll: " + (f"YES, the page is {m.group(2)} px wide" if int(m.group(2)) > width else "no"))
            if re.search(r"\d(vh|dvh|svh)\b", text):
                print("Note: this page has heights in vh (a share of the window). They come out too tall in this picture. Compare those parts by eye.")
            return True
    finally:
        for f in (copy, frame, raw):
            if f.exists():
                f.unlink()
        shutil.rmtree(profile, ignore_errors=True)
    print("I could not photograph the page: no browser on this computer would run here. Nothing was compared.")
    for w in why:
        print("  tried " + w)
    return False


def main(a):
    skip = []
    while "--skip" in a:
        i = a.index("--skip")
        try:
            box = tuple(int(v) for v in a[i + 1].split(","))
        except (IndexError, ValueError):
            box = ()
        if len(box) != 4:
            sys.exit("--skip needs four whole numbers: LEFT,TOP,WIDTH,HEIGHT")
        skip.append(box)
        a = a[:i] + a[i + 2:]
    if len(a) == 2 and a[0] == "measure":
        measure(a[1])
    elif len(a) == 3 and a[0] == "compare":
        compare(a[1], a[2], None, skip)
    elif len(a) == 3 and a[0] == "try":
        page, shot = Path(a[1]), Path(a[2])
        if not page.is_file():
            sys.exit(f"Cannot open {page}")
        width, shot_height = read_png(shot)[:2]
        folder = Path("pixel-check"); folder.mkdir(exist_ok=True)
        out = folder / f"page-{shot.stem}.png"
        if not photograph(page, width, out, shot_height):
            sys.exit(2)
        compare(shot, out, folder / f"difference-{shot.stem}.png", skip)
    else:
        sys.exit(__doc__)


if __name__ == "__main__":
    main(sys.argv[1:])
