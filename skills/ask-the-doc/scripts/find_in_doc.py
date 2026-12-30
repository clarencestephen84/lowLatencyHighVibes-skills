#!/usr/bin/env python3
"""Find words in a long document and say which page they are on.

usage:
  python3 find_in_doc.py FILE "phrase" ["another phrase" ...]   matches with their page and the text around them
  python3 find_in_doc.py FILE --max 20 "phrase"                  show up to 20 matches per phrase (default 6, spread over pages)
  python3 find_in_doc.py FILE --pages 12-14                      print those pages in full (also: --pages 2 5 9)
  python3 find_in_doc.py FILE --check "exact sentence"           is this wording really in the file, and on which page
  python3 find_in_doc.py FILE --check-file DRAFT.md              check every "quotation" in a draft answer the same way
  python3 find_in_doc.py FILE --info                             page count, words per page, how the text was read

FILE is a PDF or a text file (.txt, .md). Page numbers count from the first page of the
file (page 1), which may differ from the number printed on the page.
Matching ignores capitals, line breaks, hyphens and punctuation, so a phrase is found even
when the PDF splits it across lines. Standard library only. For PDFs it uses the pdftotext
program or the pypdf / pymupdf packages when they are already installed, and otherwise a
small built-in reader that copes with most text PDFs but not scans or protected files.
"""
import re, shutil, subprocess, sys, zlib


def compact(s):
    return re.sub(r"[^a-z0-9$%]", "", s.lower())


# ---------- a small PDF reader, used only when nothing better is installed ----------
TOKEN = re.compile(rb"<<|>>|\[|\]|/[^\s/<>\[\]()%]*|<[0-9A-Fa-f\s]*>|\(|[+-]?\d*\.?\d+|[^\s/<>\[\]()%]+")


def tokens(data, pos=0):
    """Yield PDF tokens. Literal strings come back as ('str', bytes), hex strings as ('hex', bytes)."""
    n = len(data)
    while pos < n:
        m = TOKEN.search(data, pos)
        if not m:
            return
        if b"%" in data[pos:m.start()]:  # a comment: skip to the end of that line
            pos = data.find(b"\n", data.find(b"%", pos)) + 1 or n
            continue
        t, pos = m.group(), m.end()
        if t == b"(":
            depth, out = 1, bytearray()
            while pos < n and depth:
                c = data[pos:pos + 1]
                if c == b"\\":
                    octal = re.match(rb"[0-7]{1,3}", data[pos + 1:pos + 4])
                    if octal:  # a character written as its number, such as \226
                        out.append(int(octal.group(), 8) & 255)
                        pos += 1 + len(octal.group())
                        continue
                    nxt = data[pos + 1:pos + 2]
                    out += {b"n": b"\n", b"r": b"\r", b"t": b"\t", b"b": b"\b", b"f": b"\f", b"\n": b"", b"\r": b""}.get(nxt, nxt)
                    pos += 2
                    continue
                depth += (c == b"(") - (c == b")")
                if depth:
                    out += c
                pos += 1
            yield ("str", bytes(out))
        elif t[:1] == b"<" and t != b"<<":
            h = re.sub(rb"\s", b"", t[1:-1])
            yield ("hex", bytes.fromhex((h + b"0" * (len(h) % 2)).decode()))
        else:
            yield t


def parse(toks):
    """Turn tokens into Python values: dict, list, ('ref', n), ('name', s), numbers, strings."""
    stack = [[]]
    for t in toks:
        if t in (b"<<", b"["):
            stack.append([t])
        elif t in (b">>", b"]") and len(stack) > 1:
            items = stack.pop()[1:]
            if t == b">>":
                items = {k[1]: v for k, v in zip(items[::2], items[1::2]) if isinstance(k, tuple) and k[0] == "name"}
            stack[-1].append(items)
        elif t == b"R" and len(stack[-1]) >= 2 and isinstance(stack[-1][-2], (int, float)):
            del stack[-1][-1]
            stack[-1][-1] = ("ref", int(stack[-1][-1]))
        elif isinstance(t, tuple):
            stack[-1].append(t[1])
        elif t[:1] == b"/":
            stack[-1].append(("name", t[1:].decode("latin-1")))
        else:
            try:
                stack[-1].append(float(t) if b"." in t else int(t))
            except ValueError:
                stack[-1].append(t.decode("latin-1"))
    return stack[0]


class BuiltinPDF:
    def __init__(self, path):
        self.data = open(path, "rb").read()
        if re.search(rb"/Encrypt\s", self.data):
            raise ValueError("the PDF is password protected or encrypted")
        self.raw = {}
        for m in re.finditer(rb"(?<!\d)(\d+)\s+\d+\s+obj\b", self.data):
            end = self.data.find(b"endobj", m.end())
            s = re.compile(rb"stream\r?\n").search(self.data, m.end(), end if end != -1 else len(self.data))
            stream = None
            if s:
                es = self.data.find(b"endstream", s.end())
                stream, head = self.data[s.end():es], self.data[m.end():s.start()]
            else:
                head = self.data[m.end():end]
            self.raw[int(m.group(1))] = (head, stream)
        self.cache = {}
        for num in list(self.raw):  # objects packed inside object streams
            d = self.obj(num)
            if isinstance(d, dict) and d.get("Type") == ("name", "ObjStm"):
                body = self.stream(num)
                first, count = int(d.get("First", 0)), int(d.get("N", 0))
                nums = [int(x) for x in body[:first].split()[:2 * count]]
                offs = nums[1::2] + [len(body) - first]
                for i, n in enumerate(nums[::2]):
                    self.raw.setdefault(n, (body[first + offs[i]:first + offs[i + 1]], None))

    def obj(self, num):
        if num not in self.cache:
            vals = parse(tokens(self.raw[num][0])) if num in self.raw else []
            self.cache[num] = vals[0] if vals else None
        return self.cache[num]

    def get(self, v):
        seen = 0
        while isinstance(v, tuple) and v[0] == "ref" and seen < 20:
            v, seen = self.obj(v[1]), seen + 1
        return v

    def stream(self, v):
        num = v[1] if isinstance(v, tuple) else v
        head, body = self.raw.get(num, (b"", None))
        if body is None:
            return b""
        if b"FlateDecode" in head:
            try:
                return zlib.decompressobj().decompress(body)
            except zlib.error:
                return b""
        return body if b"/Filter" not in head else b""

    def pages(self):
        root = next((o for n in self.raw if isinstance(o := self.obj(n), dict) and o.get("Type") == ("name", "Catalog")), None)
        out = []

        def walk(node, inherited, depth=0):
            node = self.get(node)
            if not isinstance(node, dict) or depth > 50:
                return
            res = self.get(node.get("Resources")) or inherited
            if "Kids" in node:
                for kid in self.get(node["Kids"]) or []:
                    walk(kid, res, depth + 1)
            else:
                out.append((node, res))
        if root:
            walk(root.get("Pages"), {})
        if not out:
            out = [(o, self.get(o.get("Resources")) or {}) for n in sorted(self.raw)
                   if isinstance(o := self.obj(n), dict) and o.get("Type") == ("name", "Page")]
        return out

    def font_map(self, font):
        """Return (bytes per character code, {code: text}) from the font's ToUnicode table."""
        font = self.get(font)
        if not isinstance(font, dict):
            return 1, None
        wide = font.get("Subtype") == ("name", "Type0")
        cmap = self.stream(font["ToUnicode"]) if isinstance(font.get("ToUnicode"), tuple) else b""
        if not cmap:
            return (2 if wide else 1), ({} if wide else None)
        table, u = {}, lambda b: b.decode("utf-16-be", "replace")
        for block in re.findall(rb"beginbfchar(.*?)endbfchar", cmap, re.S):
            hx = [t[1] for t in tokens(block) if isinstance(t, tuple)]
            for src, dst in zip(hx[::2], hx[1::2]):
                table[int.from_bytes(src, "big")] = u(dst)
        for block in re.findall(rb"beginbfrange(.*?)endbfrange", cmap, re.S):
            vals = parse(tokens(block))
            for lo, hi, dst in zip(vals[::3], vals[1::3], vals[2::3]):
                if not (isinstance(lo, bytes) and isinstance(hi, bytes)):
                    continue
                a, b = int.from_bytes(lo, "big"), int.from_bytes(hi, "big")
                for i, code in enumerate(range(a, min(b, a + 65535) + 1)):
                    if isinstance(dst, list):
                        if i < len(dst) and isinstance(dst[i], bytes):
                            table[code] = u(dst[i])
                    elif isinstance(dst, bytes) and dst:
                        table[code] = u(dst[:-2]) + chr(int.from_bytes(dst[-2:], "big") + i)
        return (2 if wide else 1), table

    def text_of(self, content, res, depth=0):
        fonts, xobjects = self.get(res.get("Font")) or {}, self.get(res.get("XObject")) or {}
        maps, out, args = {}, [], []
        width, table, size, scale = 1, None, 10.0, 1.0
        y = x_end = None
        broke = True
        skip_image = False

        def show(raw):
            nonlocal x_end
            if size * scale < 1:  # text under 1 point high is not meant to be read
                return
            if table is None:
                s = raw.decode("cp1252", "replace")
            else:
                s = "".join(table.get(int.from_bytes(raw[i:i + width], "big"), raw[i:i + 1].decode("cp1252", "replace") if width == 1 else "")
                            for i in range(0, len(raw), width))
            out.append(s)
            if x_end is not None:
                x_end += len(s) * 0.5 * size * scale

        def move(new_x, new_y):
            nonlocal y, x_end, broke
            if y is None or broke or abs(new_y - y) > 0.3 * size * scale:
                out.append("\n")
            elif x_end is not None and new_x - x_end > 0.15 * size * scale and out and not out[-1].endswith((" ", "\n")):
                out.append(" ")
            y, x_end, broke = new_y, new_x, False

        line_x = line_y = 0.0
        for t in tokens(content):
            if skip_image:
                skip_image = t != b"EI"
                continue
            if isinstance(t, tuple) or t in (b"[", b"]", b"<<", b">>") or t[:1] == b"/" or re.fullmatch(rb"[+-]?\d*\.?\d+", t):
                args.append(t)
                continue
            vals = parse(args)
            nums = [v for v in vals if isinstance(v, (int, float))]
            if t == b"Tf" and len(vals) >= 2 and isinstance(vals[0], tuple):
                name, size = vals[0][1], abs(float(nums[-1])) if nums else size
                if name not in maps:
                    maps[name] = self.font_map(fonts.get(name)) if isinstance(fonts, dict) else (1, None)
                width, table = maps[name]
            elif t == b"Tm" and len(nums) >= 6:
                scale = abs(nums[3]) or abs(nums[1]) or 1.0
                line_x, line_y = nums[4], nums[5]
                move(line_x, line_y)
            elif t in (b"Td", b"TD") and len(nums) >= 2:
                line_x, line_y = line_x + nums[0] * scale, line_y + nums[1] * scale
                move(line_x, line_y)
            elif t in (b"T*", b"'", b'"'):
                out.append("\n")
                x_end = None
            elif t == b"BT":
                scale, line_x, line_y = 1.0, 0.0, 0.0
            elif t in (b"cm", b"Q"):
                broke = True
            elif t == b"BI":
                skip_image = True
            elif t == b"Do" and vals and isinstance(vals[0], tuple) and depth < 4:
                form = self.get(xobjects.get(vals[0][1])) if isinstance(xobjects, dict) else None
                if isinstance(form, dict) and form.get("Subtype") == ("name", "Form"):
                    ref = xobjects[vals[0][1]]
                    out.append("\n" + self.text_of(self.stream(ref), self.get(form.get("Resources")) or res, depth + 1) + "\n")
                broke = True
            if t in (b"Tj", b"'", b'"') and vals and isinstance(vals[-1], bytes):
                show(vals[-1])
            elif t == b"TJ" and vals and isinstance(vals[-1], list):
                for part in vals[-1]:
                    if isinstance(part, bytes):
                        show(part)
                    elif isinstance(part, (int, float)) and part < -200 and out and not out[-1].endswith((" ", "\n")):
                        out.append(" ")
            args = []
        return re.sub(r"\n\s*\n+", "\n", "".join(out))

    def page_texts(self):
        texts = []
        for page, res in self.pages():
            c = self.get(page.get("Contents"))
            refs = page.get("Contents") if isinstance(page.get("Contents"), tuple) and not isinstance(c, list) else c
            refs = refs if isinstance(refs, list) else [refs]
            content = b"\n".join(self.stream(r) for r in refs if isinstance(r, tuple))
            texts.append(self.text_of(content, res if isinstance(res, dict) else {}).strip())
        return texts


# ---------- getting the text, whatever the file is ----------
def read_pages(path):
    """Return (list of page texts, how they were read). Raises ValueError with a plain message."""
    try:
        head = open(path, "rb").read(5)
    except OSError as e:
        raise FileNotFoundError(f"cannot open {path}: {e.strerror}")
    if head != b"%PDF-":
        text = open(path, encoding="utf-8", errors="replace").read()
        if "\f" in text:
            return [p for p in text.split("\f")], "text file, pages split at form feeds"
        return [text], "text file with no page breaks (everything counts as page 1)"
    if shutil.which("pdftotext"):
        r = subprocess.run(["pdftotext", path, "-"], capture_output=True, text=True)
        if r.returncode == 0 and r.stdout.strip():
            pages = r.stdout.split("\f")
            return (pages[:-1] if not pages[-1].strip() else pages), "pdftotext"
    try:
        import pypdf
        return [p.extract_text() or "" for p in pypdf.PdfReader(path).pages], "pypdf"
    except Exception:
        pass
    try:
        import fitz
        return [p.get_text() for p in fitz.open(path)], "pymupdf"
    except Exception:
        pass
    try:
        pages = BuiltinPDF(path).page_texts()
    except ValueError as e:
        raise ValueError(f"cannot read this PDF: {e}")
    except Exception as e:
        raise ValueError(f"the built-in reader could not read this PDF ({type(e).__name__})")
    words = sum(len(p.split()) for p in pages)
    if not pages or words < 20 * len(pages):
        raise ValueError(f"only {words} words came out of {len(pages)} pages, so this is probably a scan or a protected file")
    return pages, "built-in reader (basic: check anything important against the page itself)"


def show_match(page_no, text, start, end, pad=160):
    a, b = max(0, start - pad), min(len(text), end + pad)
    snippet = re.sub(r"\s+", " ", text[a:start] + ">>>" + text[start:end] + "<<<" + text[end:b]).strip()
    print(f"  page {page_no}: {'...' if a else ''}{snippet}{'...' if b < len(text) else ''}")


def page_list(numbers):
    numbers = sorted(set(numbers))
    return ("page " if len(numbers) == 1 else "pages ") + ", ".join(map(str, numbers))


def quotations(line):
    """Passages of 5 words or more inside quotation marks on one line."""
    found = [a or b for a, b in re.findall(r"“([^”]+)”|\"([^\"]+)\"", line)]
    return [q.strip() for q in found if len(q.split()) >= 5]


def check_quote(pages, quote):
    """Pages that hold the quotation word for word. A quotation with ... in it has each piece checked."""
    pieces = [x for x in re.split(r"\s*(?:\.\.\.|…)\s*", quote) if len(x.split()) >= 3] or [quote]
    sets = [{h[0] for h in search(pages, piece)} for piece in pieces]
    return sorted(set.intersection(*sets)) if all(sets) else []


def check_file(pages, draft_path):
    try:
        lines = open(draft_path, encoding="utf-8", errors="replace").read().splitlines()
    except OSError as e:
        print(f"Sorry: cannot open {draft_path}: {e.strerror}. Save your draft answer to a file first.")
        return 1
    total = bad = 0
    for line in lines:
        said = {int(n) for grp in re.findall(r"\bp(?:p|g|age|ages)?\.?\s*((?:\d+[\s,–\-and&]*)+)", line, re.I) for n in re.findall(r"\d+", grp)}
        for quote in quotations(re.sub(r"[*`]", "", line)):
            total += 1
            where = check_quote(pages, quote)
            if not where:
                bad += 1
                print(f"  NOT FOUND word for word: {quote[:100]}")
            elif said and not said & set(where):
                bad += 1
                print(f"  WRONG PAGE: found on {page_list(where)}, but the line says {page_list(said)}: {quote[:80]}")
            else:
                print(f"  ok, {page_list(where)}: {quote[:100]}")
    if not total:
        print("  No quotations of 5 words or more found in the draft. Each answer needs the document's exact words in quotation marks.")
        return 3
    print(f"{total} quotation(s) checked, {bad} problem(s)." + (" Copy the exact words from the document, or remove the quotation marks, and check again." if bad else " All are in the document on the page given."))
    return 3 if bad else 0


def search(pages, phrase):
    """Find phrase on each page, ignoring case, spacing, hyphens and punctuation."""
    need = compact(phrase)
    hits = []
    if not need:
        return hits
    for no, text in enumerate(pages, 1):
        keep = [i for i, ch in enumerate(text) if compact(ch)]  # positions of the characters that count
        squashed = "".join(compact(text[i]) for i in keep)
        at = squashed.find(need)
        while at != -1:
            hits.append((no, text, keep[at], keep[at + len(need) - 1] + 1))
            at = squashed.find(need, at + len(need))
    return hits


def main(argv):
    if len(argv) < 3 or argv[1] in ("-h", "--help"):
        print(__doc__.strip())
        return 2
    path, rest = argv[1], argv[2:]
    try:
        pages, how = read_pages(path)
    except FileNotFoundError as e:
        print(f"Sorry: {e}. Check the file name and the folder, then run this again.")
        return 1
    except ValueError as e:
        print(f"Sorry: {e}.\nWhat to do: ask for a text copy of the document (in most PDF viewers: File > Save as text, "
              f"or select all, copy and paste into a .txt file), then run this again on that file.")
        return 1
    print(f"[{path}: {len(pages)} page(s), read with {how}]")
    if rest[0] == "--info":
        for no, text in enumerate(pages, 1):
            first = next((ln.strip() for ln in text.splitlines() if len(ln.strip()) > 3), "")
            print(f"  page {no}: {len(text.split())} words   {first[:60]}")
    elif rest[0] == "--pages" and len(rest) > 1:
        wanted = []
        for part in re.split(r"[\s,]+", " ".join(rest[1:]).strip()):  # "12", "12-14", "2 3 5" and "2,3,5-7" all work
            m = re.fullmatch(r"(\d+)(?:-(\d+))?", part)
            if not m:
                print(f'Cannot read "{part}" as a page. Give pages like --pages 12, --pages 12-14 or --pages 2 3 5.')
                return 2
            wanted += range(int(m.group(1)), int(m.group(2) or m.group(1)) + 1)
        for no in wanted:
            print(f"\n===== page {no} =====\n{pages[no - 1]}" if 1 <= no <= len(pages) else f"\n(no page {no}: the file has {len(pages)})")
    elif rest[0] == "--check-file" and len(rest) > 1:
        return check_file(pages, rest[1])
    elif rest[0] == "--check" and len(rest) > 1:
        ok = True
        for quote in rest[1:]:
            where = check_quote(pages, quote)
            ok = ok and bool(where)
            print(f"  {'FOUND on ' + page_list(where) if where else 'NOT FOUND word for word'}: {quote[:100]}")
        return 0 if ok else 3
    else:
        most = 6
        if "--max" in rest:  # --max N may come before or after the phrases
            at = rest.index("--max")
            if at + 1 < len(rest) and rest[at + 1].isdigit():
                most, rest = int(rest[at + 1]), rest[:at] + rest[at + 2:]
            else:
                rest = rest[:at] + rest[at + 1:]
        if not rest:
            print("Give at least one phrase to search for.")
            return 2
        found = [(phrase, search(pages, phrase)) for phrase in rest]
        if len(found) > 1:  # the map first, so it is seen even if the rest is long
            for phrase, hits in found:
                print(f'  "{phrase}": {len(hits)} match(es)' + (f", {page_list(h[0] for h in hits)}" if hits else ""))
            print()
        for phrase, hits in found:
            if not hits:
                print(f'"{phrase}": 0 matches. Not in this document in these words. Try a shorter phrase or another word '
                      f"for the same thing before you say it is not there.")
                continue
            print(f'"{phrase}": {len(hits)} match(es), {page_list(h[0] for h in hits)}')
            rank, seen = [], {}
            for h in hits:  # the first match on each page comes before second matches, so every page gets a look
                seen[h[0]] = seen.get(h[0], 0) + 1
                rank.append((seen[h[0]], h[0], h[2], h))
            shown = sorted(sorted(rank)[:most], key=lambda r: (r[1], r[2]))
            for r in shown:
                show_match(*r[3])
            if len(hits) > most:
                print(f"  ... {len(hits) - most} more not shown. Use a longer phrase, --max {len(hits)}, or read a page with --pages N.")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
