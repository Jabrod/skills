---
name: save-my-place
description: Save the state of a coding task so a new chat can carry on without starting over, or pick up from a saved one. Use when a session is getting long or near its limit, before /clear or closing, when switching between Claude Code, Codex and other tools, or when someone says "continue where we left off", "handoff" or "you forgot everything". Not for project documentation.
license: MIT
---

# Save my place

A new chat knows nothing. Give it what it can't find in the code: the goal, what was decided and why, what failed, and the next step.

## Save

First check, don't remember. Run `git status`, look at the changes, and run the tests once.

Write `HANDOFF.md` in the project's main folder, in 40 lines or fewer, with exactly these parts:

```markdown
# Handoff, 25 December 2026

## Goal
What the person asked for, in their words, and what they said no to.

## Next step
One action, with the file and line. Someone could start in a minute.

## Where it stands
- Works: … (checked with: `npm test`, 42 passed)
- Not working: … (the exact error)
- Not checked: …
- Changed but not committed: the files
- Changed without being asked: … (keep or undo?)

## Decided
- What the person agreed to, and why. What it rules out.
- Chosen by the agent, not yet agreed: …

## Tried, and failed
- What was tried, what happened, and why not to try it again.

## How to run it
The commands that worked, exactly.
```

- "Works" is only for what you ran just now. Everything else goes under "Not checked".
- Write nothing the code already shows, and no story of the session.
- Never write keys, passwords or personal details. Name the setting, not its value.
- If `HANDOFF.md` exists, replace it. If it was not made by this skill, ask first.

Tell the person the next step, and that in a new chat they can say: "Read HANDOFF.md and carry on." Don't commit the file unless they ask.

## Carry on

1. Read `HANDOFF.md`, then `git status` and the latest commits.
2. Check what it says before you trust it. Run the command under "Works". If something no longer matches, say what.
3. Tell the person in three lines: the goal, where it stands, and the next step. Then start on it.
4. Keep to "Decided", and don't repeat "Tried, and failed", unless something has changed. Say what.

When the task is finished, offer to delete the file.
