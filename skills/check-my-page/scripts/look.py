#!/usr/bin/env python3
"""Open a web page in a headless browser and report what a person would see.

Usage: python3 look.py PAGE.html [--do STEPS.js | --js "CODE"] [--out DIR]

Takes a phone-width (375 px) and a desktop-width (1280 px) screenshot, lists console
errors and files that failed to load, and counts sideways scrolling, tiny text, small
tap targets and unlabelled inputs. Prints a short plain-text report.

--do / --js  JavaScript to run in the page before the screenshot, to try the main
             action. Three helpers are available inside it:
               type("css selector", "text")   fill a field and fire input/change
               click("css selector" or "Button text")
               await sleep(300)
             Example: --js "type('#amount','250'); click('Calculate')"
--out        where the screenshots go (default: ./look-shots)

Uses Playwright for Python if it is importable, otherwise a Chrome, Chromium or Edge
program found on this computer. Installs nothing and makes no network calls of its
own. Every run starts with a clean, throwaway browser profile, so anything the page
remembers (localStorage, cookies) is empty at the start and your own browser data is
never touched. If no browser can be used it says why and exits with code 2.
Python standard library only."""
import argparse, base64, glob, json, os, re, shutil, subprocess, sys
from pathlib import Path

VIEWS = [("phone", 375, 812), ("desktop", 1280, 800)]
# Flags that stop headless Chromium from hanging on machines with no usable GPU.
FLAGS = ["--disable-gpu", "--disable-software-rasterizer", "--disable-gpu-compositing",
         "--enable-unsafe-swiftshader", "--hide-scrollbars", "--no-first-run"]

PRELUDE = r"""
(() => { if (window.__look) return;
  const L = window.__look = {errors: [], failed: []};
  const say = a => Array.from(a).map(x => { try { return typeof x === 'string' ? x : (x && x.stack) || JSON.stringify(x); } catch (e) { return String(x); } }).join(' ');
  const oe = console.error; console.error = function () { L.errors.push('console.error: ' + say(arguments)); return oe.apply(console, arguments); };
  window.addEventListener('error', e => {
    if (e.target && e.target !== window && (e.target.src || e.target.href)) L.failed.push(e.target.src || e.target.href);
    else L.errors.push('error: ' + e.message + (e.lineno ? ' (line ' + e.lineno + ')' : ''));
  }, true);
  window.addEventListener('unhandledrejection', e => L.errors.push('unhandled promise: ' + ((e.reason && e.reason.message) || e.reason)));
})();
"""

HELPERS = r"""
const sleep = ms => new Promise(r => setTimeout(r, ms));
const type = (sel, text) => { const el = document.querySelector(sel); if (!el) throw new Error('type: nothing matches ' + sel);
  const d = Object.getOwnPropertyDescriptor(Object.getPrototypeOf(el), 'value'); d && d.set ? d.set.call(el, text) : (el.value = text);
  el.dispatchEvent(new Event('input', {bubbles: true})); el.dispatchEvent(new Event('change', {bubbles: true})); };
const click = what => { let el = null; try { el = document.querySelector(what); } catch (e) {}
  if (!el) el = Array.from(document.querySelectorAll('button, [role=button], input[type=submit], input[type=button], a, summary'))
    .find(b => ((b.innerText || b.value || '').trim().toLowerCase().includes(String(what).toLowerCase())));
  if (!el) throw new Error('click: nothing matches ' + what); el.click(); };
"""

PROBE = r"""
(() => { const L = window.__look || {errors: [], failed: []};
  const vis = el => { const r = el.getBoundingClientRect(), s = getComputedStyle(el); return r.width > 0 && r.height > 0 && s.visibility !== 'hidden' && s.display !== 'none'; };
  const name = el => (el.tagName.toLowerCase() + (el.id ? '#' + el.id : '') + ' "' + ((el.innerText || el.value || el.placeholder || el.getAttribute('aria-label') || '').trim().slice(0, 30)) + '"');
  const small = [], seen = new Set();
  const w = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
  for (let n = w.nextNode(); n; n = w.nextNode()) { const p = n.parentElement;
    if (!n.nodeValue.trim() || !p || seen.has(p) || ['SCRIPT', 'STYLE', 'NOSCRIPT', 'OPTION'].includes(p.tagName) || !vis(p)) continue;
    seen.add(p); const px = parseFloat(getComputedStyle(p).fontSize); if (px < 12) small.push(px + 'px "' + n.nodeValue.trim().slice(0, 30) + '"'); }
  const targets = [], unlabelled = [], holds = []; let nTargets = 0, nFields = 0;
  document.querySelectorAll('button, a[href], input:not([type=hidden]), select, textarea, [role=button], summary').forEach(el => {
    if (!vis(el)) return; nTargets++;
    let box = el; if (['checkbox', 'radio'].includes(el.type) && el.closest('label')) box = el.closest('label');
    const h = Math.round(box.getBoundingClientRect().height); if (h < 40) targets.push(h + 'px ' + name(el)); });
  document.querySelectorAll('input:not([type=hidden]):not([type=submit]):not([type=button]), select, textarea').forEach(el => {
    if (!vis(el)) return; nFields++;
    const ok = (el.labels && el.labels.length) || (el.getAttribute('aria-label') || '').trim() || el.getAttribute('aria-labelledby');
    if (!ok) unlabelled.push(name(el));
    const lab = ((el.labels && el.labels[0] && el.labels[0].innerText) || el.getAttribute('aria-label') || el.id || el.placeholder || el.tagName).trim().slice(0, 30);
    holds.push(lab + ' = "' + (['checkbox', 'radio'].includes(el.type) ? el.checked : String(el.value).slice(0, 40)) + '"'); });
  const text = document.body.innerText || '';
  const ext = Array.from(document.querySelectorAll('script[src], link[href], img[src], iframe[src]')).map(e => e.src || e.href).filter(u => /^https?:/.test(u));
  return {width: window.innerWidth, pageWidth: document.documentElement.scrollWidth, pageHeight: document.documentElement.scrollHeight, small, targets, nTargets, unlabelled, nFields,
    bad: (text.match(/\b(NaN|undefined|Infinity|null)\b|\[object Object\]/g) || []), errors: L.errors, failed: L.failed, external: ext, holds: holds.slice(0, 20), text: text.slice(0, 2500)};
})()
"""


def find_browsers():
    """Chrome-family programs on this computer, best guess first. Looks, never installs."""
    found = [os.environ[v] for v in ("LOOK_BROWSER", "CHROME_BIN") if os.environ.get(v)]
    for n in ("chromium", "chromium-browser", "google-chrome", "google-chrome-stable", "chrome", "microsoft-edge", "msedge", "brave-browser"):
        found.append(shutil.which(n))
    home = str(Path.home())
    spots = ["/Applications/Google Chrome.app/Contents/MacOS/Google Chrome", "/Applications/Chromium.app/Contents/MacOS/Chromium",
             "/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge",
             r"C:\Program Files\Google\Chrome\Application\chrome.exe", r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
             r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe", r"C:\Program Files\Microsoft\Edge\Application\msedge.exe"]
    for cache in (home + "/.cache/ms-playwright", home + "/Library/Caches/ms-playwright", os.path.join(os.environ.get("LOCALAPPDATA", home), "ms-playwright")):
        for pat in ("chromium-*/chrome-*/chrome", "chromium-*/chrome-*/chrome.exe", "chromium-*/chrome-mac*/Chromium.app/Contents/MacOS/Chromium",
                    "chromium_headless_shell-*/chrome-*/chrome-headless-shell", "chromium_headless_shell-*/chrome-*/chrome-headless-shell.exe"):
            spots += sorted(glob.glob(os.path.join(cache, pat)), reverse=True)
    return list(dict.fromkeys(b for b in found + spots if b and os.path.exists(b)))


def steps_wrapper(steps):
    return "(async () => {" + HELPERS + "\ntry {\n" + steps + "\n} catch (e) { (window.__look = window.__look || {errors: [], failed: []}).errors.push('your steps failed: ' + e.message); }\nawait sleep(400); })()"


def with_playwright(page_path, steps, out):
    from playwright.sync_api import sync_playwright
    results = {}
    with sync_playwright() as pw:
        browser = pw.chromium.launch(args=FLAGS)
        for label, w, h in VIEWS:
            page = browser.new_page(viewport={"width": w, "height": h})  # a new page here is a clean profile: nothing saved carries over
            extra = {"errors": [], "failed": []}
            page.on("pageerror", lambda e, x=extra: x["errors"].append(f"error: {e}"))
            page.on("requestfailed", lambda r, x=extra: x["failed"].append(r.url))
            page.add_init_script(PRELUDE)
            page.goto(page_path.as_uri(), wait_until="load", timeout=30000)
            page.wait_for_timeout(300)
            if steps:
                page.evaluate(steps_wrapper(steps))
            r = page.evaluate(PROBE)
            r["errors"] += [e for e in extra["errors"] if not any(e[7:] in have for have in r["errors"])]
            r["failed"] = list(dict.fromkeys(r["failed"] + extra["failed"]))
            shot = out / f"{label}.png"
            page.screenshot(path=str(shot), full_page=True, timeout=30000)
            r["shot"] = str(shot)
            results[label] = r
            page.close()
        browser.close()
    return results


def with_binary(binary, page_path, steps, out):
    """No Playwright: make a temporary copy of the page with the probe added, and let the
    browser's own --headless --screenshot mode do the rest. The copy is deleted after."""
    html = page_path.read_text(encoding="utf-8", errors="replace")
    tail = ("<script>window.addEventListener('load', async () => { await " + (steps_wrapper(steps) if steps else "null")
            + "; const r = " + PROBE + "; console.log('LOOKPY:' + btoa(unescape(encodeURIComponent(JSON.stringify(r))))); });</script>")
    head = "<script>" + PRELUDE + "</script>"
    m = re.search(r"<head[^>]*>", html, re.I)
    html = (html[:m.end()] + head + html[m.end():]) if m else head + html
    m = re.search(r"</body\s*>", html, re.I)
    html = (html[:m.start()] + tail + html[m.start():]) if m else html + tail
    tmp = page_path.with_name(f"look-tmp-{os.getpid()}.html")
    frame = page_path.with_name(f"look-tmp-{os.getpid()}-frame.html")
    profile = out / f"browser-tmp-{os.getpid()}"  # a throwaway profile, so the user's own browser data is never touched
    results = {}

    def one(label, w, h, shot):
        # Desktop Chrome will not make a window narrower than 500 px, so the phone view is
        # the page inside a 375 px frame: the page then lays itself out as on a phone.
        target = tmp
        if w < 500:
            frame.write_text(f"<!doctype html><style>html,body{{margin:0;overflow:hidden;background:#555}}iframe{{display:block;border:0;background:#fff;"
                             f"width:{w}px;height:{h}px}}</style><iframe src='{tmp.name}'></iframe>", encoding="utf-8")
            target = frame
        if shot.exists():
            shot.unlink()
        shutil.rmtree(profile, ignore_errors=True)  # every launch starts clean: nothing the page saved last time carries over
        cmd = [binary, "--headless", *FLAGS, "--enable-logging=stderr", "--v=0", f"--user-data-dir={profile}", f"--window-size={max(w, 500)},{h}",
               f"--screenshot={shot}", "--virtual-time-budget=4000", target.as_uri()]
        try:
            p = subprocess.run(cmd, capture_output=True, text=True, errors="replace", timeout=90)
        except subprocess.TimeoutExpired:
            return {"problem": "the browser did not finish within 90 seconds"}
        log = p.stderr + p.stdout
        m = re.search(r"LOOKPY:([A-Za-z0-9+/=]+)", log)
        if not m:
            why = [l.strip()[-110:] for l in log.splitlines() if re.search(r"FATAL|sandbox|cannot|denied|not permitted", l, re.I)][:2]
            if "/snap/" in binary and not re.search(r"cannot run snap|cannot track", log):
                why = ["a snap-packaged browser cannot open files in /tmp or in hidden folders"]
            return {"problem": "the browser did not start or did not report back" + (": " + " | ".join(why) if why else "")}
        r = json.loads(base64.b64decode(m.group(1)).decode("utf-8"))
        r["shot"] = str(shot) if shot.exists() else None
        r["framed"] = w < 500
        return r

    try:
        tmp.write_text(html, encoding="utf-8")
        for label, w, h in VIEWS:
            shot = out / f"{label}.png"
            r = one(label, w, h, shot)
            if "problem" in r and not results:  # the first view failed: this browser cannot run here, stop
                return {label: r}
            if "problem" not in r and r.get("pageHeight", 0) > h:  # page is longer than one screen: retake it full length
                again = one(label, w, min(r["pageHeight"], 6000), shot)
                if "problem" in again:
                    r["shot"] = None
            results[label] = r
    finally:
        for f in (tmp, frame):
            if f.exists():
                f.unlink()
        shutil.rmtree(profile, ignore_errors=True)
    return results


def report(results, how, page_path, steps):
    print(f"look.py report for {page_path.name}")
    print(f"Browser used: {how}")
    print("Steps run in the page: " + ("yes" if steps else "none (page as it first loads)"))
    worst = 0
    for label, w, h in VIEWS:
        r = results.get(label, {"problem": "not run"})
        print(f"\n== {label}, {w} px wide ==")
        if "problem" in r:
            print(f"  COULD NOT LOOK: {r['problem']}")
            worst = max(worst, 2)
            continue
        many = lambda items: "" if not items else ": " + "; ".join(items[:6]) + (f"; and {len(items) - 6} more" if len(items) > 6 else "")
        print("  screenshot: " + (f"{r['shot']}  <- open it and look" if r.get("shot") else
              "NOT SAVED (a snap-packaged browser cannot write to /tmp or hidden folders; pass --out a normal folder)"))
        if r.get("framed"):
            print(f"  note: the page is the {w} px strip on the left of the picture; the grey band is outside the phone")
        if r["width"] != w:
            print(f"  note: the browser made the window {r['width']} px wide, not {w}")
        over = r["pageWidth"] > r["width"]
        print(f"  sideways scrolling: {'YES, page is ' + str(r['pageWidth']) + ' px wide' if over else 'no'}")
        print(f"  text under 12 px: {len(r['small'])}{many(r['small'])}")
        if label == "phone":
            print(f"  tap targets under 40 px tall: {len(r['targets'])} of {r['nTargets']}{many(r['targets'])}")
        print(f"  inputs without a label: {len(r['unlabelled'])} of {r['nFields']}{many(r['unlabelled'])}")
        print(f"  errors: {len(r['errors'])}{many(r['errors'])}")
        print(f"  files that failed to load: {len(r['failed'])}{many(r['failed'])}")
        print("  needs the internet: " + ("yes" + many(sorted(set(r["external"]))) if r["external"] else "no"))
        print("  NaN / undefined / Infinity on screen: " + (", ".join(sorted(set(r["bad"]))) if r["bad"] else "none"))
        if over or r["small"] or r["errors"] or r["failed"] or r["bad"] or r["unlabelled"] or (label == "phone" and r["targets"]) or not r.get("shot"):
            worst = max(worst, 1)
        if label == "phone":
            print("  boxes hold: " + ("; ".join(r["holds"]) or "(no input boxes)"))
            print("  text on screen" + (" after your steps" if steps else "") + ":")
            for line in [l.strip() for l in r["text"].splitlines() if l.strip()][:40]:
                print("    | " + line[:110])
    print("\nNot checked by this script: whether the numbers are right, whether the layout looks good, and anything")
    print("your steps did not do. Open both screenshots. Check the sums yourself.")
    return worst


def main():
    ap = argparse.ArgumentParser(usage="python3 look.py PAGE.html [--do STEPS.js | --js \"CODE\"] [--out DIR]")
    ap.add_argument("page")
    ap.add_argument("--do", dest="steps_file")
    ap.add_argument("--js")
    ap.add_argument("--out", default="look-shots")
    if len(sys.argv) == 1:
        print(__doc__)
        return 2
    a = ap.parse_args()
    page_path = Path(a.page).resolve()
    if not page_path.is_file():
        print(f"Cannot find {a.page}. Give the path to an .html file.")
        return 2
    steps = a.js
    if a.steps_file:
        if not Path(a.steps_file).is_file():
            print(f"Cannot find the steps file {a.steps_file}.")
            return 2
        steps = Path(a.steps_file).read_text(encoding="utf-8")
    out = Path(a.out).resolve()
    out.mkdir(parents=True, exist_ok=True)
    for label, _, _ in VIEWS:  # clear this script's own old pictures, so a failed run cannot leave stale ones behind
        if (out / f"{label}.png").exists():
            (out / f"{label}.png").unlink()
    results, how, tried = None, None, []
    try:
        import playwright.sync_api  # noqa: F401
        try:
            results, how = with_playwright(page_path, steps, out), "Playwright for Python"
        except Exception as e:
            tried.append(f"Playwright for Python is installed but did not run: {str(e).splitlines()[0][:150]}")
    except ImportError:
        tried.append("Playwright for Python: not installed")
    if results is None:
        browsers = find_browsers()
        if not browsers:
            tried.append("Chrome, Chromium or Edge: not found on PATH or in the usual places")
        for binary in browsers:
            got = with_binary(binary, page_path, steps, out)
            if all("problem" in r for r in got.values()):
                tried.append(f"{binary}: " + next(iter(got.values()))["problem"])
                continue
            results, how = got, f"{binary} --headless --screenshot"
            break
    if results is None:
        print("NO BROWSER COULD BE USED HERE. Nothing was opened, so nothing was looked at.")
        for t in tried:
            print("  " + t)
        if len(tried) > 1 and "not found" not in tried[-1]:
            print("A browser that is installed but will not start usually means this session runs in a locked-down sandbox.")
        print("Do not install anything or switch off protections without asking the user.")
        print("Next best: run the page's own calculation code outside the browser (for example with node) for the")
        print("same cases, read the layout rules by hand, and say in your answer that the page was not opened.")
        return 2
    for t in tried:
        print("note: " + t)
    return report(results, how, page_path, steps)


if __name__ == "__main__":
    sys.exit(main())
