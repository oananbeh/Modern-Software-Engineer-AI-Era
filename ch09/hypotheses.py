"""Check root-cause hypotheses for the 2026-11-09 page against telemetry.

Each hypothesis states a prediction that would be false if the hypothesis
were false, and a check that computes the observation from the data.
"""
import sqlite3
from datetime import datetime, timezone
from stockroom.telemetry import read

R = read("telemetry/otel.jsonl")
night = lambda r, d: datetime.fromtimestamp(r.get("time", r.get("start")), timezone.utc).day == d
reqs = lambda d: [r for r in R if r["signal"] == "metric" and night(r, d)]
errs = lambda d: [r for r in reqs(d) if r["attributes"]["status"] >= 500]
job = lambda d: next(s for s in R if s["signal"] == "span" and s["name"] == "reorder_job.run" and night(s, d))


def traffic_spike():
    a, b = len(reqs(9)), len(reqs(8))
    return f"{a} requests vs {b} the night before", a > 2 * b


def database_damaged():
    ok = sqlite3.connect("file:night2.db?mode=ro", uri=True).execute("PRAGMA integrity_check").fetchone()[0]
    kinds = {r["body"] for r in R if r["signal"] == "log" and r["severity_text"] == "ERROR"}
    return f"integrity_check={ok}; error kinds={sorted(kinds)}", ok != "ok"


def job_holds_lock():
    j = job(9)
    during = [e for e in errs(9) if j["start"] <= e["time"] <= j["end"]]
    return (f"{len(during)}/{len(errs(9))} errors inside job {j['attributes']['version']} run; "
            f"{len(errs(8))} errors with {job(8)['attributes']['version']}"), \
        len(during) == len(errs(9)) > 0 and not errs(8)


def null_reorder_point():
    crashed = [s for s in R if s["signal"] == "span" and s["name"] == "reorder_job.run"
               and s["status"] == "ERROR"]
    return f"{len(crashed)} failed job runs", bool(crashed)


HYPOTHESES = [
    ("H1 traffic spike exhausts the database", "more than twice last night's requests", traffic_spike),
    ("H2 purchase_orders table is damaged", "integrity_check fails or non-lock errors", database_damaged),
    ("H3 reorder job 1.8.0 holds the write lock", "all errors inside the job run, none under 1.7.3", job_holds_lock),
    ("H4 NULL reorder point crashes the job (Ch. 7)", "a failed reorder_job.run span", null_reorder_point),
]

if __name__ == "__main__":
    for name, prediction, check in HYPOTHESES:
        observed, holds = check()
        print(f"{name}\n  predicts: {prediction}\n  observed: {observed}\n"
              f"  -> {'consistent' if holds else 'REFUTED'}")
