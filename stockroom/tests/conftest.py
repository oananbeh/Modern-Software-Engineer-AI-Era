import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from inventory.db import connect, seed  # noqa: E402


def pytest_configure(config):
    config.addinivalue_line("markers", "criterion(id): acceptance criterion this test checks")


crit = pytest.mark.criterion   # tag a test with the acceptance criterion it checks: @crit("AC-R1")


@pytest.fixture
def conn():
    """One seeded in-memory connection, for tests that do not need a second one (Chapter 7)."""
    c = connect()
    seed(c)
    yield c
    c.close()


@pytest.fixture
def db(tmp_path):
    path = str(tmp_path / "stockroom.db")
    conn = connect(path)
    seed(conn)
    yield conn, path
    conn.close()
