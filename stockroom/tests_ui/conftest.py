import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "ch08"))
import harness  # noqa: E402

DIST = Path(__import__("os").environ.get("DASH_DIST", harness.ROOT / "dashboard/dist"))


def crit(cid: str):
    """Tag a test with the acceptance criterion it checks (Chapter 3's convention)."""
    return pytest.mark.crit(cid)


@pytest.fixture(scope="session")
def pw():
    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        b = harness.browser(p)
        yield b
        b.close()


@pytest.fixture
def app(pw):
    with harness.running(DIST) as (base, conn):
        page = pw.new_page()
        yield page, base, conn
        page.close()


def pytest_configure(config):
    config.addinivalue_line("markers", "crit(id): acceptance criterion checked by this test")
