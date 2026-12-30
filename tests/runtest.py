#!/usr/bin/env python3
"""Run one issue's task on Claude and on ChatGPT, the same way every time.

  tests/runtest.py tests/01-numbers                # both AIs, both rounds
  tests/runtest.py tests/01-numbers --ai chatgpt   # one AI
  tests/runtest.py tests/01-numbers --round skill  # one round
  tests/runtest.py tests/01-numbers --force        # run again, replacing old runs

An issue folder holds:
  task/prompt.txt     the exact prompt, same for both AIs
  task/files/         files handed to the AI (copied into an empty work folder)
  task/config.json    {"skill": "name-in-skills-pack", "timeout": 900}
                      optional, for bigger tasks:
                      "images": ["shot.png"]          files in task/files/ that are pictures the AI must look at
                                                      (attached for Codex; Claude Code opens them from the folder)
                      "claude_extra_tools": ["Agent"] extra Claude Code tools to allow (Agent = helper agents)
  task/followup.txt   optional: a second message, sent in the same chat after the
                      first answer (for tests where the AI asks questions first)

Rounds:
  plain   the prompt alone, no skill (user settings, memory and six Codex features are switched off; see CODEX_OFF)
  skill   the same prompt with today's skill installed and called by name

Each run lands in runs/<ai>-<round>/ :
  work/             what the AI left behind (its files)
  answer.md         its final message
  transcript.jsonl  every step it took
  meta.json         model, plan, version, date, seconds, the exact prompt sent

Both tools run signed in with a subscription. No API key is used.
Out of the box means: no personal instructions file, no plugins, no memory,
no hooks. Only the tool's own built-in skills, plus today's skill in round 2.
"""
import argparse, base64, datetime, json, os, re, shutil, subprocess, sys, time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PACK = ROOT / "skills"
CLAUDE_SETTINGS = json.dumps({
    "disableAllHooks": True, "enabledPlugins": {}, "autoMemoryEnabled": False,
    "claudeMdExcludes": ["**/CLAUDE.md", "**/CLAUDE.local.md", "**/.claude/rules/**"],
})
CLAUDE_TOOLS = ["Bash", "Read", "Write", "Edit", "Glob", "Grep", "WebSearch", "WebFetch", "Skill"]


KEEP_ENV = {"HOME", "PATH", "USER", "LOGNAME", "SHELL", "LANG", "LANGUAGE", "TERM", "TZ", "TMPDIR",
            "WSL_DISTRO_NAME", "WSL_INTEROP", "WSLENV", "NODE_EXTRA_CA_CERTS", "SSL_CERT_FILE", "SSL_CERT_DIR"}


REAL_HOME = Path.home()
RUN_HOME = REAL_HOME / ".ai-test-run-home"
# What an AI's tools need from the tester's home, and nothing else: the two sign-ins, caches, user-installed programs.
RUN_HOME_LINKS = [".claude", ".claude.json", ".codex", ".cache", ".local", ".npm", ".npmrc"]   # .npmrc: one line, npm's folder for global packages; no token in it (checked December 22, 2026)


def run_home():
    """Test commands get a stand-in home and a cleaned environment. The stand-in home holds only links to
    the sign-ins and caches. It does not stop a command from opening a file by its full path."""
    RUN_HOME.mkdir(exist_ok=True)
    for name in RUN_HOME_LINKS:
        link, target = RUN_HOME / name, REAL_HOME / name
        if target.exists() and not link.exists() and not link.is_symlink():
            link.symlink_to(target)
    return RUN_HOME


def clean_env():
    """The environment the AIs run in: the basics only.
    The tester's shell may hold API keys and tokens. An AI that reads web pages must never see them,
    and an API key in the environment could move a run off the subscription sign-in onto paid API billing."""
    env = {k: v for k, v in os.environ.items() if k in KEEP_ENV or k.startswith(("LC_", "XDG_"))}
    env["HOME"] = str(run_home())
    return env


def limit_in_log(out):
    """True when the tool's own log holds a usage-limit error. Codex can stop on its limit with an empty
    answer, and then the notice is only in an error or turn.failed event (seen December 22, 2026, 16:45 ET)."""
    for line in (out or "").splitlines():
        if "limit" not in line.lower():
            continue
        try:
            ev = json.loads(line)
        except Exception:
            continue
        if ev.get("type") not in ("error", "turn.failed") and not ev.get("is_error"):
            continue
        err = ev.get("error")
        msg = " ".join(str(x) for x in (ev.get("message"), err.get("message") if isinstance(err, dict) else err, ev.get("result")) if x).lower()
        msg = msg.replace("\u2019", "'")
        if "usage limit" in msg or ("hit your" in msg and "limit" in msg) or "rate limit" in msg:
            return True
    return False


# Claude Code's own skills, as every clean start listed them on December 22, 2026 (Claude Code's version is in each meta.json).
BUILTIN_SKILLS = {"batch", "claude-api", "claude-approvals", "code-review", "dataviz", "debug", "deep-research",
                  "design-sync", "doctor", "eval-builder", "fewer-permission-prompts", "loop", "plugin-authoring", "run",
                  "run-skill-generator", "schedule", "simplify", "update-config", "verify", "workflow-authoring"}


def sh(cmd, **kw):
    kw.setdefault("env", clean_env())
    return subprocess.run(cmd, capture_output=True, text=True, **kw)


def fingerprint(issue):
    """SHA-256 of the task files and the answer key as they are when a run starts.
    Saved in meta.json, so anyone can see whether the key changed after the AIs answered."""
    import hashlib
    out = {}
    for name, paths in (("task", sorted((issue / "task").rglob("*"))),
                        ("answer_key", sorted((issue / "check").glob("answer_key*")))):
        h = hashlib.sha256()
        for f in paths:
            if f.is_file():
                h.update(str(f.relative_to(issue)).encode()); h.update(f.read_bytes())
        out[name] = h.hexdigest()
    return out


def claude_account():
    out = sh(["claude", "auth", "status"]).stdout
    try:
        d = json.loads(out)
        return {"plan": d.get("planTier") or d.get("subscriptionType"), "signin": d.get("authMethod")}
    except Exception:
        return {"plan": "unknown", "signin": "unknown"}


def chatgpt_account():
    try:
        d = json.load(open(Path.home() / ".codex" / "auth.json"))
        tok = d["tokens"]["id_token"].split(".")[1]
        tok += "=" * (-len(tok) % 4)
        claims = json.loads(base64.urlsafe_b64decode(tok)).get("https://api.openai.com/auth", {})
        return {"plan": claims.get("chatgpt_plan_type", "unknown"), "signin": d.get("auth_mode", "chatgpt")}
    except Exception:
        return {"plan": "unknown", "signin": "unknown"}


# The clean folders are outside the tester's home folder on purpose. Claude Code loads skills from every folder above
# the one it works in, so a run below the home folder would also see the tester's own skills.
CLEAN = Path("/var/tmp/ai-test-runs")

FORCED_EFFORT = None   # set by --effort; None means Codex's own default on this plan

CODEX_OFF = [x for f in ("apps", "plugins", "remote_plugin", "browser_use", "browser_use_external", "computer_use")
             for x in ("--disable", f)]


SERVICE_EFFORT = None   # set by codex_defaults(): what the service chose when we set no effort


def codex_session_effort(since):
    """The effort the service set in the newest Codex session saved after `since` (epoch seconds), or None.
    Codex's banner prints "none" when no effort is SET; the service then sends a configuration_update
    with the effort it will use. That value was "low" or "medium" on December 22, 2026, depending on the hour and plan."""
    newest, found = 0, None
    for f in (Path.home() / ".codex" / "sessions").rglob("*.jsonl"):
        try:
            if f.stat().st_mtime < since or f.stat().st_mtime < newest:
                continue
            for line in f.read_text(errors="replace").splitlines():
                if '"configuration_update"' not in line:
                    continue
                eff = (json.loads(line).get("payload", {}).get("reasoning") or {}).get("effort")
                if eff:
                    newest, found = f.stat().st_mtime, eff
        except (OSError, ValueError):
            continue
    return found


def codex_defaults(workdir):
    """Ask Codex what model and effort it uses by default on this plan.
    Returns (model, banner effort) and sets SERVICE_EFFORT to the effort the service set. The probe is a saved session on purpose:
    only a saved session records the effort the service chose. The scored runs stay ephemeral."""
    t0 = time.time() - 2
    r = sh(["codex", "exec", "--skip-git-repo-check", "--ignore-user-config", *CODEX_OFF,
            "--ignore-rules", "--sandbox", "read-only", "Reply OK"],
           cwd=workdir, stdin=subprocess.DEVNULL, timeout=180)
    text = r.stdout + r.stderr
    model = re.search(r"^model: (.+)$", text, re.M)
    effort = re.search(r"^reasoning effort: (.+)$", text, re.M)
    global SERVICE_EFFORT
    SERVICE_EFFORT = codex_session_effort(t0) or "not recorded"
    # two values, as before, so every block runner that unpacks (model, effort) keeps working;
    # the effort the service set is in runtest.SERVICE_EFFORT
    return (model.group(1).strip() if model else "unknown",
            effort.group(1).strip() if effort else "unknown")


def prepare(issue, ai, rnd, skill, force, tag=""):
    run = issue / "runs" / f"{ai}-{rnd}{tag}"
    if run.exists():
        if not force:
            print(f"  skip {run.name}: already there (use --force to run again)")
            return None, None
        shutil.rmtree(run)
    # The AIs run in a clean folder OUTSIDE this project, then the folder is moved into runs/.
    # Reason: Claude Code loads skills from every parent folder's .claude/skills, so a run started
    # under this project would also see the project's own skills and not be out of the box.
    clean = CLEAN / f"{issue.name}-{ai}-{rnd}{tag}"
    if clean.exists():
        shutil.rmtree(clean)
    run.mkdir(parents=True)
    work = clean / "work"
    work.mkdir(parents=True)
    files = issue / "task" / "files"
    if files.exists():
        shutil.copytree(files, work, dirs_exist_ok=True)
    if rnd == "skill":
        src = PACK / skill
        if not (src / "SKILL.md").exists():
            sys.exit(f"skill not found: {src}")
        dest = work / (".claude/skills" if ai == "claude" else ".agents/skills") / skill
        shutil.copytree(src, dest)
    return run, work


def run_claude(prompt, work, timeout, resume=None, extra_tools=()):
    cmd = ["claude", "-p", prompt, "--setting-sources", "project", "--settings", CLAUDE_SETTINGS,
           "--strict-mcp-config", "--output-format", "stream-json", "--verbose",
           "--permission-mode", "acceptEdits", "--allowedTools", *CLAUDE_TOOLS, *extra_tools]
    if resume:
        cmd += ["--resume", resume]
    t = time.time()
    try:
        r = sh(cmd, cwd=work, stdin=subprocess.DEVNULL, timeout=timeout)
        code, out = r.returncode, r.stdout
    except subprocess.TimeoutExpired as e:
        code, out = "timeout", (e.stdout or b"").decode() if isinstance(e.stdout, bytes) else (e.stdout or "")
    secs = time.time() - t
    answer, model, usage, turns, chat, skills_seen = "", "unknown", {}, None, None, None
    for line in out.splitlines():
        try:
            ev = json.loads(line)
        except Exception:
            continue
        if ev.get("type") == "system" and ev.get("subtype") == "init":
            model = ev.get("model", model)
            if skills_seen is None:
                skills_seen = ev.get("skills") or []
        if ev.get("type") == "result":
            chat = ev.get("session_id")
            answer = ev.get("result") or ""
            usage = {k: ev.get("usage", {}).get(k) for k in ("input_tokens", "output_tokens", "cache_read_input_tokens")}
            turns = ev.get("num_turns")
    ver = sh(["claude", "--version"]).stdout.strip()
    # A clean start means Claude saw only its built-in skills and the one skill under test. Anything that is also a
    # folder in the tester's own ~/.claude/skills and was not put in the work folder for this run came from the tester.
    given = {p.name for p in (Path(work) / ".claude" / "skills").glob("*")} if (Path(work) / ".claude" / "skills").exists() else set()
    personal = sorted(s for s in (skills_seen or []) if s not in given and (REAL_HOME / ".claude" / "skills" / s).exists())
    # Second net (outside review, round 5): a skill from a project folder or a plugin is not in ~/.claude/skills, so the
    # line above would miss it (that is how a skill of this project got into eight early runs). Anything that is not one of Claude
    # Code's own skills and was not handed to this run is unexpected. If Claude Code adds a built-in skill, this prints
    # once for it: check the name, then add it to BUILTIN_SKILLS.
    unexpected = sorted(s for s in (skills_seen or []) if s not in given and s not in BUILTIN_SKILLS)
    if personal:
        print(f"    !! NOT A CLEAN START: Claude could see {len(personal)} of the tester's own skills ({', '.join(personal[:5])}...). Do not publish this run as clean.")
    elif unexpected:
        print(f"    !! NOT A CLEAN START: Claude could see {len(unexpected)} skill(s) that are neither built in nor under test ({', '.join(unexpected[:5])}). Do not publish this run as clean.")
    return dict(code=code, out=out, secs=secs, answer=answer, model=model, effort="default",
                usage=usage, turns=turns, version=ver, surface="Claude Code (terminal)", chat=chat,
                skills_seen=skills_seen, personal_skills_seen=personal, unexpected_skills_seen=unexpected)


def run_chatgpt(prompt, work, timeout, model, effort, resume=None, keep=False, images=()):
    last = work.parent / "answer.md"
    # CODEX_OFF: a signed-in ChatGPT account brings its connectors (mail, calendar, finances...) into Codex.
    # A test must never be able to touch the tester's real accounts, so they are switched off for every run.
    common = ["--skip-git-repo-check", "--ignore-user-config", "--ignore-rules", *CODEX_OFF,
              "-c", 'approval_policy="never"', "-c", 'sandbox_mode="workspace-write"',
              # Codex's sandbox gives its commands no internet unless told to. Claude Code's commands have it.
              # Switched on from 2026-12-22 so both sides can install a tool or open a link. Earlier runs had it off.
              "-c", "sandbox_workspace_write.network_access=true", "--json", "-o", str(last)]
    if FORCED_EFFORT:
        # a matched run: ChatGPT with thinking switched on, set by --effort
        common += ["-c", f'model_reasoning_effort="{FORCED_EFFORT}"']
        effort = FORCED_EFFORT
    if resume:
        cmd = ["codex", "exec", "resume", *common, resume, prompt]
    else:
        # pictures are attached to the first message; "--" keeps the prompt from being read as another file
        cmd = ["codex", "exec", *common] + ([] if keep else ["--ephemeral"]) + [x for i in images for x in ("-i", str(work / i))] + ["--", prompt]
    t = time.time()
    try:
        r = sh(cmd, cwd=work, stdin=subprocess.DEVNULL, timeout=timeout)
        code, out = r.returncode, r.stdout
    except subprocess.TimeoutExpired as e:
        code, out = "timeout", (e.stdout or b"").decode() if isinstance(e.stdout, bytes) else (e.stdout or "")
    secs = time.time() - t
    usage, turns, chat = {}, 0, resume
    for line in out.splitlines():
        try:
            ev = json.loads(line)
        except Exception:
            continue
        if ev.get("type") == "thread.started":
            chat = ev.get("thread_id") or chat
        if ev.get("type") == "turn.completed":
            usage = ev.get("usage", {})
        if ev.get("type") == "item.completed" and ev.get("item", {}).get("type") != "agent_message":
            turns += 1
    answer = last.read_text() if last.exists() else ""
    ver = sh(["codex", "--version"]).stdout.strip()
    return dict(code=code, out=out, secs=secs, answer=answer, model=model, effort=effort,
                usage=usage, turns=turns, version=ver, surface="Codex (OpenAI's terminal agent)", chat=chat)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("issue")
    ap.add_argument("--ai", choices=["claude", "chatgpt", "both"], default="both")
    ap.add_argument("--round", choices=["plain", "skill", "both"], default="both")
    ap.add_argument("--force", action="store_true")
    ap.add_argument("--effort", default=None, help="ChatGPT only: reasoning effort for a matched run (low, medium, high). Default: Codex's own default.")
    ap.add_argument("--tag", default="", help="added to the run folder name, e.g. --tag think gives chatgpt-plain-think")
    a = ap.parse_args()
    global FORCED_EFFORT
    FORCED_EFFORT = a.effort
    tag = f"-{a.tag}" if a.tag else ""
    if a.effort and a.ai != "chatgpt":
        sys.exit("--effort sets ChatGPT's thinking only. Add --ai chatgpt (and a --round), or it would also start Claude runs under the same tag.")

    issue = Path(a.issue).resolve()
    prompt = (issue / "task" / "prompt.txt").read_text().strip()
    # A task folder that holds a STOP note is not the task (issue 11's data file is too big to keep there). Refuse.
    for f in sorted((issue / "task" / "files").glob("*")) if (issue / "task" / "files").exists() else []:
        if f.is_file() and f.suffix.lower() in (".md", ".txt") and f.read_text(errors="replace").lstrip("# \n").upper().startswith("STOP"):
            sys.exit(f"Nothing was run. {f} is a STOP note: this task's files are not all here. Read it, put the files back, then run again.")
    cfg = json.loads((issue / "task" / "config.json").read_text())
    skill, timeout = cfg.get("skill"), int(cfg.get("timeout", 900))
    images, extra_tools = list(cfg.get("images", [])), list(cfg.get("claude_extra_tools", []))
    fu = issue / "task" / "followup.txt"
    followup = fu.read_text().strip() if fu.exists() else None
    ais = ["claude", "chatgpt"] if a.ai == "both" else [a.ai]
    rounds = ["plain", "skill"] if a.round == "both" else [a.round]
    # A re-run must run the same task. If the task files or the answer key differ from what the saved runs
    # started with, say so before anything runs (found December 22, 2026: one issue's data file had been taken out).
    now_prints = fingerprint(issue)
    for old in sorted(issue.glob("runs/*/meta.json")):
        try:
            was = json.loads(old.read_text()).get("fingerprint_at_start") or {}
        except Exception:
            continue
        changed = [k for k in ("task", "answer_key") if was.get(k) and was[k] != now_prints.get(k)]
        if changed:
            print(f"!! THE {' AND '.join(c.upper().replace('_', ' ') for c in changed)} HERE DIFFER FROM WHAT {old.parent.name} STARTED WITH. "
                  "A run made now is a different test. Put the files back, or say in the post that the task changed.")
            break
    accounts = {"claude": claude_account(), "chatgpt": chatgpt_account()}
    cx_model = cx_effort = cx_service_effort = None

    for rnd in rounds:
        for ai in ais:
            run, work = prepare(issue, ai, rnd, skill, a.force, tag)
            if run is None:
                continue
            if rnd == "skill":
                sent = f"/{skill} {prompt}" if ai == "claude" else f"${skill} {prompt}"
            else:
                sent = prompt
            print(f"  run {ai}-{rnd} ...", flush=True)
            started = datetime.datetime.now().astimezone().isoformat(timespec="seconds")
            prints = fingerprint(issue)
            if ai == "claude":
                res = run_claude(sent, work, timeout, extra_tools=extra_tools)
            else:
                if cx_model is None:
                    cx_model, cx_effort = codex_defaults(work.parent)
                    cx_service_effort = SERVICE_EFFORT
                res = run_chatgpt(sent, work, timeout, cx_model, cx_effort, keep=bool(followup), images=images)
            if followup:
                # keep the first answer, then send the second message in the same chat
                (run / "answer-turn1.md").write_text(res["answer"])
                (run / "transcript-turn1.jsonl").write_text(res["out"])
                first = res
                if ai == "claude":
                    res = run_claude(followup, work, timeout, resume=first["chat"], extra_tools=extra_tools)
                else:
                    res = run_chatgpt(followup, work, timeout, cx_model, cx_effort, resume=first["chat"])
                res["secs"] += first["secs"]
                res["turns"] = (res["turns"] or 0) + (first["turns"] or 0)
                # Token counts for a two-message chat (found December 22, 2026): Claude Code reports each message's own
                # usage, so the two are added. A resumed Codex chat reports the running total of the whole chat,
                # so the second figure already IS the total and must not be added to the first.
                res["usage_per_turn"] = [first["usage"], dict(res["usage"])]
                if ai == "claude":
                    res["usage"] = {k: (first["usage"].get(k) or 0) + (res["usage"].get(k) or 0) for k in res["usage"]}
            (run / "transcript.jsonl").write_text(res["out"])
            (run / "answer.md").write_text(res["answer"])
            shutil.move(str(work), str(run / "work"))      # bring the clean folder home
            shutil.rmtree(work.parent, ignore_errors=True)
            # the installed skill stays in work/ on purpose: it shows what the AI had
            meta = {
                "ai": ai, "round": rnd, "surface": res["surface"], "model": res["model"],
                "effort": res["effort"], "plan": accounts[ai]["plan"], "signin": accounts[ai]["signin"],
                "tool_version": res["version"], "started": started, "seconds": round(res["secs"], 1),
                "exit": res["code"], "steps": res["turns"], "usage": res["usage"], "usage_per_turn": res.get("usage_per_turn"),
                "usage_note": "whole chat: Claude = sum of its messages; ChatGPT = the last running total Codex reported",
                "skill": skill if rnd == "skill" else None, "prompt_sent": sent, "followup_sent": followup,
                "command_network": True, "fingerprint_at_start": prints,
                # what was NOT out of the box, so a post can say it
                "codex_features_switched_off": CODEX_OFF[1::2] if ai == "chatgpt" else None,
                "thinking_blocks_in_log": res["out"].count('"type":"thinking"') if ai == "claude" else None,
                # the skills Claude listed at the start of the run, and those of them that are the tester's own
                "claude_skills_seen": res.get("skills_seen") if ai == "claude" else None,
                "personal_skills_seen": res.get("personal_skills_seen") if ai == "claude" else None,
                "unexpected_skills_seen": res.get("unexpected_skills_seen") if ai == "claude" else None,
                "reasoning_output_tokens": res["usage"].get("reasoning_output_tokens") if ai == "chatgpt" else None,
                # "effort" above is what Codex's banner printed ("none" = not set by us). This is what the service
                # then set, read from a tiny saved probe session made just before the run (or the forced value).
                "effort_service_set": (FORCED_EFFORT or cx_service_effort) if ai == "chatgpt" else None,
                "images_attached": images, "claude_extra_tools": extra_tools,
                "files_given": sorted(p.name for p in (issue / "task" / "files").glob("*")) if (issue / "task" / "files").exists() else [],
            }
            # a usage-limit notice is not an answer: mark the run so nobody scores it by mistake
            head = res["answer"][:300].lower()
            if "hit your" in head and "limit" in head or "usage limit" in head or limit_in_log(res["out"]):
                meta["limit_hit"] = True
            (run / "meta.json").write_text(json.dumps(meta, indent=2))
            if meta.get("limit_hit"):
                print(f"    !! {ai} hit a usage limit. This run is NOT an answer. Run it again later with --ai {ai} --round {rnd} --force")
            if meta["exit"] != 0:
                print(f"    !! {ai} ended with exit {meta['exit']}, not 0. Read the transcript before this run is scored or quoted.")
            if meta.get("personal_skills_seen"):
                print(f"    !! {ai} could see the tester's own skills. NOT a clean start: do not publish this run as clean.")
            print(f"    done in {meta['seconds']}s, model {meta['model']}, plan {meta['plan']}, exit {meta['exit']}, answer {len(res['answer'])} chars")


if __name__ == "__main__":
    main()
