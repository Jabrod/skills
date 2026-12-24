---
name: check-before-launch
description: Find leaked keys, open databases and unprotected AI routes in an app before it goes live. Use when someone is about to launch, deploy or share an app, built it with AI, uses Supabase or Firebase, or asks "is my app safe", "did I leak a key" or "can people run up my AI bill". Free, runs on their computer. Only for the person's own app. Not a full security audit.
license: MIT
---

# Check before launch

Three mistakes do most of the damage in new apps: a key anyone can copy, a table anyone can read, and an AI route anyone can call. Find those first.

`SKILL_DIR` is the folder that holds this file. The script needs Python 3.9 or newer and no packages. If `python` is not found, try `python3`, then `py -3`, then `uv run python`. Don't install Python without asking.

Only check an app the person owns or works on. Never open `.env` files, never print a key, and never try a key to see if it works.

## 1. Build, then check

Build the app first if it has a build step, because keys often leak there. If you can't build it, or were asked to change nothing, check what is there and say how old the build is. Then:

```
python SKILL_DIR/scripts/launch.py .
```

## 2. Read what it points at

- **Fix before launch**: open each line and make sure it is real. A key in a test file may be made up. A key in the browser may be meant for the browser: Supabase `anon` and `sb_publishable_` keys, Stripe `pk_` keys and Firebase web keys are public by design.
- **Read these, then decide**: open each route and follow it. The check may be in a shared function or in the middleware. Report a route only after you know that nothing protects it.

Then read these yourself, as no script can judge them:

1. A route that takes an id: does it check that the record belongs to the person asking?
2. A price, role or credit amount: does it come from the browser?
3. A webhook: does it check the signature?
4. An uploaded file: is there a limit on size and type?

## 3. Report

Start with the worst thing a stranger could do today, in one sentence. Then the list:

| Now | Before launch | Later |
|---|---|---|
| A key or data is already exposed | A stranger could reach data or spend money | Everything else |

For each: the file and line, what could happen, and the fix.

A leaked key must be replaced where it was made. Deleting it from the code is not enough, because it stays in the git history. The person does that step themselves.

A fix in the code does nothing to a build that already exists. Say that the app must be built and put online again.

End with what this did not cover: the live site, the host's settings and the dashboards. For an app that holds health, money or children's data, say that a person who does security work should check it.

Offer to make the fixes. Database rules can lock real users out, so show the SQL first.
