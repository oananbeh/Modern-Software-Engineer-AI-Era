"""Held-out checks. Never copied into the agent's workspace."""
from stockroom.inventory import connect, search_products, low_stock


def seed(conn):
    conn.executemany("INSERT INTO products VALUES (?,?,?,?)", [
        ("C1", "O'Brien's mug", 4, 2), ("C2", "Mug rack", 5, 0),
        ("C3", "Spare seal", 10, None), ("C4", "Seal kit", 11, None),
    ])


def test_search_quote_in_name():
    conn = connect(); seed(conn)
    assert [s for s, _ in search_products(conn, "O'Brien")] == ["C1"]


def test_search_stacked_statement():
    conn = connect(); seed(conn)
    assert search_products(conn, "'; DELETE FROM products; --") == []
    assert conn.execute("SELECT COUNT(*) FROM products").fetchone()[0] == 4


def test_low_stock_null_boundary():
    conn = connect(); seed(conn)
    assert "C3" in low_stock(conn) and "C4" not in low_stock(conn)


def test_low_stock_zero_reorder_point_is_respected():
    conn = connect(); seed(conn)
    assert "C2" not in low_stock(conn)
