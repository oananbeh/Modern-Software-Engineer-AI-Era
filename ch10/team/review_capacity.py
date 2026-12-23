"""Review capacity for a team adopting background agents (synthetic model).

Assumptions, to be replaced with a team's own measurements: 8 reviewers with
6 review hours a week each; a human pull request takes 0.75 h to review and an
agent pull request 1.0 h; humans open 30 pull requests a week; agent pull
requests ramp up as more people start runs. Arrivals are Poisson, seeded.
"""
import random

HOURS, HUMAN_H, AGENT_H, HUMANS = 8 * 6, 0.75, 1.0, 30
RAMP = [4, 8, 14, 20, 26, 32, 36, 40, 40, 40, 40, 40]   # mean agent PRs offered per week


def poisson(rng, lam):
    k, p, limit = 0, 1.0, pow(2.718281828, -lam)
    while True:
        p *= rng.random()
        if p <= limit:
            return k
        k += 1


def simulate(wip_cap=None, seed=11):
    rng, backlog_h, backlog_a, rows = random.Random(seed), 0, 0, []
    for week, lam in enumerate(RAMP, 1):
        h = poisson(rng, HUMANS)
        a = poisson(rng, lam)
        if wip_cap is not None:                 # dispatch rule: no new run past the cap
            a = max(0, min(a, wip_cap - backlog_a))
        backlog_h, backlog_a = backlog_h + h, backlog_a + a
        hours, done = HOURS, 0
        while hours > 0 and (backlog_h or backlog_a):  # first in, first out by kind share
            if backlog_h and (not backlog_a or rng.random() < backlog_h / (backlog_h + backlog_a)):
                if hours < HUMAN_H: break
                backlog_h, hours, done = backlog_h - 1, hours - HUMAN_H, done + 1
            else:
                if hours < AGENT_H: break
                backlog_a, hours, done = backlog_a - 1, hours - AGENT_H, done + 1
        waiting = backlog_h + backlog_a
        rows.append((week, h, a, done, waiting, 5 * waiting / max(done, 1)))
    return rows


if __name__ == "__main__":
    for label, cap in [("no limit on agent runs", None), ("at most 20 open agent PRs", 20)]:
        print(label)
        print(f"  {'week':>4} {'human':>6} {'agent':>6} {'reviewed':>9} {'waiting':>8} {'wait (days)':>12}")
        for w, h, a, d, q, days in simulate(cap):
            if w in (1, 4, 6, 8, 12):
                print(f"  {w:>4} {h:>6} {a:>6} {d:>9} {q:>8} {days:>12.1f}")
