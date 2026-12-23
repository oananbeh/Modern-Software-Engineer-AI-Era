"""Agent pull requests against one reviewer's hours (7.1.3). Every input is an assumption."""
REVIEW_HOURS = 5.0        # per week; about 12% of a 40-hour week
SETUP_MIN = 10            # per PR: read the brief, check out, run the check
LINES_PER_HOUR = 200      # careful reading of changed lines
PRS_PER_WEEK = 12         # two agents, six PRs each
LINES_PER_PR = 150


def minutes(lines: int) -> float:
    return SETUP_MIN + 60 * lines / LINES_PER_HOUR


def simulate(weeks: int, wip_limit: int | None) -> list[tuple[int, int, float]]:
    open_prs, rows = 0, []
    for week in range(1, weeks + 1):
        room = PRS_PER_WEEK if wip_limit is None else max(0, wip_limit - open_prs)
        open_prs += min(PRS_PER_WEEK, room)              # agents start only what fits
        reviewed = min(open_prs, int(REVIEW_HOURS * 60 // minutes(LINES_PER_PR)))
        open_prs -= reviewed
        wait_weeks = open_prs / reviewed if reviewed else float("inf")   # Little's law
        rows.append((week, open_prs, wait_weeks))
    return rows


print(f"demand {PRS_PER_WEEK * minutes(LINES_PER_PR) / 60:.1f} h/week, "
      f"capacity {REVIEW_HOURS:.1f} h/week, "
      f"{int(REVIEW_HOURS * 60 // minutes(LINES_PER_PR))} PRs/week reviewable")
for limit in (None, 6):
    print(f"\nWIP limit: {limit or 'none'}")
    print("week  open after review  wait for a new PR")
    for week, waiting, wait in simulate(8, limit):
        if week in (1, 2, 4, 8):
            print(f"{week:>4}  {waiting:>17}  {wait:>8.1f} weeks")
