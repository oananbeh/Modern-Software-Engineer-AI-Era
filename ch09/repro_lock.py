"""Confirm H3 by intervention: run each job version while an order is placed."""
import os, tempfile, threading, time
from stockroom import db, orders, reorder_job, supplier
from stockroom.telemetry import Telemetry


def trial(job):
    path = os.path.join(tempfile.mkdtemp(), "s.db")
    db.create(path)
    tel = Telemetry(os.devnull, "repro")
    supplier.LATENCY_S = 0.2                         # 5 quotes, about 1 second
    t = threading.Thread(target=job, args=(db.connect(path), tel))
    t.start()
    time.sleep(0.3)                                  # order arrives mid-run
    try:
        orders.place_order(db.connect(path, busy_timeout_ms=100), tel, "c1", "NBK-05", 1)
        result = "order placed"
    except Exception as exc:
        result = f"order failed: {exc}"
    t.join()
    return result


for name, job in [("1.7.3", reorder_job.run_v173), ("1.8.0", reorder_job.run_v180)]:
    print(f"reorder_job {name}: " + ", ".join(trial(job) for _ in range(5)))
