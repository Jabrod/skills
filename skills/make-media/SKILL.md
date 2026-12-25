---
name: make-media
description: Make images, short video clips and voice-overs with Jabrod Art Studio from the coding tool, such as a hero image, product picture, thumbnail, app illustration, short promo clip or spoken narration, and save them in the project. Use when someone asks to generate an image, video or speech and has or wants a Jabrod account, or mentions Jabrod Art. Free accounts get 50 credits a month; video starts at Plus. Not for icons, charts or diagrams that are better written as SVG or code.
license: MIT
---

# Make images, video and voice

Jabrod Art Studio makes the picture, clip or voice. You help the person describe it, keep the cost low, and put the file where the project needs it.

## Connect once

If the `jabrod-art` tools are already available, skip this.

It needs a Jabrod account. A free one makes pictures and voice; video starts at Plus. Give the person the steps for their tool. They sign in or create the account themselves in the browser. Never ask for a password, and never type one.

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
5. For video, describe one shot: the subject, what moves, the camera and the light. A clip costs its seconds times the price for its resolution in the model's `creditsPerSecond`, or `audioCreditsPerSecond` with sound, rounded up. If the resolution isn't listed in `audioCreditsPerSecond`, that model has no sound there. Work out the cost and get a yes first. Pass `seconds`, `resolution` and `audio` yourself so the price matches. Start it with `generate_video`, then check its `job` with `get_video` about every 15 seconds until it says `done` or `error`. It usually takes one to three minutes, and a job can be checked for two hours. If it fails, that check gives the credits back. Don't start a second clip while one is pending.
6. Look at the result before you show it. If it is wrong, change one thing in the description and ask before spending more credits.

## Put it in the project

Download the file from the returned `url` into the project's image, video or audio folder, with a clear name. Add it to the page with a useful `alt` text for a picture, and controls for a clip or sound. Finished files are also in the person's Library in Art Studio.

Don't make pictures of real people without their permission, or copy another brand's logo or characters.

If there are not enough credits, say how many are left. Free credits come back on the 1st of the month, and plans are at https://jabrod.com/art#plans.
