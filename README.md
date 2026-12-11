# /inject

A Claude Code skill that writes **your exact words** into Claude's memory, for every chat you open.

Claude normally decides what to remember and how to word it. With `/inject`, you decide. Claude only picks a
title and a category. The text itself is copied by a script, so Claude can't reword it, trim it or argue with it.

```
/inject I'm colorblind, so never rely on red vs. green in charts.
```

## Commands

| Type this | What happens |
| --- | --- |
| `/inject <memory>` | Saves the memory word for word |
| `/inject list` | Shows every injected memory and flags any file that was changed afterward |
| `/inject remove <name>` | Stops a memory from loading and keeps a copy in `~/.claude/inject-removed/` |

To change a memory, remove it and inject the new wording.

## Install

Needs Claude Code and Python 3.8+. There are no other dependencies.

1. Download this repo (**Code > Download ZIP**) and unzip it.
2. Run `python install.py` in that folder. On some systems the command is `python3`; if `python` doesn't exist on
   yours, also change `python` to `python3` in `SKILL.md`, in both the `allowed-tools` line and the command.
3. Open a new Claude Code chat and type `/inject` followed by your memory.

## How it works

1. You type `/inject ...`. The skill is set so that only you can start it. Claude can't run it on its own.
2. Claude chooses a title and a kind (`instruction`, `preference`, `fact` or `context`) and runs `inject.py`.
3. The script reads what you typed from Claude Code's own session log. Claude never passes it the text.
4. It saves one read-only file per memory in `~/.claude/rules/injected/`, with a SHA-256 fingerprint of your words.
   Claude Code loads that folder at the start of every chat, in every project.

Claude is also asked to say `Injected memory used: <title>` when a memory changes what it does, so you can see
your memories at work.

## Limits

- **New chats only.** Chats that are already open may not pick up a new memory until you restart them.
- **Claude Code only.** Chats on claude.ai and in the mobile app don't read these files.
- **The wording is guaranteed, the behavior isn't.** Claude reads each memory as an instruction from you, but it can
  still miss one, and a memory doesn't override Claude's built-in rules.
- **Read-only is a guard, not a lock.** A program running as you could still change a file. `/inject list` shows
  if that happened.
- **Plain text.** Don't inject passwords or keys. Each memory is also sent to Claude with every chat, so keep
  them short.
- The session log is an internal Claude Code format. If a future version changes it, the script stops with an error
  and doesn't save a guess. Last tested on Claude Code 2.1.346 on Windows.

## Test

```
python tests/test_inject.py
```

The tests use a temporary folder and don't touch your real memories.

## License

MIT
