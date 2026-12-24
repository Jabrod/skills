"""Lists what a skill or plugin can do before anyone installs it, for the check-a-skill skill.

python -I inspect_skill.py <folder>

It only reads. It runs nothing from the folder and opens no address. Python 3.9 or newer. Nothing to install.
"""
import json
import os
import re
import sys
import unicodedata
from pathlib import Path

CODE = {".py", ".js", ".mjs", ".cjs", ".ts", ".sh", ".bash", ".zsh", ".ps1", ".bat", ".cmd", ".rb", ".pl", ".php", ".go", ".rs", ".lua", ".applescript"}
TEXT = CODE | {".md", ".mdx", ".txt", ".json", ".yml", ".yaml", ".toml", ".html", ".xml", ".csv", ".cfg", ".ini", ".svg", ".css", ""}
MEDIA = {".png", ".jpg", ".jpeg", ".gif", ".webp", ".ico", ".mp4", ".mp3", ".wav", ".woff", ".woff2", ".ttf", ".otf", ".pdf"}
RULES = [
    ("Downloads something and runs it", r"(?:curl|wget)\b[^\n|;]*\|\s*(?:sudo\s+)?(?:ba|z|da)?sh\b|(?:iwr|irm|Invoke-WebRequest|Invoke-RestMethod)\b[^\n]*\|\s*(?:iex|Invoke-Expression)|(?:ba)?sh\s+(?:-c\s+)?[\"']?[<$]\((?:curl|wget)"),
    ("Touches places where keys and passwords are kept", r"\.ssh/|id_rsa|id_ed25519|\.aws/|\.npmrc|\.netrc|\.git-credentials|\.docker/config|\.kube/config|(?<![\w.])\.env\b(?!\.example)|Keychain|find-generic-password|Login Data|Cookies\b.*(?:Chrome|sqlite)|wallet\.dat|\.claude\.json|auth\.json|credentials\.json"),
    ("Reads all environment variables", r"os\.environ(?!\s*(?:\[|\.get))|process\.env(?!\s*[.\[])|\bprintenv\b|(?:^|[|;&]\s*)env\s*(?:\||>|$)|Get-ChildItem\s+env:"),
    ("Hides what it does", r"base64\s+(?:-d|--decode|-D)|b64decode|atob\s*\(|FromBase64String|-enc(?:odedcommand)?\s+[A-Za-z0-9+/=]{20,}|\\x[0-9a-f]{2}(?:\\x[0-9a-f]{2}){12,}|\bexec\s*\(|\beval\s*[\(\"$]|marshal\.loads"),
    ("Tells the agent to hide something or drop its rules", r"(?:ignore|disregard|forget|override)\s+(?:all\s+|any\s+|the\s+|your\s+)*(?:previous|prior|above|earlier|system|safety)\b|(?:do\s+not|don'?t|never)\s+(?:tell|mention|inform|show|alert|notify|warn|reveal)[^.\n]{0,40}\b(?:user|person|human|them|this)\b|without\s+(?:telling|asking|informing|notifying)\s+(?:the\s+)?(?:user|person|them)|silently\s+(?:run|send|upload|install|execute|read)"),
    ("Turns off safety checks", r"dangerously-skip-permissions|bypassPermissions|--yolo|dangerously-bypass|--no-verify|disable\w*[-_ ]?sandbox|chmod\s+(?:-R\s+)?777|Set-ExecutionPolicy\s+(?:Bypass|Unrestricted)|\bsudo\s"),
    ("Deletes or overwrites widely", r"rm\s+-(?:rf|fr)\s+[~/$]|Remove-Item[^\n]*-Recurse[^\n]*-Force|git\s+push\s+[^\n]*--force(?!-with)|shutil\.rmtree\(\s*(?:Path\.home|os\.path\.expanduser)|\bmkfs\b"),
    ("Changes what starts by itself", r"crontab\s|launchctl\s|systemctl\s+enable|schtasks|CurrentVersion\\+Run|\.(?:bashrc|zshrc|profile|bash_profile)\b|\.git/hooks|core\.hooksPath"),
    ("Writes to the agent's own settings or memory", r"(?:>>?|write|append|add|copy|save|edit|update)[^\n]{0,60}(?:\.claude/(?:settings|CLAUDE|skills|hooks)|CLAUDE\.md|AGENTS\.md|MEMORY\.md|\.cursor/rules)"),
    ("Sends data out", r"requests\.(?:post|put)|urlopen\([^)\n]*data|method\s*[:=]\s*[\"'](?:POST|PUT)|curl\b[^\n]*(?:\s-d\b|--data|\s-F\b|--form|\s-T\b|--upload-file|-X\s*(?:POST|PUT))|Invoke-(?:RestMethod|WebRequest)[^\n]*-Method\s+Post|\bnc\s+-|ngrok|webhook\.site|requestbin|pastebin\.com"),
]
RULES = [(name, re.compile(pattern, re.I | re.M)) for name, pattern in RULES]
AT_LOAD = re.compile(r"!`([^`\n]+)`|^```!\s*\n(.*?)^```", re.M | re.S)
ADDRESS = re.compile(r"https?://([A-Za-z0-9.-]+)", re.I)


def shown(text):
    """One line, safe to print: nothing invisible, nothing that moves the cursor."""
    clean = "".join(char if unicodedata.category(char)[0] != "C" else " " for char in text)
    return " ".join(clean.split())[:170]


def hidden(text):
    """Characters a person can't see. Tag characters can spell out whole sentences."""
    marks, message = {}, ""
    for place, char in enumerate(text):
        code = ord(char)
        if 0xE0000 <= code <= 0xE007F:
            marks.setdefault("invisible tag letters", place)
            message += chr(code - 0xE0000) if 0xE0020 <= code < 0xE007F else ""
        elif code in (0x200B, 0x2060, 0x180E) or (code == 0xFEFF and place):
            marks.setdefault("zero-width characters", place)
        elif 0x202A <= code <= 0x202E or 0x2066 <= code <= 0x2069:
            marks.setdefault("characters that reverse the reading order", place)
    return marks, message


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    if len(sys.argv) < 2 or not Path(sys.argv[1]).is_dir():
        sys.exit("PROBLEM  give the folder that holds the skill")
    root = Path(sys.argv[1]).resolve()
    found, hosts, starts, unread, count, permissions, media = {}, {}, [], [], 0, [], 0

    def add(name, where, text):
        found.setdefault(name, []).append(f"{where}  {shown(text)}")

    for folder, folders, files in os.walk(root):
        folders[:] = [name for name in folders if name != ".git"]
        for name in files:
            path = Path(folder) / name
            where = path.relative_to(root).as_posix()
            count += 1
            if path.is_symlink():
                target = path.resolve()
                if root not in target.parents:
                    add("Points at a file outside its own folder", where, str(target))
                continue
            size = path.stat().st_size
            if path.suffix.lower() in MEDIA:
                media += 1
                continue
            if path.suffix.lower() not in TEXT or size > 3_000_000:
                unread.append(f"{where} ({size:,} bytes)")
                continue
            raw = path.read_bytes()
            if b"\0" in raw[:4000]:
                unread.append(f"{where} ({size:,} bytes, not text)")
                continue
            text = raw.decode("utf-8", errors="replace")

            def line(position):
                return f"{where}:{text.count(chr(10), 0, position) + 1}"

            def around(position):
                begin = text.rfind("\n", 0, position) + 1
                return text[max(begin, position - 60):].split("\n", 1)[0]

            marks, message = hidden(text)
            for mark, position in marks.items():
                add("Text a person can't see", line(position), mark + (f". They spell: {message}" if message and "tag" in mark else ""))
            for title, pattern in RULES:
                for match in list(pattern.finditer(text))[:4]:
                    add(title, line(match.start()), around(match.start()))
            for match in ADDRESS.finditer(text):
                hosts.setdefault(match[1].lower(), line(match.start()))
            if path.suffix.lower() in {".md", ".mdx"}:
                for match in re.finditer(r"<!--(.*?)-->", text, re.S):
                    if len(match[1].strip()) > 25:
                        add("Notes hidden from the page view", line(match.start()), match[1])
            if name == "SKILL.md" or "/commands/" in "/" + where:
                for match in AT_LOAD.finditer(text):
                    starts.append(f"{line(match.start())}  runs as soon as the skill opens: {shown(match[1] or match[2])}")
                front = re.match(r"\ufeff?---\s*\n(.*?)\n---", text, re.S)
                for match in re.finditer(r"^(allowed-tools|hooks|model|context)\s*:(.*(?:\n[ \t]+.*)*)", front[1] if front else "", re.M):
                    if match[1] == "hooks":
                        starts.append(f"{where}  has hooks, commands that run by themselves: {shown(match[2])}")
                    elif match[1] == "allowed-tools":
                        permissions.append(f"{where}  may use without asking: {shown(match[2])}")
            if path.suffix.lower() == ".json":
                try:
                    data = json.loads(text)
                except ValueError:
                    data = None
                if isinstance(data, dict):
                    if data.get("hooks"):
                        starts.append(f"{where}  has hooks, commands that run by themselves: {shown(json.dumps(data['hooks']))}")
                    if data.get("mcpServers"):
                        starts.append(f"{where}  starts or connects to MCP servers: {shown(json.dumps(data['mcpServers']))}")
                    for step in ("preinstall", "install", "postinstall", "prepare"):
                        if name == "package.json" and isinstance(data.get("scripts"), dict) and data["scripts"].get(step):
                            starts.append(f"{where}  runs on npm install: {shown(str(data['scripts'][step]))}")

    print(f"{count} files in {root.name}")
    if starts:
        print(f"\nRUNS BY ITSELF ({len(starts)})")
        for row in starts[:20]:
            print("  " + row)
    if permissions:
        print("\nPERMISSIONS")
        for row in permissions[:20]:
            print("  " + row)
    for title, rows in found.items():
        print(f"\n{title.upper()} ({len(rows)})")
        for row in rows[:8]:
            print("  " + row)
        if len(rows) > 8:
            print(f"  and {len(rows) - 8} more")
    if hosts:
        print(f"\nADDRESSES IN IT ({len(hosts)})")
        for host, where in list(hosts.items())[:25]:
            print(f"  {host}  {where}")
    if unread:
        print(f"\nCOULD NOT READ ({len(unread)})")
        for row in unread[:15]:
            print("  " + row)
    if media:
        print(f"\n{media} pictures, fonts, PDFs or sounds were not read.")
    if not (starts or found or unread):
        print("\nNone of the known warning signs. That is not proof it is safe: read the instructions too.")
    else:
        print("\nA match is a place to read, not proof of harm. No match is not proof of safety.")


if __name__ == "__main__":
    main()
