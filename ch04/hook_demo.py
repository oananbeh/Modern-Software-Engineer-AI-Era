"""Send three tool calls through tinyagent's hooks on a scratch copy of StockRoom (Section 4.2.2)."""
import os
import shutil
import sys
import tempfile
from pathlib import Path
from types import SimpleNamespace as Call

HERE = Path(__file__).resolve().parent
repo = Path(tempfile.mkdtemp()) / "stockroom"
shutil.copytree(HERE.parent / "stockroom-ch05", repo, ignore=shutil.ignore_patterns("__pycache__", ".git"))
os.environ["TINYAGENT_ROOT"] = str(repo)
sys.path.insert(0, str(HERE.parent / "tinyagent"))
from tinyagent.hooks import load_config, with_hooks   # noqa: E402
from tinyagent.tools import run_tool                  # noqa: E402

execute = with_hooks(run_tool, load_config(repo / ".tinyagent" / "hooks.json"))
LOOKUP = 'def find_order(conn, customer):\n    return conn.execute({sql}).fetchall()\n'
calls = {
    "f-string SQL": Call(id="1", name="write_file", input={"path": "orders/lookup.py", "content":
        LOOKUP.format(sql='f"SELECT id FROM orders WHERE customer = \'{customer}\'"')}),
    "concatenated SQL": Call(id="2", name="write_file", input={"path": "orders/lookup.py", "content":
        LOOKUP.format(sql='"SELECT id FROM orders WHERE customer = \'" + customer + "\'"')}),
    "write through the shell": Call(id="3", name="run_shell", input={"command":
        "sed -i 's/available + ?/available + ? + 1/' inventory/stock.py"}),
}
for label, call in calls.items():
    r = execute(call)
    status = "BLOCKED" if r.get("is_error") else "ran"
    print(f"{label:24} {status:8} {r['content'].splitlines()[0][:70]}")
    if "[PostToolUse]" in r["content"]:
        print(f"{'':33} {r['content'].split('[PostToolUse] ')[1].splitlines()[0][:70]}")
suite = run_tool(Call(id="4", name="run_shell", input={"command": "python3 -m pytest -q | tail -1"}))
print(f"{'pytest afterwards':24} {'':8} {suite['content'].splitlines()[-1]}")
