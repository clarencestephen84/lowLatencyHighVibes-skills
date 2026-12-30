#!/usr/bin/env python3
"""Run one issue's task on YOUR OWN model, with the same tool the ChatGPT lane uses (Codex).

  python3 tests/runlocal.py tests/01-numbers                                    # vLLM on port 8000
  python3 tests/runlocal.py tests/01-numbers --url http://localhost:11434/v1 --model NAME   # Ollama
  python3 tests/runlocal.py tests/01-numbers --url http://localhost:9931/v1                 # llama.cpp (its default port)

Needs: Python 3.11+, the Codex CLI, and a server that answers /v1/responses with tool calling on.
Codex is not signed in here and no key is used: only the model on your machine answers.

The task folder is the one tests/runtest.py uses (task/prompt.txt, files/, config.json, followup.txt).
Runs are saved the same way: <out>/runs/local-plain/{work/,answer.md,transcript.jsonl,session.jsonl,meta.json}
  --round skill   install the task's skill first and call it by name (saved as local-skill)
  --tag 2         save a repeat beside the first one (local-plain-2)
  --out DIR       save under another folder than the issue's own

What the model's commands may touch: they write in the work folder and the temp folder only. They cannot
open anything else in your home folder (keys, documents, this project and its answer keys) except the
folders where programs live. They have internet, like the other lanes, unless you add --no-network.
"""
import argparse, datetime, json, os, re, shutil, signal, subprocess, sys, time, urllib.request
from pathlib import Path
from urllib.parse import urlparse

sys.path.insert(0, str(Path(__file__).resolve().parent))
from runtest import PACK, clean_env, fingerprint

CLEAN = Path.home() / ".cache" / "ai-test-runs"
PROGRAMS = {".cache", ".local", ".npm", ".nvm", "miniconda3", "anaconda3"}   # home folders the commands may read


def get(url):
    with urllib.request.urlopen(url, timeout=30) as r:
        return r.read().decode()


def server_facts(url, wanted):
    """Ask the server what it is serving. The name in meta.json is the server's own, never a nickname."""
    models = json.loads(get(url + "/models"))["data"]
    m = next((x for x in models if x["id"] == wanted), None) if wanted else models[0]
    if not m:
        sys.exit(f"the server does not serve '{wanted}'. It serves: {', '.join(x['id'] for x in models)}")
    ctx = m.get("max_model_len") or (m.get("meta") or {}).get("n_ctx")      # vLLM | llama.cpp
    req = urllib.request.Request(url + "/responses", method="POST", headers={"Content-Type": "application/json"},
                                 data=json.dumps({"model": m["id"], "input": "Say OK", "max_output_tokens": 300}).encode())
    try:
        with urllib.request.urlopen(req, timeout=300) as r:
            d = json.load(r)
    except Exception as e:
        sys.exit(f"{url}/responses does not answer ({e}). Codex needs it: update the server.")
    return m["id"], m.get("root"), ctx, {k: d.get(k) for k in ("temperature", "top_p")}


def counters(url):
    """vLLM's running totals, to work out speed. Other servers: nothing is recorded."""
    want = {"generation_tokens_total": "out", "prompt_tokens_total": "in", "request_decode_time_seconds_sum": "decode_s",
            "time_to_first_token_seconds_sum": "first_token_s", "time_to_first_token_seconds_count": "requests"}
    try:
        text = get(url.rsplit("/v1", 1)[0] + "/metrics")
    except Exception:
        return {}
    return {short: sum(float(v) for v in re.findall(rf"^vllm:{name}(?:{{.*?}})? (\S+)$", text, re.M)) for name, short in want.items()}


def codex_home(folder, url, model, ctx, network):
    """A private Codex settings folder for this run. Your own ~/.codex is not read or changed."""
    home = Path.home()
    deny = [p for p in home.iterdir() if p.name not in PROGRAMS and not re.search(r"\.(lock|tmp)\b", p.name)]   # a lock file may be gone a second later
    deny += [p for p in Path("/mnt").glob("?") if p.is_dir()]               # Windows drives, under WSL
    lines = [f'model = "{model}"', 'model_provider = "mylocal"', 'approval_policy = "never"', 'web_search = "disabled"',
             'default_permissions = "lane"'] + ([f"model_context_window = {ctx}"] if ctx else [])
    lines += ["[model_providers.mylocal]", 'name = "mylocal"', f'base_url = "{url}"', 'wire_api = "responses"',
              "stream_idle_timeout_ms = 900000",
              "[permissions.lane]", 'extends = ":workspace"', "[permissions.lane.filesystem]"]
    lines += [f'{json.dumps(str(p))} = "deny"' for p in sorted(deny)]
    lines += ["[permissions.lane.network]", f"enabled = {'true' if network else 'false'}"]
    folder.mkdir(parents=True)
    (folder / "config.toml").write_text("\n".join(lines) + "\n")
    (folder.parent / "home").mkdir()     # an empty home, so a login shell cannot load your keys from .bashrc


def codex(prompt, work, timeout, resume=None):
    base = work.parent
    env = {**clean_env(), "HOME": str(base / "home"), "CODEX_HOME": str(base / "codex")}
    last = base / "answer.md"
    last.unlink(missing_ok=True)
    cmd = ["codex", "exec"] + (["resume"] if resume else []) + ["--skip-git-repo-check", "--ignore-rules", "--json", "-o", str(last)]
    cmd += [resume, prompt] if resume else ["--", prompt]
    t = time.time()
    p = subprocess.Popen(cmd, cwd=work, env=env, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                         text=True, start_new_session=True)
    try:
        out, err = p.communicate(timeout=timeout)
        code = p.returncode
    except subprocess.TimeoutExpired:
        os.killpg(p.pid, signal.SIGKILL)      # the whole group: a leftover Codex would keep using your model
        out, err = p.communicate()
        code = "timeout"
    res = {"code": code, "out": out, "err": err, "secs": time.time() - t, "usage": {}, "steps": 0, "chat": resume}
    said = ""
    for line in out.splitlines():
        try:
            ev = json.loads(line)
        except ValueError:
            continue
        item = ev.get("item", {}).get("type")
        if item == "agent_message" and ev["item"].get("text", "").strip(): said = ev["item"]["text"]
        if ev.get("type") == "thread.started": res["chat"] = ev.get("thread_id")
        if ev.get("type") == "turn.completed": res["usage"] = ev.get("usage", {})
        if ev.get("type") == "item.completed" and item not in ("agent_message", "error"): res["steps"] += 1
    # Codex reports calls it had to refuse (a bad argument, for example) only on its error stream
    res["refused"] = len(re.findall(r"ERROR codex_core::tools::router", err))
    # a run cut off by the time limit has no final answer: keep the last thing it said, and say so in meta.json
    res["answer"], res["cut_off"] = (last.read_text(), False) if last.exists() else (said, True)
    return res


def gpu():
    try:
        out = subprocess.run(["nvidia-smi", "--query-gpu=name,memory.total", "--format=csv,noheader,nounits"], capture_output=True, text=True).stdout
        name, mb = out.splitlines()[0].rsplit(",", 1)
        return f"{name.replace('NVIDIA GeForce ', '').strip()}, {round(int(mb) / 1024)} GB"
    except Exception:
        return "not read"


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("issue")
    ap.add_argument("--url", default="http://localhost:8000/v1")
    ap.add_argument("--model", help="default: the first model the server lists")
    ap.add_argument("--model-file", help="read the model name from the first line of this file")
    ap.add_argument("--round", choices=["plain", "skill"], default="plain")
    ap.add_argument("--tag", default="")
    ap.add_argument("--out")
    ap.add_argument("--timeout", type=int)
    ap.add_argument("--no-network", action="store_true")
    ap.add_argument("--force", action="store_true")
    a = ap.parse_args()

    issue, url = Path(a.issue).resolve(), a.url.rstrip("/")
    out_dir = Path(a.out).resolve() if a.out else issue
    cfg = json.loads((issue / "task" / "config.json").read_text())
    prompt = (issue / "task" / "prompt.txt").read_text().strip()
    fu = issue / "task" / "followup.txt"
    followup = fu.read_text().strip() if fu.exists() else None
    skill = cfg.get("skill") if a.round == "skill" else None
    if a.round == "skill" and not skill: sys.exit("this task has no skill in config.json")
    timeout = a.timeout or int(cfg.get("timeout", 900))

    run = out_dir / "runs" / (f"local-{a.round}" + (f"-{a.tag}" if a.tag else ""))
    if run.exists():
        if not a.force: sys.exit(f"skip {run.name}: already there (use --force to run again)")
        shutil.rmtree(run)
    wanted = Path(a.model_file).expanduser().read_text().split()[0] if a.model_file else a.model
    model, root, ctx, sampling = server_facts(url, wanted)

    base = CLEAN / f"{issue.name}-{run.name}"
    if base.exists(): shutil.rmtree(base)
    work = base / "work"
    work.mkdir(parents=True)
    if (issue / "task" / "files").exists(): shutil.copytree(issue / "task" / "files", work, dirs_exist_ok=True)
    if skill: shutil.copytree(PACK / skill, work / ".agents" / "skills" / skill)
    codex_home(base / "codex", url, model, ctx, not a.no_network)

    sent = f"${skill} {prompt}" if skill else prompt
    print(f"  run {issue.name} {run.name} on {model} ...", flush=True)
    started, prints, before = datetime.datetime.now().astimezone().isoformat(timespec="seconds"), fingerprint(issue), counters(url)
    turns = [codex(sent, work, timeout)]
    if followup and turns[0]["chat"]: turns.append(codex(followup, work, timeout, resume=turns[0]["chat"]))
    after, last = counters(url), turns[-1]

    run.mkdir(parents=True)
    clean = lambda s: s.replace(str(base), "RUN").replace(str(Path.home()), "HOME").replace(Path.home().name, "USER").replace(os.uname().nodename, "HOST")   # no user or computer name in the saved logs
    if len(turns) > 1:
        (run / "answer-turn1.md").write_text(turns[0]["answer"])
        (run / "transcript-turn1.jsonl").write_text(clean(turns[0]["out"]))
    (run / "answer.md").write_text(clean(last["answer"]))
    (run / "transcript.jsonl").write_text(clean(last["out"]))
    (run / "stderr.txt").write_text(clean("\n".join(t["err"] for t in turns)))
    logs = sorted((base / "codex" / "sessions").rglob("*.jsonl"))
    (run / "session.jsonl").write_text(clean("".join(f.read_text() for f in logs)))     # the full log, with the model's thinking
    shutil.move(str(work), str(run / "work"))
    shutil.rmtree(base, ignore_errors=True)

    d = {k: after[k] - before[k] for k in after} if before and after else {}
    host = urlparse(url)
    meta = {
        "ai": "local", "round": a.round, "surface": "Codex (OpenAI's terminal agent), pointed at a local server",
        "endpoint": f"localhost:{host.port}" if host.hostname in ("localhost", "127.0.0.1", "::1") else "another machine",
        "model": model, "model_path_reported": root, "context_window": ctx, "sampling": {**sampling, "set_by": "server default"},
        "effort": "server default", "plan": "none (own hardware)", "signin": "none", "hardware": gpu(),
        "tool_version": subprocess.run(["codex", "--version"], capture_output=True, text=True).stdout.strip(),
        "started": started, "seconds": round(sum(t["secs"] for t in turns), 1), "exit": last["code"], "answer_is_last_message_before_cut_off": last["cut_off"],
        "steps": sum(t["steps"] for t in turns), "refused_tool_calls": sum(t["refused"] for t in turns),
        "usage": last["usage"], "usage_turn1": turns[0]["usage"] if len(turns) > 1 else None,
        "server_counters": {k: round(v, 2) for k, v in d.items()},
        "tokens_per_second": round(d["out"] / d["decode_s"], 1) if d.get("decode_s") else None,
        "skill": skill, "prompt_sent": sent, "followup_sent": followup, "web_search_tool": False,
        "command_network": not a.no_network, "fingerprint_at_start": prints,
        "files_given": sorted(p.name for p in (issue / "task" / "files").glob("*")) if (issue / "task" / "files").exists() else [],
    }
    (run / "meta.json").write_text(json.dumps(meta, indent=2))
    print(f"    done in {meta['seconds']}s, exit {meta['exit']}, {meta['steps']} steps, {meta['refused_tool_calls']} refused, "
          f"{meta['tokens_per_second']} tokens/s, answer {len(last['answer'])} chars")


if __name__ == "__main__":
    main()
