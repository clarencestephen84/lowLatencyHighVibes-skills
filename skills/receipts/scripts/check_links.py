#!/usr/bin/env python3
"""Check your receipts: does each link open, and is the text you quoted really on the page?

Usage:  python3 check_links.py receipts.json
        python3 check_links.py receipts.txt

receipts.json is a list, one entry per claim:
  [{"claim": "what the figure is", "url": "https://...", "figure": "$1,234", "quote": "exact words from the page"}]
"figure" and "quote" are both optional, but give at least one. Write them the way the page writes them.

receipts.txt has one receipt per line:   URL | text that should be on the page

For each receipt it prints one of:
  confirmed         the page opened and the text is on it
  not found         the page opened but the text is not on it (it shows where the figure does appear, if anywhere)
  blocked           the site refuses scripts; open the link in a browser and compare by eye
  PDF not readable  the PDF opened but this script could not read its text; compare by eye
  dead              the link does not work
  no network        this computer cannot reach the internet from a script

Python standard library only. It opens only the http/https links you list, one request each,
with a pause between requests, and it sends nothing about you.
"""
import gzip, html, ipaddress, json, re, socket, sys, time, unicodedata, urllib.error, urllib.request, zlib
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urlparse

HEADERS = {
    # What an ordinary browser sends when a person opens a page. Nothing personal.
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36",
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "Accept-Language": "en-US,en;q=0.9",
    "Accept-Encoding": "gzip",
    "Upgrade-Insecure-Requests": "1",
    "Sec-Fetch-Dest": "document",
    "Sec-Fetch-Mode": "navigate",
    "Sec-Fetch-Site": "none",
}
TIMEOUT = 20          # seconds per page
PAUSE = 1.5           # seconds between two requests to the same site
MAX_BYTES = 4_000_000
MAX_RECEIPTS = 40
BLOCK_STATUS = {401, 403, 406, 429, 503}
BLOCK_MARKS = ["access denied", "attention required", "just a moment", "are you a robot", "captcha",
               "request blocked", "pardon our interruption", "enable javascript and cookies"]


class _Text(HTMLParser):
    def __init__(self):
        super().__init__()
        self.out, self.skip, self.sup = [], 0, False

    def handle_starttag(self, tag, attrs):
        if tag in ("script", "style", "noscript", "svg", "template"):
            self.skip += 1
        self.sup = tag == "sup"
        if tag in ("p", "br", "div", "li", "tr", "td", "th", "h1", "h2", "h3", "h4", "h5", "title", "section"):
            self.out.append("\n")

    def handle_endtag(self, tag):
        if tag in ("script", "style", "noscript", "svg", "template") and self.skip:
            self.skip -= 1

    def handle_data(self, data):
        if not self.skip:
            if self.sup and data[:1].isdigit() and self.out and self.out[-1][-1:].isdigit():
                self.out.append(" ")      # a footnote mark: $25,500 with a small 1 is not $25,5001
            self.sup = False
            self.out.append(data)


def html_to_text(raw):
    p = _Text()
    try:
        p.feed(raw)
    except Exception:
        return re.sub(r"<[^>]+>", " ", raw)
    return html.unescape("".join(p.out))


def pdf_to_text(data):
    """A rough reader for simple PDFs: unpacks the page streams and joins the text strings.
    Many PDFs store text in ways this cannot read, so a miss in a PDF is never proof."""
    streams = []
    for m in re.finditer(rb"stream\r?\n(.*?)endstream", data, re.S):
        body = m.group(1)
        try:
            body = zlib.decompress(body)
        except Exception:
            pass
        streams.append(body)
    cmap = {}  # glyph code -> character, merged from every font's ToUnicode table
    for body in streams:
        if b"beginbfchar" not in body and b"beginbfrange" not in body:
            continue
        uni = lambda h: bytes.fromhex(h.decode()).decode("utf-16-be", "replace")
        for block in re.findall(rb"beginbfchar(.*?)endbfchar", body, re.S):
            for src, dst in re.findall(rb"<([0-9A-Fa-f]+)>\s*<([0-9A-Fa-f]+)>", block):
                cmap.setdefault(int(src, 16), uni(dst))
        for block in re.findall(rb"beginbfrange(.*?)endbfrange", body, re.S):
            for lo, hi, dst in re.findall(rb"<([0-9A-Fa-f]+)>\s*<([0-9A-Fa-f]+)>\s*(\[[^\]]*\]|<[0-9A-Fa-f]+>)", block):
                lo, hi = int(lo, 16), int(hi, 16)
                if dst.startswith(b"["):
                    for i, h in enumerate(re.findall(rb"<([0-9A-Fa-f]+)>", dst)):
                        cmap.setdefault(lo + i, uni(h))
                elif hi - lo < 5000:
                    base = int(dst[1:-1], 16)
                    for i in range(hi - lo + 1):
                        cmap.setdefault(lo + i, chr(base + i))
    out = []
    for body in streams:
        if b"Tj" not in body and b"TJ" not in body:
            continue
        i, n = 0, len(body)
        while i < n:  # one pass: pick up (text) and <hex> strings in the order they are drawn
            c = body[i:i + 1]
            if c == b"(":
                depth, j, buf = 1, i + 1, bytearray()
                while j < n and depth:
                    ch = body[j:j + 1]
                    if ch == b"\\":
                        buf += body[j + 1:j + 2]
                        j += 2
                        continue
                    depth += ch == b"("
                    depth -= ch == b")"
                    if depth:
                        buf += ch
                    j += 1
                out.append(buf.decode("latin-1", "replace"))
                i = j
            elif c == b"<" and body[i + 1:i + 2] != b"<":
                j = body.find(b">", i)
                h = re.sub(rb"[^0-9A-Fa-f]", b"", body[i + 1:j if j > 0 else n])
                out.append("".join(cmap.get(int(h[k:k + 4], 16), "") for k in range(0, len(h) - 3, 4)))
                i = (j if j > 0 else n) + 1
            elif c == b"<":
                i += 2
            else:
                i += 1
    return re.sub(r"\s+", " ", "".join(out)).strip()


def norm(text):
    """Make two pieces of text comparable: plain quotes and dashes, single spaces, lower case."""
    t = unicodedata.normalize("NFKC", str(text))
    for a, b in (("\u2018", "'"), ("\u2019", "'"), ("\u201c", '"'), ("\u201d", '"'), ("\u2013", "-"), ("\u2014", "-"),
                 ("\u2212", "-"), ("\u00ae", ""), ("\u2122", ""), ("\u00a0", " ")):
        t = t.replace(a, b)
    return re.sub(r"\s+", " ", t).strip().lower()


def online():
    """True if this computer can look up a well-known name. Tells a dead address apart from no internet."""
    if online.known is None:
        try:
            socket.getaddrinfo("example.com", 443)
            online.known = True
        except OSError:
            online.known = False
    return online.known


online.known = None


def private_address(url):
    """True for an address on this computer or on a private network (localhost, 192.168.x.x, a router,
    an office intranet). A source is a public page. This script never opens anything else."""
    host = urlparse(url).hostname or ""
    try:
        found_ips = {info[4][0].split("%")[0] for info in socket.getaddrinfo(host, None)}
    except (OSError, UnicodeError):
        return False  # the name does not resolve: fetch() reports that as a dead link
    for ip in found_ips:
        a = ipaddress.ip_address(ip)
        if a.is_private or a.is_loopback or a.is_link_local or a.is_reserved or a.is_multicast or a.is_unspecified:
            return True
    return False


class PublicOnly(urllib.request.HTTPRedirectHandler):
    """A public page must not be able to send this script on to a private address."""
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        if private_address(newurl):
            raise urllib.error.URLError("redirects to a private or local address, not followed")
        return super().redirect_request(req, fp, code, msg, headers, newurl)


OPENER = urllib.request.build_opener(PublicOnly)


def fetch(url):
    """Returns (state, detail, page_text). state: opened, blocked, pdf, dead, no network."""
    if not re.match(r"https?://", url, re.I):
        return "dead", "not an http or https link", ""
    if private_address(url):
        return "dead", "a private or local address, not opened", ""
    try:
        with OPENER.open(urllib.request.Request(url, headers=HEADERS), timeout=TIMEOUT) as r:
            data = r.read(MAX_BYTES)
            if r.headers.get("Content-Encoding") == "gzip":
                try:
                    data = gzip.decompress(data)
                except Exception:
                    data = zlib.decompressobj(31).decompress(data)
            status, kind = r.status, (r.headers.get("Content-Type") or "")
    except urllib.error.HTTPError as e:
        if e.code in BLOCK_STATUS:
            return "blocked", f"HTTP {e.code}", ""
        return "dead", f"HTTP {e.code}", ""
    except (urllib.error.URLError, socket.timeout, TimeoutError, ConnectionError, OSError) as e:
        reason = str(getattr(e, "reason", e))
        if re.search(r"name resolution|name or service|nodename|unreachable|not permitted|no route", reason, re.I):
            if online():
                return "dead", "no such site", ""
            return "no network", reason[:100], ""
        return "dead", "timed out" if "timed out" in reason else reason[:100], ""
    if data[:5] == b"%PDF-" or "pdf" in kind:
        text = pdf_to_text(data)
        return ("opened" if len(text) > 200 else "pdf"), f"HTTP {status}, PDF", text
    m = re.search(rb"charset=[\"']?([\w-]+)", data[:3000])
    try:
        raw = data.decode(m.group(1).decode("ascii") if m else "utf-8", "replace")
    except LookupError:
        raw = data.decode("utf-8", "replace")
    text = html_to_text(raw)
    if len(text.strip()) < 1500 and any(k in text[:600].lower() for k in BLOCK_MARKS):
        return "blocked", f"HTTP {status}, robot check page", ""
    return "opened", f"HTTP {status}", text


def spot(piece, page, pos=0):
    """Where the text starts and ends on the page, or None. Numbers must be whole: 3.6% is not found in 13.6%,
    and 25 is not found in 25,500 or 25.5. A full stop or comma that only ends the sentence is fine."""
    before = r"(?<![\d.,])" if piece[:1].isdigit() else r"(?<!\d)" if re.match(r"[.,]\d", piece) else ""
    after = r"(?!\d|[.,]\d)" if piece[-1:].isdigit() else ""
    m = re.compile(before + re.escape(piece) + after).search(page, pos)
    return m.span() if m else None


def found(needle, page):
    """True if the text is on the page. A quote with ... in it is checked piece by piece, in order."""
    pieces = [norm(p).strip(' "\'') for p in re.split(r"\.\.\.|\u2026", needle)]
    pos = 0
    for piece in [p for p in pieces if p]:
        at = spot(piece, page, pos)
        if not at:
            return False
        pos = at[1]
    return True


def where(figure, page, width=90):
    """Up to two places where the figure does appear, to help fix a quote."""
    f, out, start = norm(figure), [], 0
    while f and len(out) < 2:
        at = spot(f, page, start)
        if not at:
            break
        out.append("..." + page[max(0, at[0] - width):at[1] + width] + "...")
        start = at[1]
    return out


def load(path):
    text = Path(path).read_text(encoding="utf-8", errors="replace")
    if text.lstrip().startswith(("[", "{")):
        data = json.loads(text)
        if isinstance(data, dict):
            data = data.get("receipts") or data.get("claims") or [data]
        return [{"claim": str(d.get("claim") or d.get("label") or ""), "url": str(d.get("url") or d.get("link") or "").strip(),
                 "figure": str(d.get("figure") or "").strip(), "quote": str(d.get("quote") or d.get("text") or "").strip()}
                for d in data if isinstance(d, dict)]
    out = []
    for line in text.splitlines():
        if "|" in line and not line.lstrip().startswith("#"):
            url, _, rest = line.partition("|")
            out.append({"claim": "", "url": url.strip(), "figure": "", "quote": rest.strip()})
    return out


def main():
    if len(sys.argv) != 2 or sys.argv[1] in ("-h", "--help"):
        print(__doc__.strip())
        return 0 if len(sys.argv) == 2 else 2
    path = Path(sys.argv[1])
    if not path.is_file():
        print(f"No file called {path}. Write your receipts to a file first, then run:  python3 check_links.py receipts.json")
        return 2
    try:
        receipts = load(path)
    except (json.JSONDecodeError, AttributeError) as e:
        print(f"Could not read {path} as a list of receipts: {e}\nSee the format with:  python3 check_links.py --help")
        return 2
    if not receipts:
        print(f"{path} holds no receipts. Each one needs a url and a figure or quote.")
        return 2
    if len(receipts) > MAX_RECEIPTS:
        print(f"{len(receipts)} receipts given; checking the first {MAX_RECEIPTS} only.")
        receipts = receipts[:MAX_RECEIPTS]
    pages, last_hit, tally = {}, {}, {}
    print(f"Checking {len(receipts)} receipts, {time.strftime('%Y-%m-%d %H:%M %Z')}\n")
    for i, r in enumerate(receipts, 1):
        url = r["url"]
        print(f"{i}. {r['claim'] or '(no claim text)'}\n   link:    {url or '(none)'}")
        if not url:
            verdict = "dead"
            print("   result:  dead (no link given)")
        elif not (r["figure"] or r["quote"]):
            verdict = "not found"
            print("   result:  not found (nothing to look for: give a figure or a quote)")
        else:
            if url not in pages:
                host = urlparse(url).netloc
                wait = PAUSE - (time.time() - last_hit.get(host, 0))
                if wait > 0:
                    time.sleep(wait)
                state, detail, text = fetch(url)
                last_hit[host] = time.time()
                pages[url] = (state, detail, norm(text))
            state, detail, page = pages[url]
            print(f"   page:    {state} ({detail})")
            if state == "opened":
                ok_fig = found(r["figure"], page) if r["figure"] else None
                ok_quote = found(r["quote"], page) if r["quote"] else None
                if r["figure"]:
                    print(f"   figure:  {'on the page' if ok_fig else 'NOT on the page'}   {r['figure']}")
                if r["quote"]:
                    print(f"   quote:   {'on the page' if ok_quote else 'NOT on the page'}   \"{r['quote'][:110]}\"")
                verdict = "confirmed" if ok_fig is not False and ok_quote is not False else "not found"
                if verdict == "not found":
                    hints = where(r["figure"], page) if r["figure"] else []
                    for h in hints:
                        print(f"   the figure does appear here: {h}")
                    if "PDF" in detail:
                        verdict = "PDF not readable"
                        print("   result:  PDF not readable (this script reads PDFs only roughly: open it and compare by eye)")
                    else:
                        print("   result:  not found (fix the quote or the link, or mark the claim 'could not confirm')")
                else:
                    print("   result:  confirmed")
            elif state == "blocked":
                verdict = "blocked"
                print("   result:  blocked (the site refuses scripts: open the link in a browser and compare by eye)")
            elif state == "pdf":
                verdict = "PDF not readable"
                print("   result:  PDF not readable (open it and compare by eye)")
            elif state == "no network":
                verdict = "no network"
                print("   result:  no network (this script cannot reach the internet here: check each link another way)")
            else:
                verdict = "dead"
                print("   result:  dead (find a working link)")
        tally[verdict] = tally.get(verdict, 0) + 1
        print()
    order = ["confirmed", "not found", "blocked", "PDF not readable", "dead", "no network"]
    print("Summary: " + ", ".join(f"{tally[k]} {k}" for k in order if k in tally) + f" (of {len(receipts)})")
    if tally.get("confirmed", 0) < len(receipts):
        print("Only 'confirmed' receipts may be marked confirmed on the page. Say plainly which ones were not.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
