"""Cost accounting for a month of background agent runs.

The ledger is SYNTHETIC (seeded random numbers shaped like agent usage:
heavy-tailed input, mostly cached, failures heavier than successes). The
prices are Anthropic's list prices per million tokens as of November 2026.
"""
import random, statistics

PRICE = {  # base input, 5-minute cache write, cache read, output (USD per MTok)
    "claude-sonnet-5-5": (2.00, 2.50, 0.10, 10.00),
    "claude-haiku-5-5": (0.10, 0.125, 0.01, 0.50),   # prompts up to 100,000 tokens
}
TRIGGERS = {  # runs per day, model, median input tokens, outcome probabilities
    "issue_to_pr": (2, "claude-sonnet-5-5", 900_000, {"merged": .55, "closed": .25, "no_pr": .20}),
    "ci_fix":      (1, "claude-sonnet-5-5", 400_000, {"merged": .50, "no_pr": .50}),
    "nightly":     (1, "claude-haiku-5-5", 60_000, {"report": 1.0}),
}


def ledger(days=30, seed=11):
    rng, rows = random.Random(seed), []
    for day in range(days):
        for trigger, (per_day, model, median, outcomes) in TRIGGERS.items():
            for _ in range(per_day):
                outcome = rng.choices(list(outcomes), list(outcomes.values()))[0]
                heavy = 2.5 if outcome in ("no_pr", "closed") else 1.0
                total_in = int(rng.lognormvariate(0, 0.6) * median * heavy)
                rows.append({"day": day, "trigger": trigger, "model": model, "outcome": outcome,
                             "uncached": int(total_in * .08), "cache_write": int(total_in * .07),
                             "cache_read": int(total_in * .85), "output": int(total_in * .01)})
    return rows


def cost(r, cached=True):
    base, write, read, out = PRICE[r["model"]]
    if not cached:
        write = read = base
    return (r["uncached"] * base + r["cache_write"] * write + r["cache_read"] * read
            + r["output"] * out) / 1e6


def tokens(r):
    return r["uncached"] + r["cache_write"] + r["cache_read"]
