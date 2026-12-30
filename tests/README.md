# How I test

I give Claude and ChatGPT the same real task and check the answers. This page says how, what is not equal, and what you cannot check. The list of tests is at the end.

**Tests appear here when their posts are published. One is early: `47-resolution`, the test behind the launch post of January 1, 2027, is here from the first upload, before that post is out.** This page describes all of them, so it also names tests that are not in this folder yet.

## The rules

1. **Same prompt, same files.** Word for word. Both are in each test's `task/` folder. The skill rounds of 4 tests are an exception: the two AIs had the same prompt and files, but not the same copy of my skill. In tests `02` (`find_in_doc.py`, 9 lines), `03` (`check_links.py`, 16 lines), `05` (`readability.py`, 3 lines), I corrected the skill's helper script after Claude's run and before ChatGPT's. The instructions in `SKILL.md` were the same for both. In test `14`, ChatGPT ran an older version of the `fan-out` instructions, and Claude ran the version I reworded later. The re-runs of December 22 differ too, in two skills: `receipts` in the same helper script, `fan-out` in one line of `SKILL.md`. The table on the front page says so.
2. **A clean start.** No custom instructions, no memory, no plugins and a new empty folder for every run. Two exceptions. First, 8 early Claude runs (in tests `02`, `03`, `05`, `07`) started inside my project folder, so they could see a skill from my own project, the one that helps me build these posts. None used it. 5 of the 8 are in the public folders of those tests; the others are from earlier rounds that I set aside. Answers or log extracts of those runs are also used in tests `10`, `13`, `16`. Second, on December 22, 2026 a change of mine let 15 Claude runs behind the posts see my own installed skills. One used one. It also touched 3 re-runs of the skills in this repo (`fan-out`, `receipts`, `wrapped`); none of those used one. I ran all of them again, clean. Some results moved. The posts print the clean runs, and where one still mentions an old run, it says so. The folders here have the clean runs. Of one replaced run, only the scores are public, in the `check/` folder of test `14` ("first version"), because the post tells that result. The 15 are listed in [clean-start-reruns.json](clean-start-reruns.json).
3. **A hidden catch.** Most tasks hide something a careful person would notice, and the prompt never mentions it. The rest are judged on the finished work alone.
4. **Scored by code where code can score.** Most of the scoring is code. Some answers had to be read and judged, by Claude or by a person. Claude is one of the two contestants.
5. **You can check it.** The prompt, the files, both answers, the answer key and the scorer are here from the day the post is out (the launch post's test before that). What is held back is listed in each folder's `NOT-IN-THIS-FOLDER.md`, with the reason.

**Rounds.** Round 1 is the prompt alone. Round 2 is the same prompt with the post's skill copied into the run's folder and called by name. Some tests have no round 2.

**How many runs.** One for each AI in each round, unless the post says more. Some tests have up to six. One run is one try on one day, so it does not show which AI is better in general. A tie is called a tie.

## What ran

| | Claude | ChatGPT |
|---|---|---|
| Tool | Claude Code 2.1.355, 2.1.356 and 2.1.357, as each run's `meta.json` says | Codex CLI 0.179.0 |
| Model | `claude-fable-5-2` | `gpt-6.3-astra` |
| Plan | Max | Plus, then Pro from the evening of December 22, 2026 |
| Thinking | on, its default | its default: low on Plus, medium on Pro |

These are the two companies' terminal tools. I did not test the chat apps, which may behave differently. Each run's `meta.json` gives its own model, plan and date. One early side run is recorded on ChatGPT's free plan.

**The plan names in `meta.json`** are the ones the sign-ins report, and they differ from the names in the posts. Claude's plan has a longer name there, and the posts just say Max. `plus` is ChatGPT Plus, `free` is ChatGPT's free plan, and `prolite` is what the ChatGPT sign-in reports for the plan the posts call Pro.

**About the thinking setting.** I set none, unless a post says so, and the service then chose one. Codex writes the choice down only in sessions it saves, and I have 68 of those for this model from that day: 12 on Plus, all low, and 56 on Pro, all medium. That is what "low on Plus, medium on Pro" rests on. Of the 13 ChatGPT runs here, 11 recorded theirs. In a `meta.json`, `effort: none` means "not set by me". Where a run did record the service's choice, it is under `effort_service_set`.

## What is not equal

- **The plans and the thinking**, as in the table.
- **The sandbox.** Codex runs in a sandbox that lets it write only in the test folder and the computer's temporary folders. Claude Code runs with no sandbox.
- **The internet.** Codex's commands have no internet unless you turn it on. I turned it on during December 22, 2026, so both sides can install a tool or open a link. Those runs have `command_network: true` in `meta.json`. Claude Code's commands can go online by default.
- **Six Codex features are switched off:** `apps`, `plugins`, `remote_plugin`, `browser_use`, `browser_use_external` and `computer_use`. They are on by default. I switch them off to keep tests away from my real accounts. I have not tested whether they would have changed a result. Claude had no browser tool either.
- **Speed.** Runs often overlap. Of the 25 Claude and ChatGPT runs here with a start time and a length, 15 ran at the same time as at least one other test run, and other work was using the same computer. So every time in a post is rough.

## What you cannot check

- **The full logs** of the runs are not here, because they hold details of my computer. Some folders have a cleaned extract in `logs-public/`.
- **Some scorers need those logs.** They say so, stop, and leave the recorded scores as they were.
- **When a key was written.** The answer key is meant to be made before the runs. My earliest tests cannot show that it was, and a few keys were added to after the runs. Where I corrected a key or added to it later, the post says so. My main runner stores a fingerprint of the key and the task with each run, as `fingerprint_at_start`. Where a `meta.json` has none, there is no such record. That is so for Claude's runs in the earliest tests (`01` to `09`) and for many extra runs of a printed prompt.
- **Runs that belong to a paid part** are not here. The tests, the scoring code and the corrections of the free part are.

## A model on my own PC

Some posts also test a model that runs on my own computer. It is scored by the same code and kept out of the two-way result.

## Who is judging

An AI assistant helps me build each test and draft each post. That assistant is Claude, one of the two contestants. I would rather say it than hide it.

I pay for both plans myself. This project is not affiliated with Anthropic or OpenAI. Found a test that was unfair? Open an issue. If I got it wrong, I print a correction.

## Which test belongs to which issue

The folders `01` to `09` are early, small tests. They are not issues of their own. Later posts use their runs.

| Issue | Tests |
|---|---|
| Start here | [01-numbers](01-numbers/) |
| “92% fail” counts “every other year” as failing | [47-resolution](47-resolution/) |

In each folder: `task/` is the prompt and the files both AIs got, `check/` the answer key, the scoring script and the scores, `runs/` each AI's answer and files. `logs-public/` holds cleaned extracts of the run logs, where there are any. `extra/`, `reviews/`, `blocks/` and `tests/` hold further runs an issue used. `NOT-IN-THIS-FOLDER.md` lists what was left out and why.

`runtest.py` and `runlocal.py`, next to this page, are the programs that ran the tests. They are here first of all so you can read how a run was made. You can also run them yourself, if you have both command-line tools and are signed in to both. A run uses your own plans' allowance. I have only run them on my own computer.
