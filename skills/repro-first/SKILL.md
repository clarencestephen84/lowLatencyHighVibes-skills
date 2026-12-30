---
name: repro-first
description: Use when handed a bug report or a customer complaint about software whose cause is not known yet, or when asked to find and fix why a program gives a wrong result, crashes or "used to work". Reproduces the bug with a failing test before touching the code, fixes the cause instead of the symptom, checks what else the same cause breaks, and never weakens existing tests to get a green run. Also use when the user says "reproduce this bug" or "write a failing test first". Not for typos, style, a new feature, a build or setup error, a one-line fix the user has already named, or a wrong total in a spreadsheet or document.
---

# Repro first

A bug fix you can trust has three proofs: the bug existed, it is gone, and nothing else broke. A fix with no failing test before it is a guess.

## Steps

1. **Restate the bug in one sentence**: what was expected, what happened, on which input. If the report has numbers, redo the sum by hand so you know the right answer before you read code. Find the written rule that says what "right" is (README, spec, docs). If there is none, say so and name the assumption you will use.
2. **Find the project's own test command** before anything else: README, `package.json` scripts, `Makefile`, `pyproject.toml`, `Cargo.toml`, `go.mod`, CI files. Run the whole suite once and note how many tests pass and fail before you change anything.
3. **Write a failing test that reproduces the report**, in the project's own test style, with the report's input and the expected result. Run it and show it fail for the reported reason (the wrong value, not an import error). Do not edit product code until you have seen this failure.
4. **Trace the wrong value back to its cause.** Follow it to the first line that produces it. A line that only passes a wrong value along is a symptom. Keep asking "why" until you reach a line that breaks the project's own rule.
5. **Search for everything else that cause touches**: every caller of the faulty function, every copy of the faulty pattern. For each one, work out whether it also gives wrong results. Add a failing test for at least one other affected case.
6. **Make the smallest fix at the cause**, not at the place the report mentions, unless they are the same place. No refactors, renames or tidying in the same change.
7. **Run the whole suite again.** The new tests should pass. For each old test that now fails:
   - Work out by hand, from the written rule, which is right: the test or your fix.
   - If your fix is wrong, change the fix.
   - If the test had the bug baked in, correct its expected value, leave a one-line comment with the reason, and list it in your report.
   - If you cannot tell, leave the test failing, stop, and ask.
8. **Read your own diff** against the original. Keep only lines the fix and its tests need. Take out your debugging lines and name any scratch file you created.

## Report in this order

1. **Bug**: the one-sentence restatement.
2. **Cause**: file, function and line, and why it is wrong, in plain words.
3. **Fix**: what changed, in how many files and lines.
4. **Tests added**: each by name, and that you saw it fail before the fix and pass after.
5. **Also affected**: every other place the same cause hits, with one example of a result that changes. Say whether wrong results may already have gone out. Write "Nothing else found" when true, and what you searched.
6. **Existing tests changed**: each with its old value, new value and reason. "None" when true.
7. **Test run**: the exact command and its last summary line, copied from the output.
8. **Not checked**: what you did not or could not verify, for example records already saved with the wrong value.

## When something is missing

- **No tests in the project**: write the reproduction as one small test file using the language's built-in test tool, or a short script that prints expected and actual. Say the project has no suite, so regressions were not checked beyond that.
- **You cannot run code** (a chat app with no code tool): give the test and the fix as code, mark every result "not run", and give the exact command to run plus the output to expect before and after.
- **You cannot reproduce it**: do not fix on a guess. Report what you tried and ask for the missing detail (exact input, version, steps).

## Never

- Never change product code before a test has failed for the reported reason.
- Never delete, skip, comment out or loosen an existing test to get a green run.
- Never say "tests pass" without the command and its output from this session.
- Never patch only the spot the report mentions when a shared cause sits underneath.
- Never mix unrelated clean-ups into the fix.
