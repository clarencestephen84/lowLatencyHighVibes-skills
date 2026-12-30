# What is not in this folder

These files were part of the test and are not here.

| Where | Files | Size | Why |
|---|---|---|---|
| `runs/*/transcript.jsonl` | 4 | 111 KB | the full log of a run. It holds details of my computer |
| `runs/*/work/.agents/`, `runs/*/work/.claude/` | 4 | 12 KB | the copy of the skill the AI was given |

`skill-as-tested/` holds the skill as the scored runs had it. The one in `skills/show-your-maths/` was edited later and not run again. To see what changed, from the top of this repo:

```
diff -r tests/01-numbers/skill-as-tested skills/show-your-maths
```
