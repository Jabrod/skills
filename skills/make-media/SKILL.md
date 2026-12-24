---
name: make-media
description: Make images and voice-overs with Jabrod Art Studio from the coding tool, such as a hero image, product picture, thumbnail, app illustration or spoken narration, and save them in the project. Use when someone asks to generate an image or speech and has or wants a Jabrod account, or mentions Jabrod Art. Free accounts get 50 credits a month. Not for icons, charts or diagrams that are better written as SVG or code, and it can't make video.
license: MIT
---

# Make images and voice

Jabrod Art Studio makes the picture or voice. You help the person describe it, keep the cost low, and put the file where the project needs it.

## Connect once

If the `jabrod-art` tools are already available, skip this.

It needs a Jabrod account, which is free. Give the person the steps for their tool. They sign in or create the account themselves in the browser. Never ask for a password, and never type one.

**Claude Code**

```
claude mcp add --transport http jabrod-art https://jabrod.com/api/mcp/art
```

Then they start a new session, type `/mcp`, choose `jabrod-art` and sign in.

**Codex**

```
codex mcp add jabrod-art --url https://jabrod.com/api/mcp/art
codex mcp login jabrod-art
```

**Grok Build (Cursor)**: add this to `.cursor/mcp.json`, then sign in when it asks:

```json
{ "mcpServers": { "jabrod-art": { "url": "https://jabrod.com/api/mcp/art" } } }
```

If a tool can't open a sign-in page, they can make a key at https://jabrod.com/app/keys and add it to their tool's settings themselves. The setup is at https://docs.jabrod.com/art/studio/mcp. A key must not be pasted into the chat or saved in the project.

## Make it

1. Look at the project first: its colours, its style, and the size of the place the picture goes.
2. Call `get_credits` and `list_models`. Tell the person what it will cost and what is left. Wait for a yes, unless they already agreed to that cost.
3. Make **one** image first with `generate_image`. Describe the subject, the setting, the light and the style. Pick the closest `aspect`. Leave out words inside the picture and add text in code, where it stays sharp and can be translated.
4. For voice, use `generate_speech` with a voice from `list_models`. Agree on the script before you make it.
5. Look at the result before you show it. If it is wrong, change one thing in the description and ask before spending more credits.

## Put it in the project

Download the file from the returned `url` into the project's image or audio folder, with a clear name. Add it to the page with a useful `alt` text. Everything made is also in the person's Library in Art Studio.

Don't make pictures of real people without their permission, or copy another brand's logo or characters.

If there are not enough credits, say how many are left. Free credits come back on the 1st of the month, and plans are at https://jabrod.com/art#plans.
