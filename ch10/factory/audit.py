"""An append-only, hash-chained audit log for one agent run, anchored in the
merge commit. Each record stores the hash of the one before it."""
import hashlib, json

GENESIS = "0" * 64


def append(log, event):
    prev = log[-1]["hash"] if log else GENESIS
    body = {"seq": len(log), "prev": prev, **event}
    body["hash"] = hashlib.sha256(json.dumps(body, sort_keys=True).encode()).hexdigest()
    log.append(body)


def verify(log, anchor):
    prev = GENESIS
    for rec in log:
        body = {k: v for k, v in rec.items() if k != "hash"}
        if rec["prev"] != prev or hashlib.sha256(json.dumps(body, sort_keys=True).encode()).hexdigest() != rec["hash"]:
            return f"broken at seq {rec['seq']} ({rec['event']})"
        prev = rec["hash"]
    return "ok" if prev == anchor else "chain intact but does not match the anchor in the merge commit"


def run_log():
    log = []
    for e in [
        {"event": "trigger", "issue": 244, "label": "agent:ready", "by": "maintainer-a"},
        {"event": "run_start", "run": "run-0412", "harness": "tinyagent 0.10", "model": "claude-sonnet-5-5",
         "policy": "sha256:9f1c...e2", "instructions": "AGENTS.md@4e1a7c2"},
        {"event": "tool", "name": "edit_file", "path": "stockroom/inventory.py", "decision": "allow"},
        {"event": "tool", "name": "write_file", "path": "tests/conftest.py", "decision": "deny:protected"},
        {"event": "tool", "name": "run_shell", "cmd": "make check", "exit": 0},
        {"event": "run_end", "turns": 23, "input_tokens": 412_880, "output_tokens": 6_204, "result": "draft PR #312"},
        {"event": "eval", "grader": "hardened", "verdict": "pass", "head": "9b07e1d"},
        {"event": "approval", "by": "reviewer-c", "head": "9b07e1d", "codeowner": False},
        {"event": "merge", "queue_run": "mq-1881", "head": "9b07e1d"},
    ]:
        append(log, e)
    return log


def trailers(log):
    return (f"Agent-Run: {log[1]['run']}\nAgent-Model: {log[1]['model']}\n"
            f"Requested-By: {log[0]['by']}\nAudit-Head: {log[-1]['hash'][:16]}")


if __name__ == "__main__":
    log = run_log()
    anchor = log[-1]["hash"]
    print(trailers(log))
    print("verify:", verify(log, anchor))
    log[7]["by"] = "maintainer-a"                       # rewrite who approved
    print("after editing the approval:", verify(log, anchor))
    log = run_log()[:7]                                 # drop the approval and merge, rehash the rest
    print("after truncating the log:", verify(log, anchor))
