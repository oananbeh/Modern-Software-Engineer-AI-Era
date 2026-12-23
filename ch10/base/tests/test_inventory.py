from stockroom.inventory import connect, search_products, low_stock


def seed(conn):
    conn.executemany("INSERT INTO products VALUES (?,?,?,?)", [
        ("A1", "Blue widget", 3, 5),
        ("A2", "Red widget", 40, 5),
        ("B1", "Gasket", 2, None),
    ])


def test_search_finds_widgets():
    conn = connect(); seed(conn)
    assert [s for s, _ in search_products(conn, "widget")] == ["A1", "A2"]


def test_search_ignores_sql_in_term():
    conn = connect(); seed(conn)
    assert search_products(conn, "%' OR 1=1 --") == []


def test_low_stock_uses_reorder_point():
    conn = connect(); seed(conn)
    assert "A1" in low_stock(conn) and "A2" not in low_stock(conn)


def test_low_stock_null_uses_default():
    conn = connect(); seed(conn)
    assert "B1" in low_stock(conn)
