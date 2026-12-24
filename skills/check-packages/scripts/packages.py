"""Checks that packages are real, and flags the ones that look risky, for the check-packages skill.

python packages.py [project folder]              every package the project lists
python packages.py npm:left-pad pypi:requests    only these, before you install them

It asks the public npm and PyPI websites about each name, and sends them nothing else. Names under a private npm
scope, local folders and git addresses are not looked up. Python 3.9 or newer. Nothing to install.
"""
import json
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from pathlib import Path

SKIP = {"node_modules", ".git", ".venv", "venv", "dist", "build", ".next", "vendor"}
KNOWN = {
    "npm": "react react-dom next express lodash axios typescript vite webpack eslint prettier chalk commander zod prisma tailwindcss vue svelte jest vitest mongoose dotenv cors openai langchain playwright puppeteer cheerio socket.io redis pg mysql2 stripe moment dayjs uuid nanoid bcrypt jsonwebtoken passport nodemailer sharp three framer-motion electron".split(),
    "pypi": "requests numpy pandas flask django fastapi pydantic openai anthropic langchain transformers torch tensorflow scikit-learn matplotlib scipy pillow beautifulsoup4 selenium playwright pytest black sqlalchemy celery redis boto3 uvicorn httpx aiohttp jinja2 click rich typer streamlit gradio tiktoken chromadb python-dotenv opencv-python psycopg psycopg2 pymongo cryptography".split(),
}


def ask(address):
    """The page as JSON, None when it doesn't exist, or "?" when it could not be read."""
    for attempt in range(3):
        try:
            with urllib.request.urlopen(urllib.request.Request(address, headers={"Accept": "application/json"}), timeout=20) as answer:
                return json.load(answer)
        except urllib.error.HTTPError as error:
            if error.code == 404:
                return None
            if error.code != 429:
                return "?"
            time.sleep(2 + attempt * 3)
        except (OSError, ValueError):
            time.sleep(1)
    return "?"


def one_away(name, other):
    """True when one letter was added, dropped, changed or swapped."""
    if name == other or abs(len(name) - len(other)) > 1 or len(other) < 5:
        return False
    if len(name) == len(other):
        wrong = [place for place in range(len(name)) if name[place] != other[place]]
        return len(wrong) == 1 or (len(wrong) == 2 and wrong[1] == wrong[0] + 1 and name[wrong[0]] == other[wrong[1]] and name[wrong[1]] == other[wrong[0]])
    small, big = sorted((name, other), key=len)
    return any(big[:place] + big[place + 1:] == small for place in range(len(big)))


def days_since(text):
    try:
        return (datetime.now(timezone.utc) - datetime.fromisoformat(text.replace("Z", "+00:00"))).days
    except (AttributeError, ValueError):
        return None


def downloads(names):
    """npm downloads last week. Plain names go in one request, names with a scope one by one."""
    plain, counts = [name for name in names if not name.startswith("@")], {}
    for start in range(0, len(plain), 100):
        part = plain[start:start + 100]
        found = ask("https://api.npmjs.org/downloads/point/last-week/" + ",".join(part))
        if isinstance(found, dict):
            rows = {part[0]: found} if len(part) == 1 else found
            counts.update({name: row["downloads"] for name, row in rows.items() if isinstance(row, dict) and "downloads" in row})
    return counts


def look_up(item, counts):
    kind, name = item
    near = next((other for other in KNOWN[kind] if name.lower() not in KNOWN[kind] and one_away(name.lower(), other)), None)
    notes, first = [], None
    if kind == "npm":
        info = ask(f"https://registry.npmjs.org/{urllib.parse.quote(name, safe='@')}/latest")
        if not isinstance(info, dict):
            return kind, name, info, near, notes, ""
        week = counts.get(name)
        if week is None and name.startswith("@"):
            found = ask("https://api.npmjs.org/downloads/point/last-week/" + name)
            week = found.get("downloads") if isinstance(found, dict) else None
        quiet = week is None or week < 5000
        if quiet:
            # The full record is large, so it is only read for packages few people use.
            whole = ask("https://registry.npmjs.org/" + urllib.parse.quote(name, safe="@"))
            first = (whole.get("time") or {}).get("created") if isinstance(whole, dict) else None
        if week is not None and week < 500:
            notes.append(f"only {week:,} downloads last week")
        script = next((step for step in ("preinstall", "install", "postinstall") if (info.get("scripts") or {}).get(step)), None)
        if quiet and script:
            notes.append(f"runs a script when installed ({script})")
        if info.get("deprecated"):
            notes.append("its makers say not to use it: " + " ".join(str(info["deprecated"]).split())[:110])
        small, about = week is None or week < 100_000, f"{week:,} downloads last week" if week is not None else "npm gave no download count"
    else:
        info = ask(f"https://pypi.org/pypi/{urllib.parse.quote(name)}/json")
        if not isinstance(info, dict):
            return kind, name, info, near, notes, ""
        files = [entries for entries in (info.get("releases") or {}).values() if entries]
        first = min((entry["upload_time_iso_8601"] for entries in files for entry in entries if entry.get("upload_time_iso_8601")), default=None)
        if len(files) <= 1:
            notes.append(f"{len(files)} release")
        small, about = len(files) < 10, f"{len(files)} releases"
    if near and small:
        notes.insert(0, f"one letter away from {near}, which is far better known ({about} for {name})")
    age = days_since(first)
    if age is not None and age < 90:
        notes.append(f"first published {age} days ago")
    return kind, name, True, near, notes, about


def from_project(root):
    wanted, skipped = {}, []
    scopes = set()
    for path in (root / ".npmrc", Path.home() / ".npmrc"):
        if path.is_file():
            # Only the names of private scopes. The rest of this file can hold tokens, so it is not kept.
            scopes |= set(re.findall(r"^(@[\w-]+):registry", path.read_text(encoding="utf-8", errors="ignore"), re.M))
    for path in sorted(root.rglob("*")):
        if SKIP & set(path.relative_to(root).parts) or not path.is_file():
            continue
        where = path.relative_to(root).as_posix()
        if path.name == "package.json":
            try:
                data = json.loads(path.read_text(encoding="utf-8-sig"))
            except ValueError:
                continue
            for group in ("dependencies", "devDependencies", "optionalDependencies"):
                for name, version in (data.get(group) or {}).items():
                    version = str(version)
                    if name.split("/")[0] in scopes or re.match(r"(workspace|file|link|portal|git|github|https?|catalog):|git[@+]|[\w-]+/[\w.-]+(#|$)", version):
                        skipped.append(name)
                        continue
                    real = re.match(r"npm:(@?[^@]+)", version)
                    wanted.setdefault(("npm", real[1] if real else name), where)
        elif re.fullmatch(r"requirements[\w.-]*\.txt", path.name):
            for line in path.read_text(encoding="utf-8-sig", errors="ignore").splitlines():
                match = re.match(r"\s*([A-Za-z0-9][\w.-]*)\s*(\[[^\]]*\])?\s*([=<>~!;@#].*)?$", line)
                if match and "@" not in (match[3] or "")[:1]:
                    wanted.setdefault(("pypi", match[1]), where)
        elif path.name == "pyproject.toml":
            try:
                import tomllib
                data = tomllib.loads(path.read_text(encoding="utf-8-sig"))
            except (ImportError, ValueError):
                skipped.append(where + " (needs Python 3.11 to read)")
                continue
            project = data.get("project") or {}
            entries = list(project.get("dependencies") or []) + [entry for group in (project.get("optional-dependencies") or {}).values() for entry in group]
            entries += [entry for group in (data.get("dependency-groups") or {}).values() for entry in group if isinstance(entry, str)]
            entries += [name for name, value in ((data.get("tool") or {}).get("poetry") or {}).get("dependencies", {}).items() if name != "python" and isinstance(value, str)]
            local = ((data.get("tool") or {}).get("uv") or {}).get("sources") or {}
            for entry in entries:
                match = re.match(r"\s*([A-Za-z0-9][\w.-]*)", entry)
                if match and " @ " not in entry and match[1] not in local and match[1].lower() != str(project.get("name")).lower():
                    wanted.setdefault(("pypi", match[1]), where)
    return wanted, skipped


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    given, skipped = sys.argv[1:], []
    named = bool(given) and all(re.match(r"(npm|pypi):.", name) for name in given)
    if named:
        wanted = {tuple(name.split(":", 1)): "" for name in given}
    else:
        root = Path(given[0] if given else ".").resolve()
        if not root.is_dir():
            sys.exit(f"PROBLEM  {root} is not a folder. To check one name, write npm:name or pypi:name")
        wanted, skipped = from_project(root)
    if not wanted:
        sys.exit("No npm or Python packages are listed here.")
    counts = downloads([name for kind, name in wanted if kind == "npm"])
    with ThreadPoolExecutor(8) as pool:
        results = list(pool.map(lambda item: look_up(item, counts), wanted))

    groups = {"DOES NOT EXIST": [], "CHECK BEFORE YOU TRUST IT": [], "COULD NOT CHECK": []}
    for kind, name, info, near, notes, about in results:
        where = f"  in {wanted[(kind, name)]}" if wanted[(kind, name)] else ""
        if info is None:
            groups["DOES NOT EXIST"].append(f"{name} ({kind}){where}" + (f". Did it mean {near}?" if near else ""))
        elif info == "?":
            groups["COULD NOT CHECK"].append(f"{name} ({kind}){where}")
        elif notes:
            groups["CHECK BEFORE YOU TRUST IT"].append(f"{name} ({kind}){where}: {'; '.join(notes)}")
    good = [result for result in results if result[2] is True and not result[4]]
    print(f"{len(results)} package{'s' * (len(results) != 1)} checked. No warning signs in {len(good)}.")
    for title, rows in groups.items():
        if rows:
            print(f"\n{title} ({len(rows)})")
            for row in rows:
                print("  " + row)
    if named:
        for kind, name, _, _, _, about in good:
            print(f"  {name} ({kind}) {about}")
    if skipped:
        print(f"\nNOT LOOKED UP ({len(skipped)}): {', '.join(skipped[:20])}")


if __name__ == "__main__":
    main()
