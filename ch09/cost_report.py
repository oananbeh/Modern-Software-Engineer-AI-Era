"""Print what the month of background runs cost, and two counterfactuals."""
import statistics
from cost_ledger import PRICE, TRIGGERS, cost, ledger, tokens

rows = ledger()
spend = sum(cost(r) for r in rows)
print(f"30 days, {len(rows)} runs, ${spend:,.2f} (synthetic ledger, Nov 2026 list prices)")
for t in TRIGGERS:
    rs = [r for r in rows if r["trigger"] == t]
    cs = sorted(cost(r) for r in rs)
    print(f"  {t:<12} {len(rs):3d} runs ${sum(cs):8.2f}  per run p50 ${statistics.median(cs):5.2f}"
          f"  p95 ${cs[int(.95 * len(cs))]:5.2f}")
merged = [r for r in rows if r["outcome"] == "merged"]
wasted = sum(cost(r) for r in rows if r["outcome"] in ("no_pr", "closed"))
print(f"cost per merged PR: ${spend / len(merged):.2f} "
      f"(all spend / {len(merged)} merged, nightly reports included)")
print(f"spend on runs that produced nothing merged: ${wasted:.2f} ({wasted / spend:.0%})")
parts = {k: sum(r[k] * PRICE[r["model"]][i] / 1e6 for r in rows)
         for i, k in enumerate(("uncached", "cache_write", "cache_read", "output"))}
print("spend by token kind: " + ", ".join(f"{k} {v / spend:.0%}" for k, v in parts.items()))
print(f"without prompt caching the month would cost ${sum(cost(r, cached=False) for r in rows):,.2f}")

cap_spend, lost = 0.0, 0
for t in TRIGGERS:
    rs = [r for r in rows if r["trigger"] == t]
    cap = sorted(tokens(r) for r in rs)[int(.75 * len(rs))]
    for r in rs:
        share = min(1.0, cap / tokens(r))
        cap_spend += cost(r) * share
        lost += share < 1 and r["outcome"] == "merged"
print(f"token cap at each trigger's 75th percentile: ${cap_spend:,.2f} "
      f"({1 - cap_spend / spend:.0%} less), {lost} of {len(merged)} merged results cut off")
