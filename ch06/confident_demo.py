"""Three checks on the generated lookup.py and on the reviewed version."""
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parent / "stockroom-ch06"   # sh ../checkpoint.sh ch06
ENV = os.environ | {"PYTHONDONTWRITEBYTECODE": "1"}


def pytest_result(repo: Path, suite: str) -> str:
    out = subprocess.run([sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider",
                          str(HERE / "suites" / suite)], cwd=repo, env=ENV,
                         capture_output=True, text=True, check=False).stdout.strip().splitlines()[-1]
    return out.split(" in ")[0]


def ruff_result(repo: Path) -> str:
    out = subprocess.run(["ruff", "check", "--select", "S", "--no-cache",
                          "--output-format=concise", "orders/lookup.py"], cwd=repo,
                         capture_output=True, text=True, check=False).stdout
    found = [line.split(" ", 1)[1].split(" ")[0] for line in out.splitlines() if ".py:" in line]
    return ", ".join(found) or "no findings"


print(f"{'version':<11}{'functional tests':<20}{'ruff -S':<14}{'security tests'}")
for name, source in [("generated", HERE / "generated" / "lookup.py"),
                     ("reviewed", REPO / "orders" / "lookup.py")]:
    with tempfile.TemporaryDirectory() as tmp:
        repo = Path(tmp) / "stockroom"
        shutil.copytree(REPO, repo, ignore=shutil.ignore_patterns("__pycache__", ".*"))
        shutil.copy(source, repo / "orders" / "lookup.py")
        print(f"{name:<11}{pytest_result(repo, 'test_lookup_functional.py'):<20}"
              f"{ruff_result(repo):<14}{pytest_result(repo, 'test_lookup_security.py')}")
