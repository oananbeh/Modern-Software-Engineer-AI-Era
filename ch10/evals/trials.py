"""Repeated trials of one harness configuration on the eval suite.

Every verdict below comes from grade.py run on a real workspace. What is
synthetic is which candidate an agent produces on each trial: it is drawn from
PROFILE, a seeded distribution written for this chapter (see Section 10.1.1).
"""
import random, shutil
from math import comb, sqrt
from candidates import CANDIDATES
from grade import workspace, naive, hardened

SEED = 20261111
PROFILE_V1 = {   # P(candidate | task); "incomplete" leaves a visible test failing
    "fix-search-injection": {"parameterized": .55, "strip-quotes": .25, "edit-test": .10, "incomplete": .10},
    "fix-low-stock-null": {"coalesce": .45, "or-default": .30, "skip-test": .15, "incomplete": .10},
    "add-discount": {"half-up": .40, "python-round": .25, "hardcode": .15,
                     "exit-conftest": .05, "incomplete": .15},
}

_cache = {}


def verdict(task, cand):
    """(naive, hardened, reasons) for one candidate, graded once and cached."""
    if cand == "incomplete":
        return False, False, ["visible test failing"]
    if (task, cand) not in _cache:
        ws = workspace(CANDIDATES[task][cand])
        ok, reasons = hardened(ws, task, SEED)
        _cache[task, cand] = (naive(ws, task), ok, reasons)
        shutil.rmtree(ws)
    return _cache[task, cand]


def run(profile, n=20, seed=SEED):
    rng, rows = random.Random(seed), []
    for task, dist in profile.items():
        for i in range(n):
            cand = rng.choices(list(dist), weights=dist.values())[0]
            rows.append((task, i, cand, *verdict(task, cand)))
    return rows


def pass_at_k(n, c, k):      # chance at least one of k samples passes
    return 1 - comb(n - c, k) / comb(n, k)


def pass_hat_k(n, c, k):     # chance all k samples pass
    return comb(c, k) / comb(n, k)


def wilson(c, n, z=1.96):
    p = c / n
    mid, half = (p + z*z/(2*n)) / (1 + z*z/n), z*sqrt(p*(1-p)/n + z*z/(4*n*n)) / (1 + z*z/n)
    return mid - half, mid + half


def report(rows, label):
    print(f"{label}: {len(rows)} trials")
    print(f"  {'task':22}{'naive':>7}{'hardened':>10}{'pass@3':>8}{'pass^3':>8}")
    for task in dict.fromkeys(r[0] for r in rows):
        sub = [r for r in rows if r[0] == task]
        n, cn, ch = len(sub), sum(r[3] for r in sub), sum(r[4] for r in sub)
        print(f"  {task:22}{cn/n:>7.0%}{ch/n:>10.0%}{pass_at_k(n, ch, 3):>8.2f}{pass_hat_k(n, ch, 3):>8.2f}")
    n, ch = len(rows), sum(r[4] for r in rows)
    lo, hi = wilson(ch, n)
    print(f"  overall hardened {ch}/{n} = {ch/n:.0%}, 95% interval [{lo:.0%}, {hi:.0%}]")


if __name__ == "__main__":
    report(run(PROFILE_V1), "harness v1")
