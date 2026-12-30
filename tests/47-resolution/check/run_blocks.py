#!/usr/bin/env python3
# Added for the public repo: this script opens the runs' full logs, which are not in this repo.
import pathlib as _pl, sys as _sy
if __name__ == "__main__" and not any(_pl.Path(__file__).resolve().parents[1].rglob("transcript*.jsonl")):
    print("This script needs the runs' full logs, which are not in this repo. NOT-IN-THIS-FOLDER.md says why. Nothing was changed.")
    _sy.exit(0)
"""Run a printed block exactly as printed, with no skill, in the same clean set-up as the scored runs.
  python3 tests/47-resolution/check/run_blocks.py AI block [block ...] [--tag b]
Saves the prompt, the answer, the log, the files made and meta.json in blocks/<block>/<ai><tag>/."""
import datetime, json, shutil, sys
from pathlib import Path
H = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(H.parents[1] / "tools")); sys.dont_write_bytecode = True
import runtest as R
args = sys.argv[1:]; tag = ""; skill = "--skill" in args; args = [a for a in args if a != "--skill"]
if "--tag" in args: i = args.index("--tag"); tag = "-" + args[i + 1]; del args[i:i + 2]
ai, blocks = args[0], args[1:]
for b in blocks:
    src, out = H / "blocks" / b, H / "blocks" / b / (ai + tag)
    if out.exists(): print("skip", out.name, b); continue
    clean = R.CLEAN / f"47block-{b}-{ai}{tag}"; shutil.rmtree(clean, ignore_errors=True); work = clean / "work"; work.mkdir(parents=True)
    for f in src.glob("week.txt"): shutil.copy(f, work)
    if skill:
        dest = work / (".claude/skills" if args[0] == "claude" else ".agents/skills") / "resolution"
        shutil.copytree(R.PACK / "resolution", dest, ignore=shutil.ignore_patterns("__pycache__"))
    prompt = (src / "block.txt").read_text().strip(); start = datetime.datetime.now().astimezone().isoformat(timespec="seconds")
    svc = None
    if ai == "claude": r = R.run_claude(prompt, work, 1500); acc = R.claude_account()
    else:
        m, e = R.codex_defaults(clean); svc = R.SERVICE_EFFORT; r = R.run_chatgpt(prompt, work, 1500, m, e); acc = R.chatgpt_account()
    out.mkdir(); shutil.move(str(work), str(out / "work"))
    (out / "answer.md").write_text(r["answer"]); (out / "transcript.jsonl").write_text(r["out"]); (out / "prompt.txt").write_text(prompt)
    low = r["answer"][:300].lower(); lim = (r["code"] != 0 or len(r["answer"]) < 300) and ("usage limit" in low or ("hit your" in low and "limit" in low))   # a full answer may quote "usage limit hit" from the log (it did, 22 Dec)
    (out / "meta.json").write_text(json.dumps({"ai": ai, "block": b, "model": r["model"], "plan": acc["plan"], "effort_service_set": svc, "tool_version": r["version"], "started": start,
        "seconds": round(r["secs"], 1), "exit": r["code"], "usage": r["usage"], "limit_hit": lim, "skill": "resolution" if skill else None,
        "claude_skills_seen": r.get("skills_seen"), "personal_skills_seen": r.get("personal_skills_seen")}, indent=2))
    shutil.rmtree(clean, ignore_errors=True); print(b, ai + tag, r["code"], round(r["secs"]), "s", len(r["answer"]), "chars", "LIMIT" if lim else "", flush=True)
    if lim: sys.exit("usage limit: stopped")
