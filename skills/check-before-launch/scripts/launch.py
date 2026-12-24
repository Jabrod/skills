"""Looks for the mistakes that leak an app's data or money, for the check-before-launch skill.

python launch.py [project folder]

Python 3.9 or newer. Nothing to install. Nothing leaves this computer. It never opens .env files,
and never prints a key it finds.
"""
import base64
import json
import os
import re
import subprocess
import sys
from pathlib import Path

SKIP = {"node_modules", ".git", ".venv", "venv", "__pycache__", "vendor", "coverage", ".turbo", "target", ".pytest_cache"}
# The first group always reaches the browser. The second usually does.
PUBLIC = (".next/static", "public", "out")
BUILT = ("dist", "build", ".output/public", ".svelte-kit/output/client", "storybook-static")
TEXT = {".js", ".mjs", ".cjs", ".jsx", ".ts", ".tsx", ".vue", ".svelte", ".astro", ".py", ".rb", ".go", ".php", ".java", ".kt", ".swift", ".dart", ".rs",
        ".cs", ".json", ".yml", ".yaml", ".toml", ".ini", ".cfg", ".conf", ".sh", ".ps1", ".sql", ".html", ".md", ".mdx", ".txt", ".ipynb", ".tf", ".rules", ".xml", ".properties", ".map"}
KEYS = [
    ("Anthropic key", r"sk-ant-[\w-]{20,}"),
    ("OpenAI key", r"sk-(?:proj|svcacct|admin)-[\w-]{20,}|\bsk-[A-Za-z0-9]{40,}"),
    ("Stripe live key", r"\b[sr]k_live_[A-Za-z0-9]{16,}"),
    ("webhook secret", r"\bwhsec_[A-Za-z0-9+/=]{20,}"),
    ("Supabase secret key", r"\bsb_secret_[\w-]{16,}"),
    ("AWS key", r"\b(?:AKIA|ASIA)[A-Z0-9]{16}\b"),
    ("GitHub token", r"\bgh[pousr]_[A-Za-z0-9]{30,}|\bgithub_pat_\w{40,}"),
    ("Slack token", r"\bxox[abprs]-[A-Za-z0-9-]{20,}"),
    ("Hugging Face token", r"\bhf_[A-Za-z0-9]{30,}"),
    ("Groq key", r"\bgsk_[A-Za-z0-9]{30,}"),
    ("xAI key", r"\bxai-[A-Za-z0-9]{40,}"),
    ("private key", r"-----BEGIN (?:RSA |EC |OPENSSH |DSA )?PRIVATE KEY-----[\s\\nr]+[A-Za-z0-9+/]{20,}"),
    ("database address with its password", r"\b(?:postgres(?:ql)?|mysql|mongodb(?:\+srv)?|redis)://[^\s:/@\"'`]+:[^\s@\"'`${}<>]{6,}@[^\s\"'`]+"),
]
KEYS = [(name, re.compile(pattern)) for name, pattern in KEYS]
JWT = re.compile(r"\beyJ[\w-]{10,}\.(eyJ[\w-]{10,})\.[\w-]{10,}")
FAKE = re.compile(r"example|your[-_]?|xxxx|\.\.\.|placeholder|changeme|user:pass|localhost|127\.0\.0\.1|dummy|redacted", re.I)
# A secret given a name that puts it in the browser.
EXPOSED = re.compile(r"\b(?:NEXT_PUBLIC|VITE|EXPO_PUBLIC|REACT_APP|PUBLIC|NUXT_PUBLIC|GATSBY)_\w*(?:SECRET|SERVICE_ROLE|PRIVATE_KEY|PASSWORD|OPENAI|ANTHROPIC|DATABASE_URL)\w*")

AI_CALL = re.compile(r"\b(?:generateText|streamText|generateObject|streamObject|chat\.completions|responses\.create|messages\.(?:create|stream)|generate_content|generateContent|litellm|replicate\.run|fal\.(?:run|subscribe))\b")
AUTH = re.compile(r"\b\w*User\s*\(\s*\)|\bowned\(|signed[-_ ]?(?:in|out)\b|\b40[13]\b|getUser|currentUser|current_user|getSession|getServerSession|\bsession\b|\bauth\b|\bauth\(|authoriz|authenticat|requireUser|requireAuth|withAuth|verify\w*\(|signature|constructEvent|\bjwt\b|x-api-key|CRON_SECRET|Depends\(", re.I)
LIMIT = re.compile(r"rate[-_ ]?limit|limiter|throttle|quota|turnstile|captcha|too many requests|\b429\b", re.I)
WRITES = re.compile(r"export\s+(?:async\s+)?(?:function|const)\s+(?:POST|PUT|PATCH|DELETE)\b|req(?:uest)?\.method|\b(?:app|router|api|server)\.(?:post|put|patch|delete)\s*\(", re.I)

fix, look, fine = [], [], []


def git(root, *args):
    try:
        done = subprocess.run(["git", "-C", str(root), *args], capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=40)
        return done.stdout if done.returncode == 0 else None
    except (OSError, subprocess.TimeoutExpired):
        return None


def walk(top):
    for folder, folders, files in os.walk(top):
        folders[:] = [name for name in folders if name not in SKIP]
        for name in files:
            yield Path(folder) / name


def is_env(path):
    name = path.name.lower()
    return (name == ".env" or name.startswith(".env.")) and not re.search(r"example|sample|template|dist$", name)


def read(path, limit=6_000_000):
    try:
        if path.is_symlink() or path.stat().st_size > limit:
            return ""
        return path.read_text(encoding="utf-8", errors="ignore")
    except OSError:
        return ""


def line_of(text, position):
    return text.count("\n", 0, position) + 1


def secrets_in(text):
    for name, pattern in KEYS:
        for match in pattern.finditer(text):
            if not FAKE.search(match.group(0)) and len(set(match.group(0))) > 9:
                yield name, match.start()
    for match in JWT.finditer(text):
        try:
            part = match.group(1)
            role = json.loads(base64.urlsafe_b64decode(part + "=" * (-len(part) % 4))).get("role")
        except (ValueError, AttributeError):
            continue
        if role == "service_role":
            yield "Supabase service_role key, which skips every rule on your tables", match.start()


def check_keys(root, source):
    found, built = set(), 0
    for path in source:
        if path.suffix.lower() not in TEXT and path.suffix:
            continue
        text = read(path)
        where = path.relative_to(root).as_posix()
        for name, position in secrets_in(text):
            if (where, name) not in found:
                found.add((where, name))
                fix.append(f"{where}:{line_of(text, position)}  {name} written in the code. Make a new key, turn the old one off, then keep the new one in an environment variable.")
        for match in EXPOSED.finditer(text):
            if (where, match.group(0)) not in found:
                found.add((where, match.group(0)))
                fix.append(f"{where}:{line_of(text, match.start())}  {match.group(0)} looks like a secret, and that name sends it to the browser. Rename it and use it only on the server.")
    for group, sure in ((PUBLIC, True), (BUILT, False)):
        for folder in group:
            top = root / folder
            if not top.is_dir():
                continue
            for path in walk(top):
                if path.suffix.lower() not in TEXT or is_env(path):
                    continue
                built += 1
                where = path.relative_to(root).as_posix()
                for name, _ in secrets_in(read(path)):
                    if (where, name) not in found:
                        found.add((where, name))
                        note = "Anyone who opens your site can copy it." if sure else "If this folder goes to the browser, anyone can copy it."
                        fix.append(f"{where}  {name} in the built files. {note} Turn the key off now.")
    if not found:
        fine.append(f"No keys found in {len(source)} source files" + (f" and {built} built files." if built else ". There is no build yet, so build it and run this again."))


def check_env(root, source, tracked):
    if tracked is None:
        look.append("This folder is not a git repository, so what would be published could not be checked.")
        return
    bad = False
    for path in source:
        if is_env(path):
            bad = True
            where = path.relative_to(root).as_posix()
            if where in tracked:
                fix.append(f"{where}  is saved in git, so everyone with the code has your keys. Make new keys, then run: git rm --cached {where}")
            else:
                fix.append(f"{where}  is not in .gitignore. The next commit could include it.")
    past = git(root, "log", "--all", "--diff-filter=A", "--name-only", "--format=") or ""
    for name in sorted({line.strip() for line in past.splitlines() if line.strip()}):
        if is_env(Path(name)) and name not in tracked:
            bad = True
            fix.append(f"{name}  was saved in git before, and is still in the history. Make new keys for everything it held.")
    if not bad:
        fine.append("No .env file in git, now or in its history.")


def table(name):
    parts = name.replace('"', "").lower().split(".")
    return parts[-1] if len(parts) == 1 or parts[-2] == "public" else None


def check_supabase(root, source):
    package = read(root / "package.json") + read(root / "requirements.txt") + read(root / "pyproject.toml")
    if "supabase" not in package and not (root / "supabase").is_dir():
        return
    made, locked = {}, set()
    for path in sorted(item for item in source if item.suffix.lower() == ".sql"):
        raw = read(path)
        sql = re.sub(r"--[^\n]*", lambda match: " " * len(match.group(0)), raw)
        where = path.relative_to(root).as_posix()
        steps = re.finditer(r"create\s+table\s+(?:if\s+not\s+exists\s+)?(?P<made>[\w.\"]+)|drop\s+table\s+(?:if\s+exists\s+)?(?P<gone>[\w.\"]+)|"
                            r"alter\s+table\s+(?:if\s+exists\s+)?(?:only\s+)?(?P<alter>[\w.\"]+)\s+(?P<how>enable|disable)\s+row\s+level\s+security", sql, re.I)
        for step in steps:
            name = table(step["made"] or step["gone"] or step["alter"])
            if not name:
                continue
            if step["made"]:
                made.setdefault(name, f"{where}:{line_of(sql, step.start())}")
            elif step["gone"]:
                made.pop(name, None)
                locked.discard(name)
            elif step["how"].lower() == "enable":
                locked.add(name)
            else:
                locked.discard(name)
        for policy in re.finditer(r"create\s+policy\s+(\"[^\"]+\"|\w+)\s+on\s+([\w.\"]+)([^;]*)", sql, re.I):
            rest = policy[3]
            if not re.search(r"(?:using|with\s+check)\s*\(\s*true\s*\)", rest, re.I) or re.search(r"\bto\s+service_role\b", rest, re.I):
                continue
            action = (re.search(r"\bfor\s+(select|insert|update|delete|all)\b", rest, re.I) or ["", "all"])[1].lower()
            who = "Anyone signed in" if re.search(r"\bto\s+authenticated\b", rest, re.I) else "Anyone"
            line = f"{where}:{line_of(sql, policy.start())}  policy {policy[1]} on {policy[2]}: "
            if action == "select":
                look.append(line + f"{who} can read every row. Fine for public content, not for people's data.")
            else:
                fix.append(line + f"{who} can {'read, change and delete' if action == 'all' else action} any row. Limit it to the row's owner.")
    open_tables = [name for name in made if name not in locked]
    for name in open_tables:
        fix.append(f"{made[name]}  table {name} has no row level security here. Anyone with your public key can read and change it, unless you turned it on in the dashboard.")
    if made and not open_tables:
        fine.append(f"Row level security is on for all {len(made)} tables in the SQL files.")
    if not made:
        look.append("This project uses Supabase but has no SQL files for its tables. Open the Security Advisor in the Supabase dashboard.")


def check_firebase(root, source):
    for path in source:
        if path.suffix.lower() != ".rules":
            continue
        text = re.sub(r"//[^\n]*", lambda match: " " * len(match.group(0)), read(path))
        for match in re.finditer(r"allow\s+([\w,\s]+?)\s*(?::\s*if\s+(true|request\.time\s*<[^;]*))?\s*;", text):
            where = f"{path.relative_to(root).as_posix()}:{line_of(text, match.start())}"
            can = " ".join(match[1].split())
            if match[2] and match[2].startswith("request.time"):
                fix.append(f"{where}  test rule: until that date, anyone can {can} everything.")
            elif re.search(r"write|create|update|delete", can):
                fix.append(f"{where}  anyone can {can}.")
            else:
                look.append(f"{where}  anyone can {can}. Fine for public content, not for people's data.")


def check_routes(root, source):
    gate = next((path.relative_to(root).as_posix() for path in source if path.stem in ("middleware", "proxy") and len(path.relative_to(root).parts) <= 2), None)
    seen = 0
    for path in source:
        where = path.relative_to(root).as_posix()
        if path.suffix.lower() not in {".ts", ".js", ".tsx", ".jsx", ".mjs", ".py"} or re.search(r"(^|/)(tests?|__tests__|examples?|e2e)/|\.(test|spec)\.", where):
            continue
        text = read(path)
        next_route = path.stem == "route" or "pages/api/" in where or "supabase/functions/" in where
        server = re.search(r"\b(?:app|router|api|server)\.(?:post|put|patch|delete)\s*\(", text)
        if not next_route and not server:
            continue
        seen += 1
        signed, limited = AUTH.search(text), LIMIT.search(text)
        if AI_CALL.search(text) and not (signed and limited):
            missing = " or ".join(word for word, there in (("sign-in check", signed), ("limit on how often", limited)) if not there)
            look.append(f"{where}  calls an AI model with no {missing} in this file. A stranger could run up your bill.")
        elif not signed and (server or WRITES.search(text)):
            look.append(f"{where}  changes something, with no sign-in check in this file.")
    if gate and seen:
        look.append(f"{gate}  runs before the pages. Read it first: it may already protect the addresses above.")


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    root = Path(sys.argv[1] if len(sys.argv) > 1 else ".").resolve()
    if not root.is_dir():
        sys.exit(f"PROBLEM  {root} is not a folder")
    listed = git(root, "ls-files", "-co", "--exclude-standard", "-z")
    if listed is None:
        source, tracked = [path for path in walk(root) if not path.relative_to(root).as_posix().startswith(PUBLIC + BUILT + (".next",))], None
    else:
        source = [root / name for name in listed.split("\0") if name and not SKIP & set(Path(name).parts)]
        source = [path for path in source if path.is_file()]
        tracked = set((git(root, "ls-files", "-z") or "").split("\0"))
    code = [path for path in source if not is_env(path)]
    check_keys(root, code)
    check_env(root, source, tracked)
    check_supabase(root, code)
    check_firebase(root, code)
    check_routes(root, code)

    for title, rows in (("FIX BEFORE LAUNCH", fix), ("READ THESE, THEN DECIDE", look), ("LOOKS FINE", fine)):
        if rows:
            print(f"\n{title} ({len(rows)})")
            for row in rows[:40]:
                print("  " + row)
            if len(rows) > 40:
                print(f"  and {len(rows) - 40} more")
    print("\nThis reads code. It can't see your dashboards, your host's settings or your live site.")


if __name__ == "__main__":
    main()
