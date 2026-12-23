"""Choose an oversight level per action class by comparing expected loss with review cost.

All inputs below are assumptions for StockRoom, stated so they can be argued
with. Change them and rerun.  python3 autonomy_cost.py
"""
REVIEW_PER_MIN = 1.50   # dollars per minute of developer attention (about $90/h)

# action class: (times per session, chance a given action is wrong,
#                cost if wrong and not caught, minutes to review one action, reversible?)
ACTIONS = {
    "read a file":                    (60, 0.020,     0.00, 0.10, True),
    "edit a file in the worktree":    (40, 0.050,     0.60, 0.50, True),
    "run tools.check":                (25, 0.001,     0.00, 0.10, True),
    "add a dependency":               (1,  0.100,    40.00, 3.00, True),
    "push to a shared branch":        (1,  0.050,    60.00, 2.00, False),
    "run a migration on staging DB":  (1,  0.050,   400.00, 5.00, False),
    "run a migration on prod DB":     (1,  0.050, 20000.00, 15.0, False),
}


def level(p: float, cost: float, review_min: float, reversible: bool) -> str:
    expected_loss = p * cost
    review = review_min * REVIEW_PER_MIN
    if not reversible and cost > 1000:
        return "person does it"          # never delegated, whatever the arithmetic says
    if expected_loss > review:
        return "approve each"
    return "auto" if reversible else "auto + audit log"


print(f"{'action':<31}{'n':>4}{'E[loss]/act':>13}{'review/act':>12}  level")
for name, (n, p, cost, minutes, rev) in ACTIONS.items():
    print(f"{name:<31}{n:>4}{p * cost:>13.2f}{minutes * REVIEW_PER_MIN:>12.2f}  "
          f"{level(p, cost, minutes, rev)}")

edits = ACTIONS["edit a file in the worktree"]
per_edit_review = edits[0] * edits[3] * REVIEW_PER_MIN
print(f"\napproving all {edits[0]} edits one by one: ${per_edit_review:.2f} of attention;"
      f" reviewing the final diff once (10 min): ${10 * REVIEW_PER_MIN:.2f}")
