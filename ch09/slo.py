"""SLO for POST /api/orders and multiwindow, multi-burn-rate alerting.

Traffic for the 28 days before 2026-11-09T03:00Z is synthetic (seeded);
the minutes covered by telemetry/otel.jsonl are replaced by the counts the
incident reproduction actually measured.
"""
import collections, math, random
from datetime import datetime, timedelta, timezone
from stockroom.telemetry import read

SLO = 0.995                                  # 99.5% of order requests succeed
WINDOW = timedelta(days=28)
END = datetime(2026, 11, 9, 3, 0, tzinfo=timezone.utc)
RULES = [  # (severity, long window, short window, burn-rate threshold)
    ("page", timedelta(hours=1), timedelta(minutes=5), 14.4),
    ("page", timedelta(hours=6), timedelta(minutes=30), 6.0),
    ("ticket", timedelta(days=3), timedelta(hours=6), 1.0),
]


def minute_counts():
    rng, counts = random.Random(9), {}
    t = END - WINDOW
    while t < END:
        hour = t.hour + t.minute / 60
        rate = 4 + 36 * max(0.0, math.sin(math.pi * (hour - 6) / 16))
        total = max(0, round(rng.gauss(rate, math.sqrt(rate))))
        counts[t] = [total, sum(rng.random() < 0.0003 for _ in range(total))]
        t += timedelta(minutes=1)
    measured = collections.defaultdict(lambda: [0, 0])
    for r in read("telemetry/otel.jsonl"):
        if r["signal"] == "metric":
            m = datetime.fromtimestamp(r["time"], timezone.utc).replace(second=0, microsecond=0)
            measured[m][0] += 1
            measured[m][1] += r["attributes"]["status"] >= 500
    counts.update(measured)
    return counts


def burn_rate(counts, now, span):
    total = bad = 0
    for t in (now - timedelta(minutes=i + 1) for i in range(int(span.total_seconds() // 60))):
        if t in counts:
            total, bad = total + counts[t][0], bad + counts[t][1]
    return (bad / total) / (1 - SLO) if total else 0.0


def alerts(counts, now):
    return [(sev, long, burn_rate(counts, now, long), burn_rate(counts, now, short))
            for sev, long, short, limit in RULES
            if burn_rate(counts, now, long) > limit and burn_rate(counts, now, short) > limit]
