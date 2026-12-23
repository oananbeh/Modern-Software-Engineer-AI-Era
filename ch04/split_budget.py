"""Billed input and peak context with and without a research subagent (Section 4.3.1).

All sizes are assumptions stated below, chosen to resemble the cancel_order session in
Chapter 3; change them to model your own sessions. Token counts only, no prices.
"""
PREFIX = 2_000          # system prompt, tool definitions, project instructions
READS = [1_200, 900, 1_500, 800, 2_400, 1_100, 700, 1_900]   # research: files read
NOTE = 450              # the research note a subagent returns
IMPL = [1_200, 1_800, 300, 1_800, 400]   # implementation: reads, edits, test runs
OUT = 150               # model output per call, resent on later calls


def session(results: list[int], prefix: int = PREFIX) -> tuple[int, int]:
    """Return (billed input over all calls, context size at the last call)."""
    billed, history = 0, 0
    for r in results:
        billed += prefix + history
        history += r + OUT
    return billed, prefix + history


one_billed, one_peak = session(READS + IMPL)
sub_billed, sub_peak = session(READS)                      # the subagent's own session
main_billed, main_peak = session([NOTE] + IMPL)            # main agent starts from the note
print(f"single agent:        billed {one_billed:7,}   context at last call {one_peak:6,}")
print(f"research subagent:   billed {sub_billed:7,}   context at last call {sub_peak:6,}")
print(f"main after handoff:  billed {main_billed:7,}   context at last call {main_peak:6,}")
print(f"split total:         billed {sub_billed + main_billed:7,}")
