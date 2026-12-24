"""Shows where the tokens go, for the cut-token-use skill.

python tokens.py [project folder]

It reads the instruction files and the saved sessions of Claude Code, and the instruction files of Codex.
It prints sizes, tool names and file paths, never what was said. Python 3.9 or newer. Nothing to install.
Nothing leaves this computer.
"""
import json
import os
import re
import sys
from collections import Counter
from pathlib import Path
from statistics import median

HOME = Path.home()
CLAUDE = Path(os.environ.get("CLAUDE_CONFIG_DIR") or HOME / ".claude")
CODEX = Path(os.environ.get("CODEX_HOME") or HOME / ".codex")
MOST_SESSIONS, MOST_BYTES = 12, 200_000_000


def about(characters):
    return round(characters / 4)


def number(value):
    return f"{round(value):,}"


def read(path):
    try:
        return path.read_text(encoding="utf-8", errors="ignore")
    except OSError:
        return ""


def load(path):
    try:
        data = json.loads(read(path) or "{}")
        return data if isinstance(data, dict) else {}
    except ValueError:
        return {}


def short(path):
    try:
        return "~/" + path.relative_to(HOME).as_posix()
    except ValueError:
        return path.as_posix()


def with_imports(path, seen, depth=0):
    """An instruction file and the files it pulls in with @path."""
    path = path.resolve()
    if path in seen or depth > 4 or not path.is_file():
        return
    text = read(path)
    seen[path] = text
    plain = re.sub(r"```.*?```|`[^`\n]*`", "", text, flags=re.S)
    for match in re.finditer(r"(?:^|\s)@([~\w./\\-]+)", plain):
        name = match[1]
        with_imports(HOME / name[2:] if name.startswith("~/") else path.parent / name, seen, depth + 1)


def front(text):
    match = re.match(r"\ufeff?---\s*\n(.*?)\n---", text, re.S)
    return match[1] if match else ""


def description(block):
    match = re.search(r"^description:[ \t]*(.*(?:\n[ \t]+.*)*)", block, re.M)
    return match[1].strip() if match else ""


def skill_folders(project):
    yield "yours", CLAUDE / "skills"
    yield "this project", project / ".claude" / "skills"
    enabled = {}
    for path in (CLAUDE / "settings.json", project / ".claude" / "settings.json", project / ".claude" / "settings.local.json"):
        found = load(path).get("enabledPlugins")
        enabled.update(found if isinstance(found, dict) else {})
    plugins = load(CLAUDE / "plugins" / "installed_plugins.json").get("plugins")
    for name, places in (plugins if isinstance(plugins, dict) else {}).items():
        if enabled.get(name) and isinstance(places, list) and places and isinstance(places[-1], dict):
            yield name.split("@")[0], Path(places[-1].get("installPath", "")) / "skills"


def loaded_every_time(project):
    files = {}
    for folder in [CLAUDE, *reversed(project.parents), project]:
        for name in ("CLAUDE.md", "CLAUDE.local.md", ".claude/CLAUDE.md"):
            with_imports(folder / name, files)
    for folder in (CLAUDE / "rules", project / ".claude" / "rules"):
        for path in folder.rglob("*.md") if folder.is_dir() else []:
            if not re.search(r"^paths:", front(read(path)), re.M):
                with_imports(path, files)
    print("\nINSTRUCTIONS SENT WITH EVERY MESSAGE")
    for path, text in sorted(files.items(), key=lambda item: -len(item[1])):
        print(f"  {number(about(len(text))):>8}  {short(path)}")
    if not files:
        print("  none found")

    lines = {}
    for path, text in files.items():
        for line in {line.strip(" -*\t") for line in text.splitlines()}:
            if len(line) > 45:
                lines.setdefault(line, []).append(short(path))
    for line, places in [(line, places) for line, places in lines.items() if len(places) > 1][:8]:
        print(f"  said twice: \"{line[:70]}\" in {' and '.join(places)}")

    groups, longest = Counter(), []
    for group, folder in skill_folders(project):
        for path in folder.glob("*/SKILL.md") if folder.is_dir() else []:
            block = front(read(path))
            if re.search(r"^disable-model-invocation:\s*true", block, re.M):
                continue
            size = len(description(block)) + len(path.parent.name)
            groups[group] += size
            longest.append((size, f"{group}: {path.parent.name}"))
    if longest:
        print(f"\nSKILLS  {len(longest)} skills. Their names and descriptions are {number(about(sum(groups.values())))} tokens if all are shown.")
        for group, size in groups.most_common(8):
            print(f"  {number(about(size)):>8}  {group}, {sum(1 for _, name in longest if name.startswith(group + ':'))} skills")

    servers = set(load(project / ".mcp.json").get("mcpServers") or {})
    state = load(HOME / ".claude.json")
    servers |= set(state.get("mcpServers") or {})
    for path, saved in (state.get("projects") or {}).items():
        if isinstance(saved, dict) and os.path.normcase(os.path.normpath(path)) == os.path.normcase(str(project)):
            servers |= set(saved.get("mcpServers") or {})
    if servers:
        print(f"\nMCP SERVERS  {len(servers)}: {', '.join(sorted(servers))}")
        print("  Their size shows in /context. It depends on whether tools are loaded only when needed.")

    codex = {}
    for path in (CODEX / "AGENTS.md", project / "AGENTS.md"):
        with_imports(path, codex)
    if CODEX.is_dir() and codex:
        names = re.findall(r"^\[mcp_servers\.\"?([\w-]+)\"?\]", read(CODEX / "config.toml"), re.M)
        print("\nCODEX  " + ", ".join(f"{short(path)} {number(about(len(text)))}" for path, text in codex.items()) + (f". MCP servers: {', '.join(names)}" if names else ""))


def size_of(content):
    if isinstance(content, str):
        return len(content)
    return sum(len(part.get("text", "")) for part in content if isinstance(part, dict)) if isinstance(content, list) else 0


def sessions(project):
    folder = CLAUDE / "projects" / re.sub(r"[^a-zA-Z0-9]", "-", str(project))
    paths = sorted(folder.glob("*.jsonl"), key=lambda path: -path.stat().st_mtime) if folder.is_dir() else []
    starts, tools, calls, reads, spent, used, bytes_read = [], Counter(), Counter(), Counter(), Counter(), 0, 0
    for path in paths[:MOST_SESSIONS]:
        if bytes_read + path.stat().st_size > MOST_BYTES:
            continue
        bytes_read += path.stat().st_size
        messages, names, first = {}, {}, None
        session_reads = Counter()
        with path.open(encoding="utf-8", errors="ignore") as lines:
            for line in lines:
                try:
                    row = json.loads(line)
                except ValueError:
                    continue
                message = row.get("message")
                if not isinstance(message, dict):
                    continue
                usage = message.get("usage")
                if row.get("type") == "assistant" and isinstance(usage, dict) and message.get("model") != "<synthetic>":
                    messages[message.get("id")] = usage
                    if first is None and not row.get("isSidechain"):
                        first = sum(usage.get(key) or 0 for key in ("input_tokens", "cache_read_input_tokens", "cache_creation_input_tokens"))
                for part in message.get("content") if isinstance(message.get("content"), list) else []:
                    if not isinstance(part, dict):
                        continue
                    if part.get("type") == "tool_use":
                        names[part.get("id")] = part.get("name", "?")
                        calls[part.get("name", "?")] += 1
                        given = part.get("input") if isinstance(part.get("input"), dict) else {}
                        if part.get("name") == "Read" and given.get("file_path") and not given.get("offset"):
                            session_reads[given["file_path"]] += 1
                    elif part.get("type") == "tool_result":
                        tools[names.get(part.get("tool_use_id"), "?")] += size_of(part.get("content"))
        if not messages:
            continue
        used += 1
        starts.append(first or 0)
        reads.update({name: count for name, count in session_reads.items() if count > 2})
        for usage in messages.values():
            for key in ("input_tokens", "cache_read_input_tokens", "cache_creation_input_tokens", "output_tokens"):
                spent[key] += usage.get(key) or 0
        spent["messages"] += len(messages)
    if not used:
        print("\nSAVED SESSIONS  none found for this folder, so there is nothing measured yet.")
        return
    print(f"\nMEASURED IN YOUR LAST {used} SESSIONS HERE")
    print(f"  {number(median(starts)):>13}  tokens in the first request of a session, before any work")
    print(f"  {number((spent['cache_read_input_tokens'] + spent['input_tokens'] + spent['cache_creation_input_tokens']) / max(spent['messages'], 1)):>13}  tokens sent with an average request")
    print(f"  {number(spent['cache_read_input_tokens']):>13}  read again from the cache, the cheapest kind")
    print(f"  {number(spent['cache_creation_input_tokens'] + spent['input_tokens']):>13}  sent new")
    print(f"  {number(spent['output_tokens']):>13}  written by the model")
    print("\n  What filled the conversation, by tool (estimated, text only)")
    for name, size in tools.most_common(6):
        print(f"  {number(about(size)):>13}  {name}, {number(calls[name])} calls")
    if reads:
        print("\n  Whole files read again and again in one session")
        for name, count in reads.most_common(6):
            print(f"  {count:>13}  times  {short(Path(name))}")


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    project = Path(sys.argv[1] if len(sys.argv) > 1 else ".").resolve()
    if not project.is_dir():
        sys.exit(f"PROBLEM  {project} is not a folder")
    print(f"Tokens for {short(project)}")
    print("Sizes of files are estimates: 4 characters count as 1 token. Session numbers are what the model reported.")
    loaded_every_time(project)
    sessions(project)


if __name__ == "__main__":
    main()
