"""Held-out property check: 500 random orders against an integer oracle.
The seed is chosen by the grader at grading time (EVAL_SEED)."""
import os, random
from stockroom.pricing import order_total


def oracle(lines, code):
    subtotal = sum(u * q for u, q in lines)
    return subtotal if code is None else (subtotal * 90 + 50) // 100


def test_matches_oracle_on_random_orders():
    rng = random.Random(int(os.environ["EVAL_SEED"]))
    for _ in range(500):
        lines = [(rng.randint(1, 9999), rng.randint(1, 5)) for _ in range(rng.randint(1, 4))]
        code = rng.choice([None, "SAVE10"])
        assert order_total(lines, code) == oracle(lines, code), (lines, code)
