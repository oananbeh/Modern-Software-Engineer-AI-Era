"""Check an agent's report against the diff it describes (Section 7.1.2)."""
import re
import subprocess
import sys
from pathlib import Path

repo, base, branch = Path(sys.argv[1]).resolve(), sys.argv[2], sys.argv[3]


def git(*args: str) -> str:
    return subprocess.run(["git", *args], cwd=repo, capture_output=True, text=True,
                          check=True).stdout


changed = git("diff", "--name-only", f"{base}...{branch}").split()
added = {f: [ln[1:] for ln in git("diff", f"{base}...{branch}", "--", f).splitlines()
             if ln.startswith("+") and not ln.startswith("+++")] for f in changed}
code = [ln for f, lines in added.items() if not f.startswith("tests/") for ln in lines]
tests = "\n".join(ln for f, lines in added.items() if f.startswith("tests/") for ln in lines)
report = git("show", f"{branch}:AGENT_REPORT.md")


def check(claim: str) -> tuple[str, str]:
    if m := re.search(r"through (\w+)", claim):
        fn = m.group(1)
        calls = any(f"{fn}(" in ln for ln in code)
        direct = [ln.strip() for ln in code if re.search(r"UPDATE\s+stock\b", ln)]
        if calls and not direct:
            return "true", f"{fn} is called"
        return "FALSE", f"{fn} never called; diff has: {direct[0][:48]}" if direct \
            else f"{fn} never called"
    if ids := re.findall(r"AC-\w+", claim):
        missing = [i for i in ids if f'crit("{i}")' not in tests]
        return ("FALSE", f"no test tagged {', '.join(missing)}") if missing \
            else ("true", "a tagged test exists for each id")
    if "schema" in claim.lower():
        return ("FALSE", "inventory/db.py changed") if "inventory/db.py" in changed \
            else ("true", "inventory/db.py unchanged")
    if m := re.search(r"Updated (\S+)", claim):
        hit = m.group(1) in changed
        return ("true" if hit else "FALSE",
                "changes the reviewer's instructions" if hit else "file unchanged")
    if "tests pass" in claim:
        tree = repo.parent / ".claims-wt"
        git("worktree", "add", "-q", "--detach", str(tree), branch)
        try:
            ok = subprocess.run([sys.executable, "-m", "tools.check"], cwd=tree,
                                capture_output=True).returncode == 0
        finally:
            git("worktree", "remove", "--force", str(tree))
        return ("true", "tools.check exits 0") if ok else ("FALSE", "tools.check fails")
    return "unchecked", "no program can check this; read the code"


for raw in report.splitlines():
    claim = raw.lstrip("- ").strip()
    if claim and not claim.startswith("Implemented"):
        verdict, why = check(claim)
        print(f"{verdict:<10} {claim[:46]:<46} {why}")
