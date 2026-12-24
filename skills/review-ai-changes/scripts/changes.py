"""Lists what a change did that is easy to miss, for the review-ai-changes skill.

python changes.py [--base HEAD] [project folder]

It only reads, with git. Python 3.9 or newer. Nothing to install. Nothing leaves this computer.
"""
import argparse
import json
import re
import subprocess
import sys
from pathlib import Path

TEST = re.compile(r"(^|/)(tests?|__tests__|specs?|e2e)/|(^|/)test_[^/]+\.py$|[._-](test|spec)s?\.[a-z]+$|_test\.(go|py|rb)$", re.I)
PROSE = re.compile(r"\.(md|mdx|txt|lock|svg|csv|snap|map)$|(^|/)(package-lock\.json|pnpm-lock\.yaml|yarn\.lock|poetry\.lock|uv\.lock|Cargo\.lock)$", re.I)
SETTINGS = re.compile(r"(^|/)(\.github/workflows/|Dockerfile|docker-compose|tsconfig[^/]*\.json$|\.eslintrc|eslint\.config|vercel\.json$|next\.config|middleware\.|proxy\.|.*\.sql$|.*\.tf$|\.env\.example$|\.gitignore$|CLAUDE\.md$|AGENTS\.md$)", re.I)
ONE_TEST = re.compile(r"^\s*(?:(?:it|test)(?:\.\w+)*\s*\(|(?:async\s+)?def\s+test_|func\s+Test\w|#\[test\]|@Test\b)")
ADDED = [
    ("Tests switched off", re.compile(r"\b(?:it|test|describe)\.(?:skip|todo|only)\b|\bx(?:it|describe|test)\s*\(|(?:pytest\.mark|unittest)\.(?:skip|xfail|expectedFailure)|pytest\.skip\(|t\.Skip\(|#\[ignore\]|@Disabled|@Ignore")),
    ("Errors hidden", re.compile(r"catch\s*(?:\([^)]*\))?\s*\{\s*(?://[^\n]*)?\}|\.catch\(\s*\(?\w*\)?\s*=>\s*(?:\{\s*\}|null|undefined)\s*\)|except[^\n:]*:\s*pass\b|\|\|\s*true\s*$")),
    ("Checks silenced", re.compile(r"@ts-ignore|@ts-nocheck|@ts-expect-error|eslint-disable|#\s*type:\s*ignore|#\s*noqa|\bas any\b|\bas unknown as\b|--no-verify|nolint|\"strict\"\s*:\s*false|ignoreBuildErrors|ignoreDuringBuilds")),
    ("Not finished", re.compile(r"\bTODO\b|\bFIXME\b|\bHACK\b|not (?:yet )?implemented|NotImplementedError|in a real (?:app|application|implementation)|for now\b|placeholder(?!\s*[=:])|lorem ipsum|rest of (?:the )?(?:code|file)|existing code", re.I)),
    ("Made-up data in the app", re.compile(r"\b(?:mock|fake|dummy|sample)(?:Data|_data|Users?|Response|Results?)\b|john\.?doe|Jane Doe|foo@bar", re.I)),
]
GUARD = re.compile(r"\b(?:raise|throw)\b|\bassert\b|getUser|getSession|requireAuth|requireUser|\bauthoriz|\bauthenticat|permission|isAdmin|\bvalidat|\bsanitiz|\bescape\w*\(|rate_?limit|verify\w*\(|csrf|\.safeParse|\bzod\b", re.I)


def git(root, *args):
    done = subprocess.run(["git", "-C", str(root), *args], capture_output=True)
    if done.returncode:
        sys.exit("PROBLEM  " + (done.stderr.decode("utf-8", "replace").strip() or "git failed"))
    return done.stdout.decode("utf-8", "replace")


def packages(text, name):
    if name.endswith("package.json"):
        try:
            data = json.loads(text or "{}")
        except ValueError:
            return {}
        return {key: str(value) for group in ("dependencies", "devDependencies") for key, value in (data.get(group) or {}).items()}
    return {match[1].lower(): (match[2] or "").strip() for match in re.finditer(r"^\s*([A-Za-z0-9][\w.-]*)(?:\[[^\]]*\])?\s*([=<>~!][^#\n;]*)?", text or "", re.M)}


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    options = argparse.ArgumentParser()
    options.add_argument("folder", nargs="?", default=".")
    options.add_argument("--base", default="HEAD", help="compare with this version")
    given = options.parse_args()
    root = Path(git(given.folder, "rev-parse", "--show-toplevel").strip())
    git(root, "rev-parse", "--verify", given.base + "^{commit}")
    diff = git(root, "-c", "core.quotepath=off", "diff", "--no-color", "--no-ext-diff", "--no-renames", "--unified=0", given.base)
    new = [name for name in git(root, "ls-files", "-o", "--exclude-standard", "-z").split("\0") if name]

    files, name = {}, None
    for line in diff.splitlines():
        if line.startswith("diff --git "):
            name = line.split(" b/", 1)[-1]
            files[name] = {"kind": "changed", "plus": [], "minus": []}
            header = True
        elif name and line.startswith("deleted file"):
            files[name]["kind"] = "deleted"
        elif name and line.startswith("new file"):
            files[name]["kind"] = "new"
        elif name and line.startswith("@@"):
            header = False
            found = re.match(r"@@ -(\d+)(?:,\d+)? \+(\d+)", line)
            old, now = int(found[1]), int(found[2])
        elif name and not header and line.startswith("+"):
            files[name]["plus"].append((now, line[1:]))
            now += 1
        elif name and not header and line.startswith("-"):
            files[name]["minus"].append((old, line[1:]))
            old += 1
    for name in new:
        path = root / name
        if path.is_file() and not path.is_symlink() and path.stat().st_size < 1_000_000:
            data = path.read_bytes()
            text = "" if b"\0" in data[:4000] else data.decode("utf-8", "replace")
            files[name] = {"kind": "new", "plus": list(enumerate(text.splitlines(), 1)), "minus": []}
    if not files:
        sys.exit(f"Nothing changed since {given.base}. If the work is committed, pass --base with the version before it.")

    print(f"CHANGED SINCE {given.base}: {len(files)} files")
    for name, item in sorted(files.items(), key=lambda pair: -len(pair[1]["plus"]) - len(pair[1]["minus"])):
        print(f"  {item['kind']:8} +{len(item['plus']):<5} -{len(item['minus']):<5} {name}")

    rows = {}
    def add(title, name, number, text):
        rows.setdefault(title, []).append(f"{name}:{number}  {' '.join(text.split())[:140]}")

    for name, item in files.items():
        if re.search(r"(^|/)(package\.json|requirements[^/]*\.txt)$", name) and item["kind"] != "deleted":
            before = "" if item["kind"] == "new" else git(root, "show", f"{given.base}:{name}")
            old_set, new_set = packages(before, name), packages((root / name).read_text(encoding="utf-8", errors="replace"), name)
            for package in new_set:
                if package not in old_set:
                    rows.setdefault("Packages added", []).append(f"{name}  {package} {new_set[package]}".rstrip())
        if PROSE.search(name):
            continue
        is_test = bool(TEST.search(name))
        block = "\n".join(text for _, text in item["plus"])
        for title, pattern in ADDED:
            if is_test and title in ("Made-up data in the app", "Not finished"):
                continue
            for number, text in item["plus"]:
                if pattern.search(text):
                    add(title, name, number, text)
        for match in re.finditer(r"except[^\n:]*:[ \t]*\n\s*pass\b|catch\s*(?:\([^)]*\))?\s*\{\s*\n\s*\}", block):
            number = item["plus"][block.count("\n", 0, match.start())][0]
            add("Errors hidden", name, number, match.group(0))
        if is_test:
            gone = sum(1 for _, text in item["minus"] if ONE_TEST.search(text)) - sum(1 for _, text in item["plus"] if ONE_TEST.search(text))
            if gone > 0:
                rows.setdefault("Tests removed", []).append(f"{name}  {gone} fewer than before")
        else:
            kept = {" ".join(text.split()) for _, text in item["plus"]}
            for number, text in item["minus"]:
                if GUARD.search(text) and " ".join(text.split()) not in kept and not re.match(r"\s*(//|#|\*)", text):
                    add("Protection taken out (line number before the change)", name, number, text)
        if SETTINGS.search(name):
            rows.setdefault("Settings that affect more than this feature", []).append(f"{name}  {item['kind']}")

    for title, found in rows.items():
        found = list(dict.fromkeys(found))
        print(f"\n{title.upper()} ({len(found)})")
        for row in found[:15]:
            print("  " + row)
        if len(found) > 15:
            print(f"  and {len(found) - 15} more")
    if not rows:
        print("\nNone of the usual warning signs. Still compare every changed file with what was asked.")


if __name__ == "__main__":
    main()
