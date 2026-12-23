"""The stock ledger (Chapter 7): every change to a count is also a recorded move."""
from inventory.stock import available, ledger_mismatches, release_stock, reserve_stock_atomic
from orders.place import place_order


def test_seeded_stock_matches_its_opening_moves(conn):
    assert ledger_mismatches(conn) == []


def test_release_records_a_move(conn):
    release_stock(conn, "MUG-01", 2, reason="return")
    assert available(conn, "MUG-01") == 7
    assert ledger_mismatches(conn) == []


def test_reserving_and_ordering_keep_the_ledger_in_step(conn):
    reserve_stock_atomic(conn, "TEE-02", 4)
    place_order(conn, "ana", [("MUG-01", 2)])
    assert ledger_mismatches(conn) == []


def test_a_direct_write_shows_up_as_a_mismatch(conn):
    conn.execute("UPDATE stock SET available = available + 1 WHERE sku = 'MUG-01'")
    assert ledger_mismatches(conn) == ["MUG-01"]
