"""Compare agent runs with and without a spec. Standard library only.

    python3 spec_effect.py runs.csv"""
import csv
import random
import statistics
import sys
from math import comb

TOTAL = 9                                   # acceptance tests in test_cancel_order.py


def load(path):
    rows = [r for r in csv.DictReader(l for l in open(path) if not l.startswith("#"))]
    by = {}
    for r in rows:
        by.setdefault(r["condition"], []).append(r)
    return by


def fisher_two_sided(a, b, c, d):
    """Exact test on the 2x2 table [[a, b], [c, d]]."""
    n, row1, col1 = a + b + c + d, a + b, a + c
    p = lambda x: comb(col1, x) * comb(n - col1, row1 - x) / comb(n, row1)
    observed = p(a)
    lo, hi = max(0, row1 + col1 - n), min(row1, col1)
    return sum(p(x) for x in range(lo, hi + 1) if p(x) <= observed + 1e-12)


def bootstrap_diff(x, y, reps=10_000, seed=7):
    rng, diffs = random.Random(seed), []
    for _ in range(reps):
        diffs.append(statistics.mean(rng.choices(y, k=len(y))) -
                     statistics.mean(rng.choices(x, k=len(x))))
    diffs.sort()
    return diffs[int(0.025 * reps)], diffs[int(0.975 * reps)]


if __name__ == "__main__":
    data = load(sys.argv[1])
    base, spec = data["one_line"], data["spec"]
    full = {k: [int(r["acceptance_passed"]) == TOTAL for r in v] for k, v in data.items()}
    for k, v in data.items():
        print(f"{k:<9} all-pass {sum(full[k])}/{len(v)}  "
              f"median input tokens {statistics.median(int(r['input_tokens']) for r in v):>9,.0f}  "
              f"median review min {statistics.median(int(r['review_minutes']) for r in v):>4.1f}")
    a, c = sum(full["spec"]), sum(full["one_line"])
    p = fisher_two_sided(a, len(spec) - a, c, len(base) - c)
    lo, hi = bootstrap_diff([float(x) for x in full["one_line"]], [float(x) for x in full["spec"]])
    print(f"difference in all-pass rate: {a/len(spec) - c/len(base):+.2f}, "
          f"95% bootstrap interval [{lo:+.2f}, {hi:+.2f}], Fisher exact p = {p:.3f}")
