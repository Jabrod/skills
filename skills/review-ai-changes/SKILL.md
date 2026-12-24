---
name: review-ai-changes
description: Show what an AI coding agent really changed, compared with what was asked. Use before committing or merging AI-written code, when a change is bigger than expected, when something that worked is now broken, or when someone asks "what did it touch", "is this safe to commit" or "did it do anything I did not ask for". Finds tests switched off, errors hidden, checks removed, new packages and unasked edits. Not for a style review.
license: MIT
---

# Review AI changes

Compare the change with the request. Agents often finish the job and also switch off a test, hide an error or delete a check, and don't mention it.

`SKILL_DIR` is the folder that holds this file. The script needs Python 3.9 or newer and no packages. If `python` is not found, try `python3`, then `py -3`, then `uv run python`. Don't install Python without asking.

## 1. Write down the request

Copy what the person asked for, in their words. If you don't have it, ask. Don't work it out from the change itself.

## 2. List the easy things to miss

```
python SKILL_DIR/scripts/changes.py .
```

If the work is committed, add `--base` with the version before it, such as `--base main`.

## 3. Read every changed file

The script finds known patterns. You find the rest. Put each change in one group:

| Group | Meaning |
|---|---|
| Asked for | The request needs it |
| Not asked for | The request works without it |
| Weaker than before | A test, check, limit or error message that was there is gone or does less |
| Missing | Part of the request that nothing in the change does |

Look at the line in the file before you report it. `catch {}` around something that may fail harmlessly is fine. Leave it out.

If a new package appears, find out if it exists and if the code uses it. The check-packages skill does the first part. Without it, look the name up on npmjs.com or pypi.org.

If a test was added, ask whether it would fail without the change. The prove-the-fix skill checks that. Without it, work the test through by hand with the old line.

## 4. Report

1. One line: **ready**, **fix these first** or **not what you asked for**.
2. Weaker than before, then missing, then not asked for. For each: the file and line, what happens to a user because of it, and what to do.
3. "Everything else is what you asked for", if it is.

Offer to undo only the unasked parts. Wait for a yes before changing anything.
