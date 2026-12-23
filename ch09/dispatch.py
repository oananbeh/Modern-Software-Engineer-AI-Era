"""Decide which repository events start a background agent run.

The rules run before any model call, in the workflow's first step. They are
the background equivalent of the permission rules in Chapter 5.
"""
WRITERS = {"maintainer-a", "maintainer-b"}
ALLOWED_BOTS = set()                  # no bot may start a run
DAILY_RUNS, MAX_FIXES_PER_PR = 10, 2


def decide(e, state):
    actor = e["actor"]
    if actor.endswith("[bot]") and actor not in ALLOWED_BOTS:
        return "SKIP", "bot actor (loop guard)"
    if e["event"] == "schedule":
        return "RUN", "nightly check, read-only tools"
    if e["event"] == "issue_comment" and actor not in WRITERS:
        return "SKIP", f"{actor} lacks write access"
    if e["event"] == "issues" and e["label"] == "agent:ready":
        if actor not in WRITERS:
            return "SKIP", f"label added by {actor}, who lacks write access"
        if e["issue"] in state["open_agent_prs"]:
            return "SKIP", f"agent PR already open for #{e['issue']}"
        if state["runs_today"] >= DAILY_RUNS:
            return "DEFER", f"daily limit of {DAILY_RUNS} runs reached"
        return "RUN", f"issue #{e['issue']} to draft PR"
    if e["event"] == "workflow_run" and e["branch"].startswith("agent/"):
        if state["fix_attempts"].get(e["branch"], 0) >= MAX_FIXES_PER_PR:
            return "SKIP", f"{MAX_FIXES_PER_PR} CI-fix runs already spent on {e['branch']}"
        return "RUN", f"fix CI failure on {e['branch']}"
    return "SKIP", "no rule matches"


if __name__ == "__main__":
    state = {"open_agent_prs": {231}, "runs_today": 3, "fix_attempts": {"agent/issue-240": 2}}
    events = [
        {"event": "issues", "label": "agent:ready", "actor": "maintainer-a", "issue": 244},
        {"event": "issues", "label": "agent:ready", "actor": "drive-by-user", "issue": 245},
        {"event": "issue_comment", "actor": "drive-by-user", "issue": 245},
        {"event": "issues", "label": "agent:ready", "actor": "maintainer-b", "issue": 231},
        {"event": "schedule", "actor": "maintainer-a"},
        {"event": "workflow_run", "actor": "claude[bot]", "branch": "agent/issue-244"},
        {"event": "workflow_run", "actor": "maintainer-a", "branch": "agent/issue-240"},
        {"event": "workflow_run", "actor": "maintainer-a", "branch": "agent/issue-231"},
    ]
    for e in events:
        verdict, why = decide(e, state)
        what = e.get("label") or e.get("branch") or ""
        print(f"{e['event']:<14} {e['actor']:<14} {what:<16} {verdict:<6} {why}")
