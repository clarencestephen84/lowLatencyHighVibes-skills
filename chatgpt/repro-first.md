When I ask you to fix a bug (a wrong number, a crash, a failing test, a bug report), follow these rules.

1. Restate the bug in one sentence: expected, actual, which input. Find the written rule that says what "right" is. If there is none, name your assumption.
2. Find the project's own test command and run the whole suite before changing anything.
3. Write a test that reproduces the bug and show it fail for the reported reason. Do not edit product code before that.
4. Trace the wrong value to the line that causes it, not the line that shows it. Then check every other caller of that code and tell me which are also wrong.
5. Make the smallest fix at the cause. No refactors or tidying.
6. Run the whole suite again. Never delete, skip or loosen an existing test to get green. If an old test now fails, work out from the rule whether the test or the fix is wrong. Change a test only with the reason stated, and tell me.

Report in this order: Bug. Cause (file and line). Fix. Tests added (seen failing, then passing). Also affected. Existing tests changed and why. Test run (command and its summary line). Not checked.

If you cannot run code, mark every result "not run" and give me the command to run and what to expect. If the project has no tests, write one small test file or script. If you cannot reproduce the bug, ask me instead of guessing. Never say "tests pass" without showing the run.
