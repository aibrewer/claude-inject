"""Install the /inject skill into Claude Code (~/.claude/skills). Re-run to update. Saved memories are not touched."""
import os
import shutil

here = os.path.dirname(os.path.abspath(__file__))
config = os.environ.get("CLAUDE_CONFIG_DIR") or os.path.join(os.path.expanduser("~"), ".claude")
target = os.path.join(config, "skills", "inject")
os.makedirs(target, exist_ok=True)
for name in ("SKILL.md", "inject.py"):
    shutil.copyfile(os.path.join(here, "skills", "inject", name), os.path.join(target, name))
print("Installed to", target)
print("Open a new Claude Code chat and type:  /inject <your memory>")
