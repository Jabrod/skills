---
name: prove-the-fix
description: Prove that a bug fix works by running the tests with the fix and without it. Use when an agent says a bug is fixed, before calling a fix done, when a bug came back after being "fixed", or when someone asks if a test really tests anything. Works with any test command in a git project. Not for new features that have no earlier behaviour to compare with.
license: MIT
---

# Prove the fix

A passing test proves nothing if it also passes with the bug still there. Run the same tests twice, with the fix and without it. Only "fails without, passes with" counts.

`SKILL_DIR` is the folder that holds this file. The script needs Python 3.9 or newer and no packages. If `python` is not found, try `python3`, then `py -3`, then `uv run python`. Don't install Python without asking.

## 1. Have a test for this bug

Write one if there is none. Use the person's own example of what went wrong, and assert the result they expected.

Pick numbers that tell the two apart. "10 percent off, not 10 off" needs an order of 200, because on an order of 100 both give 90.

## 2. Run it both ways

From the folder where the tests normally run:

```
python SKILL_DIR/scripts/prove.py --test "npm test -- cart"
```

- Give the smallest command that runs this test.
- If the fix is already committed, add `--base` with the version before it, such as `--base HEAD~1`.
- If a test file's name doesn't show that it is a test, add `--tests path/to/file`.

The version without the fix lives in a folder named `.prove-fix` for the length of the run. The project's own files are not changed. Packages missing from the older version, or a test that uses a real database, can give a false failure.

## 3. Read the result

| It says | What to do |
|---|---|
| LOOKS PROVEN | Read the failure in "without the fix". It must be the bug: the wrong value or the reported error. A missing import, file or setting is not the bug, so change the test and run again. |
| NOT PROVEN | The test can't see the bug. Change the test, not the fix, and run again. |
| NOT FIXED | Go back to the cause. |

If the project has no tests and no way to run one, repeat the person's steps with and without the fix, and show both results. If you can't do that either, say "not proven".

## 4. Report

Four lines:

1. **Proven**, **not proven** or **not fixed**.
2. Without the fix: the line that failed, quoted.
3. With the fix: the number of tests that passed.
4. What this does not cover, such as skipped tests, another browser or real data.

If you saw other damage in the change, such as a deleted check, a skipped test or a package nobody uses, add a short list after the four lines. Don't fix it without asking.
