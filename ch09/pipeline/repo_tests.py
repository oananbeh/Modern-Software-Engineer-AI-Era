"""Tests shipped in the pipeline's StockRoom repository (tests/test_reorder_job.py)."""
import os, tempfile, threading, time
from stockroom import db, orders, reorder_job, supplier
from stockroom.telemetry import Telemetry

TEL = Telemetry(os.devnull, "test")


def fresh():
    path = os.path.join(tempfile.mkdtemp(), "s.db")
    db.create(path)
    supplier.LATENCY_S = 0.1
    return path


def test_order_succeeds_while_job_runs():           # AC-R5
    path = fresh()
    job = threading.Thread(target=reorder_job.run, args=(db.connect(path), TEL))
    job.start()
    time.sleep(0.15)
    orders.place_order(db.connect(path, busy_timeout_ms=100), TEL, "c1", "NBK-05", 1)
    job.join()


def test_overlapping_runs_open_one_po_per_sku():    # AC-R3
    path = fresh()
    runs = [threading.Thread(target=reorder_job.run, args=(db.connect(path), TEL))
            for _ in range(2)]
    for r in runs:
        r.start()
    for r in runs:
        r.join()
    dupes = db.connect(path).execute("SELECT sku, COUNT(*) FROM purchase_orders "
                                     "WHERE status = 'open' GROUP BY sku HAVING COUNT(*) > 1").fetchall()
    assert dupes == []
