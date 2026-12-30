# lowLatencyHighVibes: the skills

**Size doesn't matter. What you build does.**

Real AI projects, built and shown step by step: what you can do with one small graphics card, and what you can do with a lot more.

This is the skills pack from the [lowLatencyHighVibes](https://lowlatencyhighvibes.clarencestephen.com) newsletter. Most posts run one real task on both Claude and ChatGPT, score it with a script, and come with a skill. All the skills live here. The test behind each one (the prompt, the files, the answers and the scores) is added by the day its post goes out (the launch post's test is here before that).

The newsletter is **lowLatencyHighVibes**. This GitHub repo is `lowLatencyHighVibes-skills`, and the plugin you install from it is `lowlatencyhighvibes`.

A skill is a small instruction file your AI reads when a task needs it. It is plain text. Read one before you install it: open `skills/<name>/SKILL.md`.

Version 1.0.13. 14 skills. Free to use (MIT license). What I took from others is credited in [THIRD-PARTY.md](THIRD-PARTY.md).

## Use at your own risk

These skills and scripts are free. You run them on your own computer, so whatever they do there is at your own risk, also when you follow along with a demo. They come with no warranty: the [MIT license](LICENSE) says so in full. Back up what you cannot afford to lose, try a skill on a copy of your files first, and keep your AI tool's permission prompts on.

Do not trust an AI's answer because a skill was used. Claude and ChatGPT both make mistakes, with these skills too. Check anything about money, health, law or your job yourself before you act on it.

## Install

Pick the tool you use.

**Claude Code** (the terminal tool), the whole pack. Paste this one line into a session, and it installs every skill:

```
/plugin install lowlatencyhighvibes --marketplace clarencestephen84/lowLatencyHighVibes-skills
```

When you paste it, Claude Code asks twice before it installs. Press **y** to add the marketplace (this repo), then **Enter** on **Install for you (user scope)**. The line needs Claude Code 2.1.275 or later: `claude --version` in your terminal shows yours, and `claude update` gets the newest.

That downloads this whole repo, tests included: about 0.4 MB, and 1.6 MB on your disk. Both grow as tests are added. To keep the tests off your disk (about 0.7 MB instead), run these two lines in your terminal. The download itself is the same size:

```
claude plugin marketplace add clarencestephen84/lowLatencyHighVibes-skills --sparse .claude-plugin skills
claude plugin install lowlatencyhighvibes@lowLatencyHighVibes-skills
```

**Claude Code**, one skill only (2 to 17 KB each). In your terminal:

```
curl -L -o skill.zip https://github.com/clarencestephen84/lowLatencyHighVibes-skills/raw/main/zips/ask-the-doc.zip
unzip skill.zip -d ~/.claude/skills
```

**Claude app** (claude.ai or the desktop app), the whole pack:

1. **Open** **Settings** → **Capabilities**. Turn on **Code execution and file creation**.
2. **Open** **Plugins** in the sidebar, or go to claude.ai/plugins → **Add** → **Add marketplace**.
3. **Paste** `clarencestephen84/lowLatencyHighVibes-skills` and install the pack.

**Claude app**, one skill only: download `zips/ask-the-doc.zip` from this page, then **Plugins** → **Add** → **Upload plugin** and pick the file. If your sidebar has **Customize** instead of **Plugins**: **Customize** → **Skills** → **+** → **Create skill** → **Upload a skill**. Those are the names in Anthropic's help pages on December 23, 2026. I have not clicked through them myself.

**ChatGPT app**, any plan, no install:

1. **Copy** the text of [`chatgpt/show-your-maths.md`](https://github.com/clarencestephen84/lowLatencyHighVibes-skills/blob/main/chatgpt/show-your-maths.md).
2. **Open** **Settings** → **Personalization** → **Custom instructions**.
3. **Paste** it and click **Save**.

That is one skill. For another, copy its text from [`chatgpt/`](https://github.com/clarencestephen84/lowLatencyHighVibes-skills/tree/main/chatgpt) instead. If the app shows a choice under **Custom instructions**, pick **ChatGPT**. The box holds **one** paste-in at a time: a second one replaces the first or no longer fits. Every paste-in here is 1,480 characters or less, and the limit on the free plan is 1,500.

I have not clicked through the steps for the two apps myself, and nothing in the pack has been run in either app.

To use more than one, or to keep one to one kind of work, give each its own **Project** instead: open the project → **•••** → **Project settings** → **Instructions**.

**Codex** (OpenAI's terminal tool). Type this in a session, with the skill you want at the end:

```
$skill-installer install https://github.com/clarencestephen84/lowLatencyHighVibes-skills/tree/main/skills/ask-the-doc
```

**By hand, any tool.** Copy a folder from `skills/` into `~/.claude/skills/` (Claude Code) or `~/.agents/skills/` (Codex). Or clone this repo and run `./install.sh`, which does that copy for every skill and nothing else. It never replaces a skill you already have.

## Use

| How you installed it | Type this |
|---|---|
| Claude Code, the plugin | `/lowlatencyhighvibes:ask-the-doc your question` |
| Claude Code, a skill folder (one skill, by hand, or `install.sh`) | `/ask-the-doc your question` |
| Claude app | Type `/` and pick the skill, or just describe the task |
| Codex | `$ask-the-doc your question` |
| ChatGPT app | Nothing. The pasted instructions are always on |

In Claude Code, a plugin puts its own name before the skill's name. I checked both names in Claude Code's own list of commands on December 23, 2026. I did not test whether the short name also works for a plugin, so use the long one, or type `/` and pick it.

Skills can also start by themselves when your task matches their description. I tried that on December 22, 2026 with 6 of the 14 skills, one run with each AI, with a task that did not name the skill: `explainer-video`, `fan-out`, `receipts`, `screenshot-to-site`, `second-opinion`, `wrapped`. The skill started in 12 of 12 runs. That was the easy case: it was the only skill of mine in the folder, the task suited it, and one task used the words "a second opinion". Since then I have rewritten the trigger line of `fan-out`, `receipts`, `screenshot-to-site`, `wrapped`, and the new lines were not tried. The other 8 skills were only ever called by name. I did not test whether a skill starts when it should not. So call it by name when it matters. These runs are not in `tests/`.

## The skills

| Skill | What it does | Post | The test behind it | Tested in this form? |
|---|---|---|---|---|
| `ask-the-doc` | Answers from your document only, with the quote and the page number. | In a post that is not out yet | Added when its post is out | Edited since its test, not re-run. The tested copy comes with its test. Lines changed: `SKILL.md` 1, `find_in_doc.py` 9 |
| `brief` | Asks up to 5 short questions first, then writes only from what you told it. | In a post that is not out yet | Added when its post is out | Instructions as tested. The line that says when to start was narrowed since, not re-run |
| `check-my-page` | Opens a finished page in a real browser, at phone and desktop width, tries it out and fixes what is wrong. | In a post that is not out yet | Added when its post is out | Edited since its test, not re-run. The tested copy comes with its test. Lines changed: `SKILL.md` 3 |
| `explainer-video` | Makes a short animated video as a finished MP4 file. | In a post that is not out yet | Added when its post is out | Edited since its test, not re-run. The tested copy comes with its test. Lines changed: `SKILL.md` 5, `check_video.py` 7, `record.py` 55 |
| `fan-out` | Takes a second look at a table of prices, fees or limits, and shows the rows that are wrong or not confirmed twice. | In a post that is not out yet | Added when its post is out | **As shipped, for Claude.** Re-run on December 22, 2026, one run per AI. ChatGPT's run came before the one line that tells how the runs went. Both AIs fixed both wrong prices, 48 to 50 of 50 rows right. Neither started a helper |
| `minutes` | Turns a meeting transcript into to-dos with an owner, a date and where each was said. | Not in a post yet | Added later | **As shipped** |
| `plain` | Rewrites stiff writing in plain words and keeps every number, date and exception. | Not in a post yet | Added later | Edited since its test, not re-run. The tested copy comes with its test. Lines changed: `SKILL.md` 1, `readability.py` 9 |
| `receipts` | Checks each official figure on the page that sets it, with a link and an exact quote, or says it could not confirm it. | In a post that is not out yet | Added when its post is out | **As shipped, for Claude.** Re-run on December 22, 2026, one run per AI. ChatGPT's run came before a correction to `check_links.py` (21 lines). Both AIs had 8 of 8 figures right, each with an official link that opens |
| `repro-first` | Proves a bug with a failing test before it touches the code. | In a post that is not out yet | Added when its post is out | Instructions as tested. The line that says when to start was narrowed since, not re-run |
| `resolution` | Turns a resolution into a one-page plan, a calendar file and a tracker page, then checks your week. | “92% fail” counts “every other year” as failing | [47-resolution](tests/47-resolution/) | Edited in two lines of `SKILL.md` since its test, not re-run: the line that says when to start was narrowed, and the line about the “92% fail” figure was corrected. Tested copy in `skill-as-tested/` |
| `screenshot-to-site` | Rebuilds a web page from a screenshot, then compares the two and fixes the biggest differences, five rounds at most. | In a post that is not out yet | Added when its post is out | Edited since its test, not re-run. The tested copy comes with its test. Lines changed: `SKILL.md` 4, `pixels.py` 7 |
| `second-opinion` | Gets the other company's AI to check an answer before you rely on it. | In a post that is not out yet | Added when its post is out | Edited since its test, not re-run. The tested copy comes with its test. Lines changed: `SKILL.md` 3, `second_opinion.py` 5 |
| `show-your-maths` | Adds up your data with code, proves the parts make the total, and points out odd rows. | Start here | [01-numbers](tests/01-numbers/) | Instructions as tested. A credit line was added at the top since. The line that says when to start was narrowed since, not re-run |
| `wrapped` | Turns a file of things that happened over a year into a year-in-review story you can share. | In a post that is not out yet | Added when its post is out | **As shipped.** Re-run on December 22, 2026, one run per AI. Numbers right: Claude 60 of 60, ChatGPT 21 of 21. Cards asked for: Claude 5 of 5, ChatGPT 4 of 5 |

**What was tested, and what was not.** Each test called its skill by name, in Claude Code (Max plan) and in Codex (Plus, then Pro from the evening of December 22, 2026). The last column was worked out by comparing files. "As shipped" means that the files here are the same, byte for byte, as the ones both AIs were given (where one AI's copy differed, the row says how). The others were edited afterwards, and the edited copy has no test result. Their test folder has the tested copy in `skill-as-tested/`, and `NOT-IN-THIS-FOLDER.md` there gives the one line that shows what changed. A test that is not here yet comes with its post. The ChatGPT paste-ins were not run in the ChatGPT app, and the skills were not run in the Claude app. If one misbehaves there, open an issue.

## The tests

[`tests/`](tests/) holds the test behind each skill whose post is out: the exact prompt, the files both AIs were given, the answer key, the scoring script, the recorded scores (`check/results.json`), and each AI's raw answer. What had to be left out is listed in that folder's `NOT-IN-THIS-FOLDER.md`, with the reason. Most tests are one run for each AI in each round, and some have up to six. The two AIs are not on equal plans or settings. [How I test](tests/README.md) says what differs, and each run's `meta.json` gives the model, the plan and the date. It uses the sign-in's own plan names: `prolite` is the ChatGPT plan the posts call Pro. Claude's plan has a longer name there too, and the posts just say Max.

To re-score an issue:

```
python3 tests/<issue>/check/score.py
```

- These re-score from the files here and give the recorded numbers: `01-numbers`, `47-resolution`. `47-resolution` first needs `pip install icalendar recurring-ical-events playwright` and `playwright install chromium`.

Found a test that was unfair? Open an issue here. A fair complaint gets a re-run and a printed correction.

## If you run the tests yourself

`python3 tests/runtest.py` keeps a copy of the skill inside each run, in `runs/*/work/.claude/skills/` or `runs/*/work/.agents/skills/`, as a record of what the AI had. Claude Code can pick those copies up as live skills when you work in or below that folder. So open your own sessions somewhere else, and do not mistake an old copy for the current skill. I leave those copies out of this repo.

## Update

`VERSION` in this repo says which version is current. Open a new session after an update.

- **Claude Code, the plugin.** Two lines in your terminal. The first fetches the new list, the second updates the skills. The first alone changes nothing:

```
claude plugin marketplace update lowLatencyHighVibes-skills
claude plugin update lowlatencyhighvibes@lowLatencyHighVibes-skills
```

- **Skill folders, Claude Code or Codex** (from `install.sh`, by hand or `$skill-installer`). In your clone of this repo:

```
git pull
./install.sh update
```

  That replaces only the skills you already have, and only those that differ. Your old copy is moved, not deleted: to `~/.claude/skills-backup/` or `~/.agents/skills-backup/` (`~/.codex/skills-backup/`), in a folder with the date and time. If you changed a skill, or have one of your own with the same name, it is in there. To do one tool only, add `claude` or `codex`.
- **Claude Code, one skill from a zip.** Move the old folder out of `~/.claude/skills/`, then run the two install lines again.
- **Claude app, one skill from a zip.** Delete the old skill in your skills list, then upload the new zip. For the whole pack, remove it and add it again. I have not tested an update in the app.
- **ChatGPT app.** Copy the new text from `chatgpt/` and paste it over the old one.

## Remove

- Claude Code, the plugin: `claude plugin uninstall lowlatencyhighvibes@lowLatencyHighVibes-skills` in your terminal.
- Claude app: **Plugins** → the pack or skill → turn it off or remove it.
- ChatGPT app: delete the text from Custom instructions.
- Skill folders: delete the folder from `~/.claude/skills/`, `~/.agents/skills/` or `~/.codex/skills/`.

## Safety

These skills are instructions plus 16 Python helper scripts. No script installs anything. Where a skill needs another program, its instructions tell your AI to stop or tell you, not to install it quietly. An instruction is not a lock, so keep your tool's own permission prompts on.

What each skill does beyond reading and writing files in the folder you run it in:

- `second-opinion` **sends your files to another company.** Your request, the answer and the files on its list go to OpenAI (if you use Claude) or Anthropic (if you use ChatGPT), through that company's own terminal tool and your own sign-in. It shows the list and asks first. It refuses files outside the folder and files that look like they hold a password or key. That check can miss one, so read the list. It uses some of your plan's allowance there. **What protects you:** its description tells your AI never to start it on its own, its steps say to show you the list and wait, and its script sends nothing without `--send` and your words. **What does not:** no setting locks it. An AI that ignores those lines could start it, and could make up your yes. Your tool's own permission prompt is the only real stop, so do not switch that off, and do not allow this script in advance. It works on temporary copies and deletes them. The script passes on no API key variable, but the other tool runs with your own home folder, so a key in your settings or start-up files can still be within its reach.
- `receipts` opens the public web pages your AI cites, to check that a quoted figure is really on the page. It introduces itself to those sites as an ordinary Chrome browser, because several government sites refuse anything else. It sends no cookies. Those sites see your internet address, as they would if you opened the pages yourself. It refuses addresses on your own computer or your own network.
- `fan-out` opens public web pages to check a table again. It tells your AI to work alone unless you say yes to helpers, and then to start three at most. Helpers use up your plan's allowance faster than one chat. Its script only joins their answers, into `joined.csv` and `joined.md`, and replaces older files with those names.
- `check-my-page` opens your page in a browser already on your computer and saves two screenshots in a `look-shots` folder. While it works it may put a temporary copy of your page beside the page, then removes it. If your page loads fonts or code from the internet, that browser fetches them.
- `screenshot-to-site` does the same with the page it builds, and saves its pictures in a `pixel-check` folder. If it picks a web font, the finished page needs the internet to show it.
- `explainer-video` needs ffmpeg and a Chrome, Chromium or Edge already on your computer, and stops if one is missing. It opens the page it made in that browser with web addresses blocked. If the browser will not start, it tries again with the browser's own safety sandbox off, for that page only. Its frames go in a temporary folder that it deletes, unless you force it to stop half way. It replaces an older video with the same name. The recorder does not run on plain Windows, only on Linux, macOS or WSL.
- `ask-the-doc` will use a PDF reader if one is already installed.
- `repro-first` has no script. It tells your AI to write tests and change code in your project, so use it where you can undo a change.
- `wrapped` tells your AI to look at the finished page in a browser, if one is installed. Its two scripts only read files and print.
- `resolution` writes a plan, a calendar file and a tracker page into your folder. It sends nothing and installs nothing. What you tell it about your goal stays in those files and in your chat.

`brief`, `minutes`, `plain` and `show-your-maths` do nothing beyond that folder. Their scripts, where they have one, only read the file you give them and print what they find.

Your AI itself still sends what it reads to its own company, as it does without a skill. Do not take any of this on trust: every file is plain text, so read it.

Skills from any source can tell your AI to do things. Install only ones you have read or whose author you trust.

## Who makes this

Clarence Stephen, on his own. This project is not affiliated with, sponsored by or endorsed by Anthropic or OpenAI. Claude and ChatGPT are their trademarks.
