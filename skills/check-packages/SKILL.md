---
name: check-packages
description: Check that npm and Python packages are real before installing them. Use when an AI suggests or adds a package, before npm install or pip install of an unfamiliar name, when an install fails with "not found", or to check a whole project for made-up, misspelled, brand new or abandoned packages. Not a scan for known security holes.
license: MIT
---

# Check packages

AI tools sometimes name packages that don't exist. Attackers register those names and wait. Look a name up before you install it.

`SKILL_DIR` is the folder that holds this file. The script needs Python 3.9 or newer and no packages. If `python` is not found, try `python3`, then `py -3`, then `uv run python`. Don't install Python without asking.

## 1. Look them up

Before installing:

```
python SKILL_DIR/scripts/packages.py npm:some-package pypi:another-package
```

A whole project:

```
python SKILL_DIR/scripts/packages.py .
```

It asks the public npm and PyPI websites about each name. If the project has private packages without a scope of their own, ask before you run it, because their names would be sent.

Don't install a package to see if it works. Installing can run its code.

## 2. Decide

| Result | What to do |
|---|---|
| Does not exist | Don't install it. Find what the code needs it for, then use a known package or a few lines of code. |
| One letter from a known name | Almost always a typing mistake. Use the known one. |
| New, or used by few people | Open its page and source code. Does the code match what it says it does? Is the source linked? If you can't tell, don't use it. |
| Its makers say not to use it | Use what they recommend. If they name nothing, choose a package that is still maintained, or something built into the language. |
| Could not check | Say so. It is not a pass. |

Being real and popular doesn't make a package safe, and few downloads don't make it bad. Many good packages are small.

## 3. Report

Only the packages that need a decision, each with the reason and what to use instead. Then the number that had no warning signs. For known security holes, run `npm audit` or `pip-audit` too.
