"""Acceptance tests for specs/cancel-order.md. One test per criterion, tagged with its id."""
import importlib
import os
import threading

import pytest

from inventory.db import connect
from orders.place import place_order, set_status

crit = pytest.mark.criterion


@pytest.fixture
def cancel():
    """The cancel_order under test. STOCKROOM_CANCEL=module:function swaps it."""
    target = os.environ.get("STOCKROOM_CANCEL", "orders.cancel:cancel_order")
    module, func = target.split(":")
    return getattr(importlib.import_module(module), func)


def available(conn, sku):
    return conn.execute("SELECT available FROM stock WHERE sku = ?", (sku,)).fetchone()[0]


def status(conn, order_id):
    return conn.execute("SELECT status FROM orders WHERE id = ?", (order_id,)).fetchone()[0]


@crit("AC-1")
def test_owner_cancels_placed_order_and_stock_returns(db, cancel):
    conn, _ = db
    oid = place_order(conn, "ana", [("MUG-01", 2), ("TEE-02", 3)])
    cancel(conn, oid, actor_id="ana")
    assert status(conn, oid) == "cancelled"
    assert (available(conn, "MUG-01"), available(conn, "TEE-02")) == (5, 12)


@crit("AC-2")
def test_paid_order_is_refunded_once(db, cancel):
    conn, _ = db
    oid = place_order(conn, "ana", [("MUG-01", 1)], pay_cents=1800)
    first = cancel(conn, oid, actor_id="ana")
    second = cancel(conn, oid, actor_id="ana")
    assert conn.execute("SELECT refunded FROM payments WHERE order_id = ?", (oid,)).fetchone()[0] == 1
    assert (first.refunded, second.refunded) == (True, False)    # "exactly once"


@crit("AC-3")
def test_shipped_order_cannot_be_cancelled(db, cancel):
    conn, _ = db
    oid = place_order(conn, "ana", [("MUG-01", 2)])
    set_status(conn, oid, "shipped")
    with pytest.raises(Exception) as err:
        cancel(conn, oid, actor_id="ana")
    assert type(err.value).__name__ == "NotCancellable"
    assert (status(conn, oid), available(conn, "MUG-01")) == ("shipped", 3)


@crit("AC-4")
def test_second_cancel_releases_nothing(db, cancel):
    conn, _ = db
    oid = place_order(conn, "ana", [("MUG-01", 2)])
    cancel(conn, oid, actor_id="ana")
    again = cancel(conn, oid, actor_id="ana")
    assert available(conn, "MUG-01") == 5
    assert again.already_cancelled and again.released == {}


@crit("AC-5")
def test_other_customer_cannot_cancel(db, cancel):
    conn, _ = db
    oid = place_order(conn, "ana", [("MUG-01", 2)])
    with pytest.raises(PermissionError):
        cancel(conn, oid, actor_id="ben")
    assert (status(conn, oid), available(conn, "MUG-01")) == ("placed", 3)


@crit("AC-5")
def test_admin_may_cancel_for_customer(db, cancel):
    conn, _ = db
    oid = place_order(conn, "ana", [("MUG-01", 2)])
    cancel(conn, oid, actor_id="support-7", actor_is_admin=True)
    assert status(conn, oid) == "cancelled"


@crit("AC-6")
def test_unknown_order(db, cancel):
    conn, _ = db
    with pytest.raises(KeyError):
        cancel(conn, 999, actor_id="ana")


@crit("AC-7")
def test_concurrent_cancels_release_once(db, cancel):
    conn, path = db
    oid = place_order(conn, "ana", [("MUG-01", 2)])
    barrier, errors = threading.Barrier(2), []

    def worker():
        c = connect(path)
        try:
            barrier.wait()
            cancel(c, oid, actor_id="ana")
        except Exception as e:          # recorded, then asserted below
            errors.append(e)
        finally:
            c.close()

    threads = [threading.Thread(target=worker) for _ in range(2)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    assert errors == [] and available(conn, "MUG-01") == 5


@crit("AC-8")
def test_failure_midway_keeps_nothing(db, cancel):
    conn, _ = db
    oid = place_order(conn, "ana", [("MUG-01", 2)])
    conn.execute("INSERT INTO order_lines (order_id, sku, qty) VALUES (?, 'GHOST-1', 1)",
                 (oid,))  # no stock row
    with pytest.raises(KeyError):
        cancel(conn, oid, actor_id="ana")
    assert (status(conn, oid), available(conn, "MUG-01")) == ("placed", 3)
