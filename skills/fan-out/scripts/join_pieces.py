#!/usr/bin/env python3
"""Check the helpers' pieces, then join them into one table.

Usage:  python3 join_pieces.py job.json pieces

job.json   {"items": ["Item A", ...], "questions": ["First question", ...]}
pieces     a folder of .json files, each a list of
           {"item": "Item A", "question": 1, "answer": "...", "quote": "...", "link": "https://...", "note": ""}

Prints what needs a second look, then writes joined.csv and joined.md in the current folder.
Python standard library only. It opens no web pages: it checks that the pieces fit together, not that they are true.
"""
import csv, json, re, sys
from collections import Counter, defaultdict
from pathlib import Path
from urllib.parse import urlparse

FIGURE = re.compile(r"\d[\d,]*(?:\.\d+)?")


def site(url):
    """'help.example.com' and 'www.example.com' both count as example.com; 'shop.example.co.uk' as example.co.uk."""
    parts = (urlparse(url).hostname or "").split(".")
    return ".".join(parts[-3:] if len(parts) > 2 and parts[-2] in ("co", "com", "org", "gov", "ac", "net", "edu") else parts[-2:])


def figures(text):
    """Each figure once: "$35" and "$35.00" are the same price."""
    return {re.sub(r"\.0+$", "", f.replace(",", "").rstrip(".")) for f in FIGURE.findall(str(text))}


def load(folder):
    rows, trouble = [], []
    for f in sorted(folder.glob("*.json")):
        try:
            data = json.loads(f.read_text(encoding="utf-8"))
            if not isinstance(data, list):
                raise ValueError("not a list")
        except ValueError as e:
            trouble.append(f"{f.name}: cannot be read ({e})")
            continue
        rows += [dict(r, _file=f.name) for r in data if isinstance(r, dict)]
    return rows, trouble


def main():
    if len(sys.argv) != 3 or sys.argv[1] in ("-h", "--help"):
        print(__doc__.strip())
        return 0 if len(sys.argv) == 2 else 2
    job_file, folder = Path(sys.argv[1]), Path(sys.argv[2])
    if not job_file.is_file() or not folder.is_dir():
        print(f"Need a job file and a folder of pieces. Missing: {job_file if not job_file.is_file() else folder}")
        return 2
    try:
        job = json.loads(job_file.read_text(encoding="utf-8"))
        items, questions = [str(i) for i in job["items"]], [str(q) for q in job["questions"]]
    except (ValueError, KeyError, TypeError) as e:
        print(f"{job_file} is not a job file: {e}. See the format with --help.")
        return 2
    rows, look = load(folder)
    names = {i.strip().lower(): i for i in items}
    cells = defaultdict(list)
    for r in rows:
        item, q = names.get(str(r.get("item", "")).strip().lower()), str(r.get("question", "")).strip()
        if not item or not q.isdigit() or not 1 <= int(q) <= len(questions):
            look.append(f"{r['_file']}: item {r.get('item')!r}, question {q!r} is not in the job")
            continue
        cells[(item, int(q))].append(r)
    not_found, table = 0, {}
    for item in items:
        got = [cells[(item, q)][0] for q in range(1, len(questions) + 1) if cells[(item, q)]]
        usual = Counter(site(str(r.get("link", ""))) for r in got if r.get("link")).most_common(1)
        for q in range(1, len(questions) + 1):
            found, where = cells[(item, q)], f"{item}, question {q}"
            if not found:
                look.append(f"{where}: no answer")
                table[(item, q)] = {"answer": "", "link": "", "quote": "", "note": ""}
                continue
            r = table[(item, q)] = {k: str(found[0].get(k) or "").strip() for k in ("answer", "link", "quote", "note")}
            if len({str(x.get("answer", "")).strip().lower() for x in found}) > 1:
                look.append(f"{where}: two helpers disagree: " + " / ".join(str(x.get("answer")) for x in found))
            if r["answer"].lower().startswith("not found"):
                not_found += 1
                continue
            if not r["answer"]:
                look.append(f"{where}: blank answer")
            if not re.match(r"https?://\S+$", r["link"]):
                look.append(f"{where}: no link")
            elif usual and site(r["link"]) != usual[0][0]:
                look.append(f"{where}: link is on {site(r['link'])}, the others are on {usual[0][0]}")
            if not r["quote"]:
                look.append(f"{where}: no quote")
            elif figures(r["answer"]) - {"0"} and not figures(r["answer"]) & figures(r["quote"]):
                look.append(f"{where}: no figure of the answer is in its quote: {r['answer'][:60]!r}")
    with open("joined.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["item", "question", "answer", "link", "quote", "note"])
        for (item, q), r in table.items():
            w.writerow([item, q, r["answer"], r["link"], r["quote"], r["note"]])
    safe = lambda s: s.replace("|", "\\|").replace("\n", " ")
    lines = ["| | " + " | ".join(safe(q) for q in questions) + " |", "|---" * (len(questions) + 1) + "|"]
    for item in items:
        row = [table[(item, q)] for q in range(1, len(questions) + 1)]
        lines.append(f"| {safe(item)} | " + " | ".join(f"[{safe(r['answer'])}]({r['link']})" if r["link"] else safe(r["answer"]) for r in row) + " |")
    notes = [f"- {item}: {r['note']}" for (item, _), r in table.items() if r["note"]]
    Path("joined.md").write_text("\n".join(lines + ([""] + notes if notes else [])) + "\n", encoding="utf-8")
    total = len(items) * len(questions)
    for l in look:
        print("LOOK AGAIN  " + l)
    filled = sum(1 for r in table.values() if r["answer"]) - not_found
    print(f"Summary: {filled} of {total} cells answered, {not_found} not found, {len(look)} to look at again. Wrote joined.csv and joined.md")
    return 0


if __name__ == "__main__":
    sys.exit(main())
