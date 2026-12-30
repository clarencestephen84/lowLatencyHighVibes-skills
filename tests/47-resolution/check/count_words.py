#!/usr/bin/env python3
"""Counts the words of each answer to a message that sets a limit, the way the post counts them: every run of characters between spaces is a word.
Run it from any folder: python3 count_words.py"""
import re
from pathlib import Path
for block in sorted((Path(__file__).resolve().parent.parent / "blocks").glob("*/block.txt")):
    limit = re.search(r"In (\d+) words at most", block.read_text())
    if limit:
        for ai in ("claude", "chatgpt"):
            n = len((block.parent / ai / "answer.md").read_text().split())
            print(f"{block.parent.name:8} {ai:8} {n} words against {limit[1]}" + (": over" if n > int(limit[1]) else ""))
