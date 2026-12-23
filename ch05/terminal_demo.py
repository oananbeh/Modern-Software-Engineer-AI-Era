"""Chapter 2's plain run_shell next to Chapter 5's on three awkward commands.
    python3 terminal_demo.py
"""
import os
import socket
import subprocess
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tinyagent"))
from tinyagent.tools import run_shell  # noqa: E402

COMMANDS = {
    "asks a question": "python3 -c \"input('Overwrite stockroom.db? [y/N] ')\"",
    "prints 20,000 lines": "python3 -c \"[print('row', i) for i in range(20000)]\"",
    "never exits": "python3 -m http.server {port}",
}


def plain(command: str, timeout: int) -> tuple[int, str]:
    """Chapter 2's version: inherits stdin, returns all output, one long timeout."""
    r, w = os.pipe()          # stands in for a terminal that is open but nobody types into
    try:
        done = subprocess.run(command, shell=True, stdin=r, capture_output=True, text=True,
                              timeout=timeout)
        return done.returncode, done.stdout + done.stderr
    except subprocess.TimeoutExpired:
        return -1, "<killed by the harness; the model receives nothing it can act on>"
    finally:
        os.close(r)
        os.close(w)


print(f"{'command':<21}{'version':<9}{'secs':>6}{'chars':>9}  what the model sees")
for label, cmd in COMMANDS.items():
    for port, (name, fn) in zip((8765, 8766), [("Ch. 2", lambda c: plain(c, 5)),
                                               ("Ch. 5", lambda c: run_shell(c, 5))]):
        t = time.monotonic()
        code, out = fn(cmd.format(port=port))
        first = out.strip().splitlines()[-1] if out.strip() else ""
        print(f"{label:<21}{name:<9}{time.monotonic() - t:>6.1f}{len(out):>9}  {first[:52]}")

for port, name in ((8765, "Ch. 2"), (8766, "Ch. 5")):
    with socket.socket() as s:
        busy = s.connect_ex(("127.0.0.1", port)) == 0
    print(f"{name}: server on port {port} still running after the timeout: {busy}")

# The Chapter 2 version leaves its server running, which is the point of the last line above.
# Stop it here so that a second run of this script starts from the same state.
subprocess.run(["pkill", "-f", "http.server 8765"], check=False)
