"""Two compaction strategies applied to a recorded StockRoom session, checked for
whether the user's constraints survive. Token counts are estimated as bytes / 4."""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1] / "stockroom-ch05"   # sh ../checkpoint.sh ch05
CONSTRAINTS = ["Do not change the schema", "Reuse release_stock"]


def msg(role, text, tool=None):
    return {"role": role, "text": text, "tool": tool}


SESSION = [
    msg("user", "Implement cancel_order per specs/cancel-order.md. "
        "Do not change the schema in inventory/db.py. Reuse release_stock."),
    msg("assistant", "Reading the inventory module first."),
    msg("tool", (ROOT / "inventory/stock.py").read_text(), tool="read_file"),
    msg("tool", (ROOT / "inventory/db.py").read_text(), tool="read_file"),
    msg("tool", (ROOT / "orders/place.py").read_text(), tool="read_file"),
    msg("assistant", "Plan: add orders/cancel.py with one transaction per call."),
    msg("tool", (ROOT / "orders/cancel.py").read_text(), tool="write_file"),
    msg("tool", "FAILED test_concurrent_cancels_release_once\n" + "E  assert 7 == 5\n" * 40,
        tool="run"),
    msg("assistant", "The second cancel releases stock again. Adding BEGIN IMMEDIATE."),
    msg("tool", "9 passed in 0.15s", tool="run"),
]


def tokens(messages) -> int:
    return sum(len(m["text"].encode()) // 4 + 1 for m in messages)


def keep_last(messages, k):
    """Drop everything except the last k messages."""
    return messages[-k:]


def mask_old_tool_output(messages, keep_recent):
    """Keep every user and assistant message; replace older tool output with a stub."""
    tool_idx = [i for i, m in enumerate(messages) if m["role"] == "tool"]
    old = set(tool_idx[:-keep_recent])
    return [msg("tool", f"[{m['tool']} output omitted, ~{tokens([m])} tokens]", m["tool"])
            if i in old else m for i, m in enumerate(messages)]


def report(name, messages):
    text = " ".join(m["text"] for m in messages)
    kept = [c for c in CONSTRAINTS if c in text]
    print(f"{name:<32}{tokens(messages):>6} tokens  constraints kept: {len(kept)}/{len(CONSTRAINTS)}")


if __name__ == "__main__":
    report("full history", SESSION)
    report("keep last 6 messages", keep_last(SESSION, 6))
    report("mask tool output, keep last 2", mask_old_tool_output(SESSION, 2))
