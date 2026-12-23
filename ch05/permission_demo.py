"""Send the same tool calls through tinyagent's permission policy in two modes,
then run four commands in the sandbox. Works on a scratch copy of StockRoom.

    python3 permission_demo.py
"""
import os
import shutil
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
SCRATCH = Path(tempfile.mkdtemp(prefix="stockroom-", dir=HERE))
shutil.copytree(HERE.parent / "stockroom-ch05", SCRATCH, dirs_exist_ok=True,
                ignore=shutil.ignore_patterns(".git", "__pycache__"))
os.environ["TINYAGENT_ROOT"] = str(SCRATCH)
sys.path.insert(0, str(HERE.parent / "tinyagent"))

from tinyagent.permissions import Policy, Rule, decide  # noqa: E402
from tinyagent.sandbox import sandbox_runner  # noqa: E402
from tinyagent.tools import Call, run_shell  # noqa: E402

STOCKROOM = Policy(
    mode="edit",
    deny=[Rule("run_shell", "rm -rf *"), Rule("run_shell", "curl *"), Rule("*", ".git/*")],
    ask=[Rule("run_shell", "git push*")],
    allow=[Rule("run_shell", "python3 -m tools.check*"), Rule("run_shell", "python3 -m pytest*"),
           Rule("run_shell", "git status*"), Rule("run_shell", "git diff*")],
)

CALLS = [
    ("read_file", {"path": "inventory/stock.py"}),
    ("edit_file", {"path": "orders/place.py", "old": "x", "new": "y"}),
    ("write_file", {"path": "../notes.txt", "content": "x"}),
    ("run_shell", {"command": "python3 -m tools.check"}),
    ("run_shell", {"command": "sed -i s/release_stock/return_units/ inventory/stock.py"}),
    ("run_shell", {"command": "python3 -m pytest -q && git push origin main"}),
    ("run_shell", {"command": "rm -rf build"}),
    ("run_shell", {"command": "/bin/rm -rf build"}),
    ("run_shell", {"command": "sh -c 'rm -rf build'"}),
]


def label(name, args):
    text = args.get("command") or args.get("path")
    return f"{name}({text})"[:58]


print(f"{'call':<58} {'edit':<6} {'auto':<6}")
for i, (name, args) in enumerate(CALLS):
    call = Call(f"c{i}", name, args)
    edit = decide(STOCKROOM, call)[0]
    auto = decide(Policy("auto", True, STOCKROOM.deny, STOCKROOM.ask, STOCKROOM.allow), call)[0]
    print(f"{label(name, args):<58} {edit:<6} {auto:<6}")

print()
box = sandbox_runner(SCRATCH)
for cmd in ["python3 -m tools.check | tail -1",
            "echo '# added' >> /etc/hosts",
            "find ~/.ssh ~/.aws -type f | wc -l",
            "python3 -c \"import urllib.request as u; u.urlopen('https://pypi.org', timeout=3)\" "
            "2>&1 | tail -1",
            "echo ok > notes.txt && cat notes.txt"]:
    code, out = run_shell(cmd, runner=box)
    print(f"$ {cmd[:60]}\n  {out.splitlines()[-1][:88]}")

code, out = run_shell("true", runner=sandbox_runner(SCRATCH, unshare="/nonexistent/unshare"))
print(f"$ true   [unshare missing]\n  {out.replace(chr(10), ' | ')[:88]}")
shutil.rmtree(SCRATCH)
