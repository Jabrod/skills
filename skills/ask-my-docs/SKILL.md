---
name: ask-my-docs
description: Put a person's documents (policies, manuals, product docs, notes, web pages) in Context by Jabrod and answer questions from them with sources. Use when someone wants answers with citations from their own documents, a document collection they can search from several AI tools, or mentions Jabrod Context. Needs a Jabrod account on Plus or Pro. Not for searching code in the current project, or for one short file you can read directly.
license: MIT
---

# Ask my docs

Context by Jabrod keeps a set of documents and answers from them, showing the passage behind each answer. The same documents then work in every tool the person connects.

## Connect once

If the `jabrod-context` tools are already available, skip this.

It needs a Jabrod account on the Plus or Pro plan ([jabrod.com/pricing](https://jabrod.com/pricing)). Give the person the steps for their tool. They sign in or create the account themselves in the browser. Never ask for a password, and never type one.

**Claude Code**

```
claude mcp add --transport http jabrod-context https://jabrod.com/api/mcp/context
```

Then they start a new session, type `/mcp`, choose `jabrod-context` and sign in.

**Codex**

```
codex mcp add jabrod-context --url https://jabrod.com/api/mcp/context
codex mcp login jabrod-context
```

**Grok Build (Cursor)**: add this to `.cursor/mcp.json`, then sign in when it asks:

```json
{ "mcpServers": { "jabrod-context": { "url": "https://jabrod.com/api/mcp/context" } } }
```

If a tool can't open a sign-in page, they can make a key at https://jabrod.com/app/keys and add it to their tool's settings themselves. The setup is at https://docs.jabrod.com/context/mcp. A key must not be pasted into the chat or saved in the project.

## Add documents

1. `list_workspaces`. Use one that fits, or `create_workspace` with a clear name.
2. Tell the person exactly which files or pages you will send to Jabrod, and wait for a yes. Never send keys, `.env` files, or other people's personal details.
3. `add_document` for each one, with a `url`, or with `title` and `text` (Markdown or plain text, up to 2 MB). Add PDF and Word files at https://jabrod.com/app/context.
4. Adding takes a moment. Call `list_documents` until each one is `ready`. If one is `failed`, read out its error.

## Answer questions

- `ask` gives a finished answer with numbered sources. Use it when the person wants the answer.
- `search` gives only the passages. Use it when you need the facts for something you are writing.

Always show the document title, and where in it, for every fact. If `refused` is true, say the documents don't cover it. Don't fill the gap from memory.

Delete a document only when the person asks for that document to be deleted.
