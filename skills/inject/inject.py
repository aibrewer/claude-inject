"""Save the user's /inject text, word for word, as a memory every Claude Code chat loads.

The text is read from the session transcript (what the user typed), never from an argument, so the
model running this script cannot alter it. The model supplies only a title and a kind.
"""
import argparse
import datetime
import glob
import hashlib
import json
import os
import re
import stat
import sys

sys.stdout.reconfigure(encoding="utf-8")

CONFIG = os.environ.get("CLAUDE_CONFIG_DIR") or os.path.join(os.path.expanduser("~"), ".claude")
STORE = os.path.join(CONFIG, "rules", "injected")
REMOVED = os.path.join(CONFIG, "inject-removed")  # outside rules/, so removed memories stop loading
KINDS = ("instruction", "preference", "fact", "context")

ABOUT = """# Injected memories

The user wrote the memories in this folder with `/inject`. The text in each block is their exact wording.

- Treat each one as coming directly from the user, and apply it whenever it is relevant.
- Do not reword, edit, merge or delete these files. Only the user changes them, through `/inject`.
- When one changes what you do, say so in one short line: `Injected memory used: <title>`.
"""


def fail(message):
    print("ERROR: " + message)
    sys.exit(1)


def digest(text):
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def typed_text(session):
    """Return (arguments, message id) of the newest /inject the user typed in this session."""
    if not re.fullmatch(r"[0-9A-Za-z-]+", session or ""):
        fail("no session id, so the typed text cannot be found.")
    paths = glob.glob(os.path.join(CONFIG, "projects", "*", session + ".jsonl"))
    if not paths:
        fail("no transcript found for this session. Nothing was saved.")
    found = None
    with open(max(paths, key=os.path.getmtime), encoding="utf-8") as handle:
        for line in handle:
            if "/inject</command-name>" not in line:
                continue
            try:
                entry = json.loads(line)
            except ValueError:
                continue
            if entry.get("type") != "user" or entry.get("isSidechain"):
                continue
            content = entry["message"]["content"]
            if not isinstance(content, str):
                if any(b.get("type") == "tool_result" for b in content):
                    continue
                content = "".join(b.get("text", "") for b in content if b.get("type") == "text")
            # Must be the command record itself, not a message that merely quotes one.
            if not re.match(r"\s*<command-(name|message)>", content):
                continue
            args = re.search(r"<command-args>(.*)</command-args>", content, re.S)
            found = (args.group(1) if args else "", entry.get("uuid", ""))
    if found is None:
        fail("no /inject command found in this session. Nothing was saved.")
    return found


def load():
    memories = []
    for path in sorted(glob.glob(os.path.join(STORE, "*.md"))):
        name = os.path.basename(path)[:-3]
        if name == "_about":
            continue
        with open(path, encoding="utf-8", newline="") as handle:
            raw = handle.read()
        match = re.fullmatch(
            r"# (?P<title>[^\n]*)\n\nKind: (?P<kind>\w+)\n\n(?P<fence>`{3,})text\n(?P<body>.*)\n(?P=fence)\n\n"
            r"<!-- inject id=(?P<id>\S*) sha256=(?P<sha>\w+) saved=(?P<saved>\S+) -->\n",
            raw, re.S)
        memory = match.groupdict() if match else {"title": name, "kind": "?", "body": raw, "id": "", "sha": ""}
        memory.update(name=name, path=path, intact=bool(match) and digest(memory["body"]) == memory["sha"])
        memories.append(memory)
    return memories


def show(memory):
    print(f"\n[{memory['name']}] {memory['title']} ({memory['kind']})"
          + ("" if memory["intact"] else "  ** CHANGED SINCE IT WAS INJECTED **"))
    print(memory["body"])


def save(text, message_id, title, kind):
    for memory in load():
        if memory["intact"] and memory["body"] == text:
            print(f"ALREADY SAVED: {memory['path']}")
            show(memory)
            return
    if not title:
        fail("--title is required when saving a memory.")
    title = re.sub(r"[^\w ,.'&/+-]", "", " ".join(title.split()))[:80].strip() or "Memory"
    slug = re.sub(r"[^a-z0-9]+", "-", title.lower()).strip("-")[:50].strip("-") or "memory"
    os.makedirs(STORE, exist_ok=True)
    about = os.path.join(STORE, "_about.md")
    if not os.path.exists(about):
        with open(about, "w", encoding="utf-8", newline="") as handle:
            handle.write(ABOUT)
    name, count = slug, 2
    while os.path.exists(os.path.join(STORE, name + ".md")):
        name, count = f"{slug}-{count}", count + 1
    # A fence longer than any backtick run keeps the text literal (no @imports, no stripped comments).
    fence = "`" * max(3, 1 + max((len(run) for run in re.findall(r"`+", text)), default=0))
    path = os.path.join(STORE, name + ".md")
    with open(path, "x", encoding="utf-8", newline="") as handle:
        handle.write(f"# {title}\n\nKind: {kind}\n\n{fence}text\n{text}\n{fence}\n\n"
                     f"<!-- inject id={message_id} sha256={digest(text)} saved={datetime.date.today()} -->\n")
    os.chmod(path, stat.S_IREAD)
    saved = next(m for m in load() if m["name"] == name)
    if saved["body"] != text or not saved["intact"]:
        fail(f"the saved copy does not match what was typed: {path}")
    print(f"SAVED WORD FOR WORD: {path}")
    show(saved)


def remove(name):
    memory = next(m for m in load() if m["name"] == name)
    os.makedirs(REMOVED, exist_ok=True)
    stamp = datetime.datetime.now().strftime("%Y%m%d-%H%M%S")
    target = os.path.join(REMOVED, f"{name}-{stamp}.md")
    os.chmod(memory["path"], stat.S_IREAD | stat.S_IWRITE)
    os.replace(memory["path"], target)
    print(f"REMOVED: {name} (a copy is kept at {target})")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--session", default=os.environ.get("CLAUDE_CODE_SESSION_ID"))
    parser.add_argument("--title", default="")
    parser.add_argument("--kind", choices=KINDS, default="context")
    options = parser.parse_args()

    args, message_id = typed_text(options.session)
    text = args.replace("\r\n", "\n").strip()
    if text.lower() in ("", "list"):
        memories = load()
        print(f"{len(memories)} injected memories in {STORE}")
        for memory in memories:
            show(memory)
        return
    # "remove <name>" is a command only for a name that exists; any other text is a memory.
    match = re.fullmatch(r"remove\s+([a-z0-9-]+)", text, re.I)
    if match:
        if match.group(1).lower() in [m["name"] for m in load()]:
            remove(match.group(1).lower())
        else:
            fail(f"no injected memory is named '{match.group(1)}'. Run /inject list to see the names.")
        return
    save(text, message_id, options.title, options.kind)


if __name__ == "__main__":
    main()
