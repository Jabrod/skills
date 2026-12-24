---
name: cut-token-use
description: Find where the tokens go in Claude Code or Codex and cut the waste. Use when someone hits usage limits early, says a session fills up fast, asks why it costs so much, or wants a shorter CLAUDE.md or AGENTS.md. Measures saved Claude Code sessions on their computer; for Codex it checks the instruction files and servers. Not for the token use of an app they are building.
license: MIT
---

# Cut token use

Measure first. Most advice about saving tokens fixes something small. Change the biggest number, then stop.

`SKILL_DIR` is the folder that holds this file. The script needs Python 3.9 or newer and no packages. If `python` is not found, try `python3`, then `py -3`, then `uv run python`. Don't install Python without asking.

## 1. Measure

```
python SKILL_DIR/scripts/tokens.py .
```

It prints sizes, tool names and file paths, never what was said. Don't open the saved sessions yourself.

In Claude Code, ask the person to type `/context` and tell you the biggest rows. That shows the size of the tools, which the script can't see. If they can't answer, say that this part was not measured.

## 2. Find the biggest cause

| What you see | What to change |
|---|---|
| The first request is already large | Skills, plugins and MCP servers this project doesn't use. Turn them off for this project. |
| One tool filled the conversation | Ask for less: a part of a file, a count, the last 20 lines, errors only |
| The same whole file read many times | Name the lines that matter in CLAUDE.md, or split the file |
| The average request is far larger than the first | Long sessions. Start a new one for each task. The save-my-place skill carries the work over. |
| A large CLAUDE.md or AGENTS.md | See below |

Text read again from the cache is cheap for each token, but it still fills the conversation.

## 3. Shorten the instruction file, if it is worth it

Keep a line only if the agent would get it wrong without it. Commands, unusual rules and past mistakes stay. Descriptions of folders, general advice and anything the code shows go. Move rules that matter for one kind of work into a skill, which loads only when needed.

Show the new file beside the old one, and wait for a yes. Never remove a rule about safety, secrets or deleting.

## 4. Report

- Where the tokens go: the three biggest, with numbers.
- What to change, biggest first, and roughly how much each one saves. Say which numbers were measured and which are estimates.
- What is not worth changing.

Name each plugin, skill or server before you turn it off, and ask first. After a few new sessions, measure again and compare.
