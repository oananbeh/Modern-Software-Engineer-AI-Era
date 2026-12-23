"""Print the SLO status and the first alert of each night."""
from datetime import datetime, timedelta, timezone
from slo import END, SLO, WINDOW, alerts, minute_counts

counts = minute_counts()
total = sum(c[0] for c in counts.values())
bad = sum(c[1] for c in counts.values())
budget = (1 - SLO) * total
print(f"window {(END - WINDOW):%Y-%m-%d %H:%M} to {END:%Y-%m-%d %H:%M} UTC")
print(f"requests {total}, failed {bad}, SLI {1 - bad / total:.4%} (SLO {SLO:.1%})")
print(f"error budget {budget:.0f} failures; used {bad / budget:.1%}")
for day in (8, 9):
    night = [c for t, c in counts.items() if t.day == day and t.month == 11 and t.hour == 2]
    print(f"Nov {day} 02:00-03:00: {sum(c[0] for c in night)} requests, "
          f"{sum(c[1] for c in night)} failed, {sum(c[1] for c in night) / budget:.1%} of budget")
    t = datetime(2026, 11, day, 2, 0, tzinfo=timezone.utc)
    while t < datetime(2026, 11, day, 3, 0, tzinfo=timezone.utc):
        fired = alerts(counts, t)
        if fired:
            sev, long, lb, sb = fired[0]
            name = {3600: "1h", 21600: "6h", 259200: "3d"}[int(long.total_seconds())]
            print(f"  {sev.upper()} at {t:%H:%M}: burn rate {lb:.1f} over {name}, {sb:.1f} over the short window")
            break
        t += timedelta(minutes=1)
    else:
        print("  no alert")
