# What is not in this folder

These files were part of the test and are not here.

| Where | Files | Size | Why |
|---|---|---|---|
| `blocks/coach/chatgpt/transcript.jsonl`, `blocks/coach/claude/transcript.jsonl`, `blocks/day1-ai/chatgpt/transcript.jsonl`, `blocks/day1-ai/claude/transcript.jsonl`, `blocks/day1/chatgpt/transcript.jsonl`, `blocks/day1/claude/transcript.jsonl`, `blocks/kit/chatgpt/transcript.jsonl`, `blocks/kit/claude/transcript.jsonl`, `blocks/miss/chatgpt/transcript.jsonl`, `blocks/miss/claude/transcript.jsonl`, `blocks/price/chatgpt/transcript.jsonl`, `blocks/price/claude/transcript.jsonl`, `blocks/skill-week/chatgpt/transcript.jsonl`, `blocks/skill-week/claude/transcript.jsonl`, `blocks/stop/chatgpt/transcript.jsonl`, `blocks/stop/claude/transcript.jsonl`, `runs/*/transcript.jsonl` | 21 | 3.4 MB | the full log of a run. It holds details of my computer |
| `blocks/skill-week/chatgpt/work/.agents/`, `blocks/skill-week/claude/work/.claude/`, `runs/*/work/.agents/`, `runs/*/work/.claude/` | 20 | 152 KB | the copy of the skill the AI was given |
| `blocks/_earlier`, `pilot` | 81 | 646 KB | a practice run, an earlier wording, or a run that stopped or was not used. The post does not quote its answers |
| `check/verify_post.py` | 1 | 43 KB | a script that reads the newsletter post or its paid files, which are not in this repo |
| `check/shots/*.png` | 4 | 850 KB | screenshots and frames that a tool took of a page or video in this test, while working or scoring |

`skill-as-tested/` holds the skill as the scored runs had it. The one in `skills/resolution/` was edited later and not run again. To see what changed, from the top of this repo:

```
diff -r tests/47-resolution/skill-as-tested skills/resolution
```
