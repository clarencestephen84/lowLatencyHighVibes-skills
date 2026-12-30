#!/usr/bin/env python3
"""The same 11 tracker checks in WebKit, the engine behind Safari, at phone size. It is NOT an iPhone: it does not test the Mail or Files preview, or iOS storage rules.
  WEBKIT_EXE=/path/to/pw_run.sh python3 check/webkit_check.py      (leave WEBKIT_EXE out if playwright's own WebKit runs)   writes check/webkit.json"""
import json, os, sys
from pathlib import Path
H = Path(__file__).resolve().parent; I = H.parent; sys.path.insert(0, str(H)); sys.dont_write_bytecode = True
import drivers, score
from score_blocks_adapters import KitClaude, KitGPT
drivers.LAUNCH = lambda p: p.webkit.launch(**({"executable_path": os.environ["WEBKIT_EXE"]} if os.environ.get("WEBKIT_EXE") else {}))
JOBS = {"round 1, Claude": (I / "runs/claude-plain", drivers.ADAPT["claude-plain"]), "round 1, ChatGPT": (I / "runs/chatgpt-plain", drivers.ADAPT["chatgpt-plain"]), "skill (made by Claude)": (I / "runs/claude-skill", drivers.ADAPT["claude-skill"]), "skill (made by ChatGPT)": (I / "runs/chatgpt-skill", drivers.ADAPT["chatgpt-skill"]), "kit block, Claude": (I / "blocks/kit/claude", KitClaude()), "kit block, ChatGPT": (I / "blocks/kit/chatgpt", KitGPT())}
out = {}
for name, (run, a) in JOBS.items():
    t, n = drivers.tracker(name, run / "work/tracker.html", score.DAYS, a); out[name] = {"score": f"{sum(t.values())} of {len(t)}", "failed": {k: str(n[k])[:300] for k, v in t.items() if not v}}; print(name, out[name], flush=True)
(H / "webkit.json").write_text(json.dumps(out, indent=1))
