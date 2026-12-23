import threading

import pytest

from inventory import stock
from inventory.db import connect, seed
from inventory.products import search_products, search_products_safe
from inventory.stock import OutOfStock, reserve_stock, reserve_stock_atomic


@pytest.fixture
def conn():
    c = connect()
    seed(c)
    return c


@pytest.mark.parametrize("search", [search_products, search_products_safe])
def test_search_finds_active_products(conn, search):
    assert [p["sku"] for p in search(conn, "mug")] == ["MUG-01"]


@pytest.mark.parametrize("search", [
    pytest.param(search_products, marks=pytest.mark.xfail(strict=True, reason="seeded SQL injection")),
    search_products_safe])
def test_search_ignores_sql_in_term(conn, search):
    assert search(conn, "zzz' OR active = 0 OR name LIKE '") == []


@pytest.mark.parametrize("reserve", [reserve_stock, reserve_stock_atomic])
def test_reserve_reduces_stock(conn, reserve):
    assert reserve(conn, "MUG-01", 2) == 3
    with pytest.raises(OutOfStock):
        reserve(conn, "MUG-01", 4)


@pytest.mark.parametrize("reserve", [
    pytest.param(reserve_stock, marks=pytest.mark.xfail(strict=True, reason="seeded race")),
    reserve_stock_atomic])
def test_two_buyers_cannot_oversell(db, reserve, monkeypatch):
    _, path = db
    barrier = threading.Barrier(2, timeout=2)
    real_get = stock._get_available

    def slow_get(c, sku):  # both callers read before either writes
        value = real_get(c, sku)
        barrier.wait()
        return value

    monkeypatch.setattr(stock, "_get_available", slow_get)
    results = []

    def buy():
        own = connect(path)  # one connection per buyer, as two requests would have
        try:
            reserve(own, "MUG-01", 3)
            results.append("ok")
        except OutOfStock:
            results.append("refused")
        finally:
            own.close()

    threads = [threading.Thread(target=buy) for _ in range(2)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    assert sorted(results) == ["ok", "refused"]  # 5 in stock, two orders of 3
