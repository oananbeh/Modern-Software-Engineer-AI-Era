"""Estimate what an agent session on StockRoom costs when the harness resends the
whole history on every model call. Token counts are estimated as bytes / 4; use the
provider's token-counting endpoint for exact numbers.

Prices: Claude Opus 5.5, $4 input / $20 output per million tokens; cache write 1.25x
and cache read 0.05x of input (Claude Platform Docs, pricing and prompt caching pages,
accessed 2026-11-08)."""
import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1] / "stockroom-ch05"   # sh ../checkpoint.sh ch05
PRICE_IN, PRICE_OUT, CACHE_WRITE, CACHE_READ = 4.0, 20.0, 1.25, 0.05
OUT_PER_TURN = 400                       # assumed model output per call, tokens


def est(text: str) -> int:
    return math.ceil(len(text.encode()) / 4)


def read(rel: str) -> str:
    return (ROOT / rel).read_text()


TOOLS = [{"name": n, "description": d, "input_schema": {"type": "object",
          "properties": {"path": {"type": "string"}, "text": {"type": "string"}}}}
         for n, d in [("read_file", "Read a file in the repository."),
                      ("write_file", "Create or replace a file."),
                      ("edit_file", "Replace one exact string in a file."),
                      ("run", "Run a shell command in the repository root.")]]
SYSTEM = "You are a coding agent working in the StockRoom repository. " * 20
FIXED = {"system prompt": est(SYSTEM), "tool definitions": est(json.dumps(TOOLS)),
         "spec": est(read("specs/cancel-order.md"))}
# Each turn appends one tool result to the history (what the agent read or ran).
TURNS = [("read inventory/stock.py", est(read("inventory/stock.py"))),
         ("read inventory/db.py", est(read("inventory/db.py"))),
         ("read orders/place.py", est(read("orders/place.py"))),
         ("read tests/conftest.py", est(read("tests/conftest.py"))),
         ("write orders/cancel.py", est(read("orders/cancel.py"))),
         ("run pytest (failing)", 1800), ("edit orders/cancel.py", 150),
         ("run pytest (passing)", 120)]


def session_cost(cached: bool) -> tuple[int, float]:
    prefix, billed_in, dollars = sum(FIXED.values()), 0, 0.0
    history = added = 0                  # tokens after the prefix; tokens new since last call
    for _, result in TURNS:
        call_in = prefix + history
        billed_in += call_in
        if cached:                       # the previous call's prefix is read from cache
            reused = call_in - added if history else 0
            dollars += (reused * CACHE_READ + (call_in - reused) * CACHE_WRITE) * PRICE_IN / 1e6
        else:
            dollars += call_in * PRICE_IN / 1e6
        dollars += OUT_PER_TURN * PRICE_OUT / 1e6
        added = result + OUT_PER_TURN
        history += added
    return billed_in, dollars


if __name__ == "__main__":
    for name, n in FIXED.items():
        print(f"{name:<26}{n:>7,} tokens (sent on every call)")
    for name, n in TURNS:
        print(f"{name:<26}{n:>7,} tokens")
    total_new = sum(FIXED.values()) + sum(n + OUT_PER_TURN for _, n in TURNS)
    print(f"\ndistinct tokens in the session: {total_new:,}")
    for cached in (False, True):
        billed, cost = session_cost(cached)
        print(f"{'with' if cached else 'without'} prompt caching: "
              f"{billed:,} input tokens over {len(TURNS)} calls, ${cost:.3f}")
