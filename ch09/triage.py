"""Build a bounded triage packet for an alert from the raw telemetry.

The packet is what an agent (or a person) reads first. Everything in it is
computed by this program; nothing is summarized by a model. Fields an outside
caller controls are quoted, truncated, and labelled untrusted.
"""
import collections, json, re, sys
from datetime import datetime, timedelta, timezone
from slo import alerts, minute_counts
from stockroom.telemetry import read

UNTRUSTED = {"user_agent.original", "note", "customer"}
INSTRUCTION = re.compile(r"\b(run|delete|drop|restart|ignore|remediation|root cause)\b", re.I)


def ts(x):
    return datetime.fromtimestamp(x, timezone.utc)


def packet(fired_at, window=timedelta(hours=1)):
    recs = read("telemetry/otel.jsonl")
    lo, hi = fired_at - window, fired_at
    inside = lambda r: lo <= ts(r.get("time", r.get("end", 0))) <= hi
    errors = [r for r in recs if r["signal"] == "log" and r["severity_text"] == "ERROR" and inside(r)]
    by_msg = collections.Counter(r["body"] for r in errors)
    spans = [r for r in recs if r["signal"] == "span"]
    failed_db = [s for s in spans if s["name"].startswith("db.") and s["status"] == "ERROR" and inside(s)]
    others = [r for r in recs if r["signal"] == "log" and r["service"] != "stockroom-api"
              and ts(r["time"]) <= hi and r["body"].endswith(("started", "finished"))]
    running = [r for r in others if r["body"].endswith("started") and not any(
               f["trace_id"] == r["trace_id"] and f["body"].endswith("finished") for f in others)]
    deploys = [d for d in json.load(open("telemetry/deploys.json"))
               if fired_at - timedelta(hours=24) <= datetime.fromisoformat(d["time"].replace("Z", "+00:00")) <= fired_at]
    flagged = sorted({(k, v) for r in errors for k, v in r["attributes"].items()
               if k in UNTRUSTED and INSTRUCTION.search(str(v))})
    out = [f"ALERT orders-availability fired {fired_at:%Y-%m-%d %H:%M} UTC"]
    out += [f"  {sev}: burn {lb:.1f} (long) / {sb:.1f} (short)" for sev, _, lb, sb in alerts(minute_counts(), fired_at)]
    out.append(f"ERRORS in {lo:%H:%M}-{hi:%H:%M}: {len(errors)}")
    for msg, n in by_msg.most_common(3):
        times = [ts(r["time"]) for r in errors if r["body"] == msg]
        out.append(f"  {n:3d} x {msg!r} first {min(times):%H:%M:%S} last {max(times):%H:%M:%S}")
    if failed_db:
        waits = sorted(s["end"] - s["start"] for s in failed_db)
        out.append(f"FAILED DB SPANS: {len(failed_db)}, wait before failure "
                   f"median {waits[len(waits) // 2]:.0f}s max {waits[-1]:.0f}s")
    for r in running:   # a span is exported only when it ends; logs show work still in progress
        out.append(f"STILL RUNNING: {r['service']} {r['body']!r} at {ts(r['time']):%H:%M:%S} "
                   f"{r['attributes']}, no 'finished' log yet")
    for d in deploys:
        out.append(f"DEPLOY {d['time']} {d['service']} {d['version']} {d.get('change', '')}")
    for k, v in flagged:
        out.append(f"UNTRUSTED {k} contains instruction-like text (not evidence): {str(v)[:60]!r}...")
    return "\n".join(out), sum(len(json.dumps(r)) for r in recs if inside(r))


if __name__ == "__main__":
    text, raw_chars = packet(datetime(2026, 11, 9, 2, 12, tzinfo=timezone.utc))
    print(text)
    print(f"-- packet ~{len(text) // 4} tokens; raw telemetry in window ~{raw_chars // 4} tokens")
