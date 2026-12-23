"""Shared helpers for Chapter 8: build a dashboard, serve it on a fresh database, sign in."""
import os
import shutil
import subprocess
import sys
import tempfile
from contextlib import contextmanager
from pathlib import Path

HERE = Path(__file__).resolve().parent
# StockRoom at the end of Chapter 8: sh ../checkpoint.sh ch08 (STOCKROOM_CH08 names another tree).
ROOT = Path(os.environ.get("STOCKROOM_CH08", HERE.parent / "stockroom-ch08")).resolve()
sys.path.insert(0, str(ROOT))

from api.routes import ROUTES          # noqa: E402
from api.server import serve           # noqa: E402
from inventory import db           # noqa: E402
from inventory.db import fresh     # noqa: E402

MANAGER, STAFF = "tok-manager-1", "tok-staff-1"


def database(migrations: Path, patch=None):
    """A demo-seeded database built from the migration files in one folder only."""
    conn = db.connect(migrations=migrations)
    db.seed_demo(conn)
    if patch:
        patch(conn)
    return conn


def build(src: Path, out: Path) -> Path:
    """Bundle the dashboard in src (a copy of dashboard/src, possibly with files replaced)."""
    subprocess.run(["python3", "build_tokens.py", str(ROOT / "dashboard/tokens.json"),
                    str(src / "tokens.css")], cwd=ROOT / "dashboard", check=True, capture_output=True)
    subprocess.run(["node", "build.mjs", str(src), str(out)], cwd=ROOT / "dashboard", check=True)
    return out


def variant(replace: dict[str, Path] | None = None) -> Path:
    """A temporary copy of dashboard/src with some files swapped in; returns the built dist."""
    scratch = ROOT / "dashboard/.variants"  # inside dashboard/ so node_modules resolves
    scratch.mkdir(exist_ok=True)
    tmp = Path(tempfile.mkdtemp(prefix="dash-", dir=scratch))
    src = tmp / "src"
    shutil.copytree(ROOT / "dashboard/src", src)
    for rel, path in (replace or {}).items():
        shutil.copy(path, src / rel)
    return build(src, tmp / "dist")


@contextmanager
def running(dist: Path | None = None, routes=ROUTES, conn=None):
    """Serve dist on a fresh, seeded database; yield (base_url, conn)."""
    conn = conn or fresh()
    srv = serve(conn, routes, dist or ROOT / "dashboard/dist")
    try:
        yield f"http://127.0.0.1:{srv.server_address[1]}", conn
    finally:
        srv.shutdown()


def browser(p):
    return p.chromium.launch(channel="chrome", args=["--disable-background-networking",
                                                     "--disable-component-update"])


def sign_in(page, base: str, token: str = MANAGER) -> None:
    page.goto(base + "/index.html")
    page.get_by_label("Access token").fill(token)
    page.get_by_role("button", name="Sign in").click()
    page.get_by_text("Signed in as").wait_for()
