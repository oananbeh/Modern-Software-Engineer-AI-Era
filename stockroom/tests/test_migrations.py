"""The schema lives in migrations/ (Chapter 8) and connect() applies it."""
import shutil

from inventory.db import MIGRATIONS, connect, fresh, migrate, seed


def columns(conn, table):
    return [r[1] for r in conn.execute(f"PRAGMA table_info({table})")]


def test_connect_applies_every_migration_once(tmp_path):
    path = tmp_path / "s.db"
    first = connect(path)
    names = [r[0] for r in first.execute("SELECT name FROM schema_version ORDER BY name")]
    assert names == sorted(f.name for f in MIGRATIONS.glob("*.sql"))
    assert migrate(connect(path)) == []          # a second connection has nothing left to apply


def test_a_database_without_003_has_no_approval_columns(tmp_path):
    for f in MIGRATIONS.glob("00[12]_*.sql"):
        shutil.copy(f, tmp_path)
    conn = connect(migrations=tmp_path)
    assert "approved_by" not in columns(conn, "purchase_orders")
    assert "approved_by" in columns(connect(), "purchase_orders")


def test_the_small_seed_and_the_demo_seed_both_fit_the_schema():
    conn = connect()
    seed(conn)
    assert conn.execute("SELECT COUNT(*) FROM products").fetchone()[0] == 3
    assert fresh().execute("SELECT COUNT(*) FROM products").fetchone()[0] == 8
