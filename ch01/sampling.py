"""Temperature and nucleus (top-p) sampling over one next-token step (Listing 1.2).

The logits are invented for illustration: they stand for a model's scores
for what follows `conn.execute(` inside search_products.
"""
import numpy as np

CANDIDATES = ['sql, (f"%{term}%",)', 'sql', 'f"SELECT', '"SELECT', 'query']
LOGITS = np.array([3.1, 2.6, 2.2, 1.0, -0.5])


def probs(logits: np.ndarray, temperature: float) -> np.ndarray:
    z = logits / temperature
    z = z - z.max()              # numerical stability
    e = np.exp(z)
    return e / e.sum()


def top_p(p: np.ndarray, threshold: float) -> np.ndarray:
    order = np.argsort(p)[::-1]
    keep = order[: np.searchsorted(np.cumsum(p[order]), threshold) + 1]
    q = np.zeros_like(p)
    q[keep] = p[keep]
    return q / q.sum()


if __name__ == "__main__":
    for t in (0.2, 0.7, 1.0, 1.5):
        p = probs(LOGITS, t)
        row = "  ".join(f"{c[:10]:>10}={x:.2f}" for c, x in zip(CANDIDATES, p))
        print(f"T={t:<4} {row}")
    q = top_p(probs(LOGITS, 1.0), 0.9)
    print("top_p=0.9 at T=1.0 keeps:", [c for c, x in zip(CANDIDATES, q) if x > 0])
    rng = np.random.default_rng(seed=7)
    draws = rng.choice(len(CANDIDATES), size=1000, p=probs(LOGITS, 1.0))
    unsafe = np.isin(draws, [2]).mean()
    print(f"1000 draws at T=1.0: f-string SQL chosen {unsafe:.1%} of the time")
