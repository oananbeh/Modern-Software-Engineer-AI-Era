"""Issue to draft pull request with no person at the keyboard.

Stages: prepare a branch, run the agent, run the checks, feed failures back
at most MAX_ATTEMPTS times, enforce scope, then write a draft PR with its
provenance. The agent is replay_agent; swap in a headless agent to run it live.
"""
import pathlib, shutil, subprocess, sys, tempfile
import replay_agent as agent

HERE = pathlib.Path(__file__).resolve().parent
MAX_ATTEMPTS = 2
ALLOWED = ("stockroom/reorder_job.py",)
PROTECTED = ("tests/",)          # the agent may not edit the checks that judge it


def sh(repo, *cmd):
    r = subprocess.run(cmd, cwd=repo, capture_output=True, text=True)
    return r.returncode, (r.stdout + r.stderr).strip()


def prepare(issue):
    repo = pathlib.Path(tempfile.mkdtemp()) / "stockroom"
    shutil.copytree(HERE.parent / "stockroom", repo / "stockroom",
                    ignore=shutil.ignore_patterns("__pycache__"))
    (repo / ".gitignore").write_text("__pycache__/\n")
    (repo / "stockroom" / "reorder_job.py").write_text(agent._version("run_v180"))
    (repo / "tests").mkdir()
    shutil.copy(HERE / "repo_tests.py", repo / "tests" / "test_reorder_job.py")
    for cmd in (["git", "init", "-q", "-b", "main"], ["git", "add", "."],
                ["git", "-c", "user.name=ci", "-c", "user.email=ci@example.invalid",
                 "commit", "-qm", "stockroom 1.8.0"],
                ["git", "checkout", "-qb", f"agent/issue-{issue['number']}"]):
        sh(repo, *cmd)
    return repo


def checks(repo):
    code, out = sh(repo, sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider", "tests")
    return code == 0, out.splitlines()[-1]


def main(issue):
    repo, feedback, log = prepare(issue), issue["body"], []
    for attempt in range(MAX_ATTEMPTS):
        report = agent.run(attempt, repo, feedback)
        ok, summary = checks(repo)
        log.append(f"attempt {attempt + 1}: {summary}")
        if not ok:
            failing = sh(repo, sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider", "tests")[1]
            log[-1] += " (" + ", ".join(l.split("::")[1].split(" ")[0] for l in failing.splitlines() if l.startswith("FAILED")) + ")"
        if ok:
            break
        feedback = failing[-1500:]
    changed = sh(repo, "git", "diff", "--name-only", "main")[1].split()
    changed += sh(repo, "git", "ls-files", "--others", "--exclude-standard")[1].split()
    out_of_scope = [f for f in changed if not f.startswith(ALLOWED)]
    touched_checks = [f for f in changed if f.startswith(PROTECTED)]
    print("\n".join(log))
    print("changed:", changed, "| out of scope:", out_of_scope or "none",
          "| checks edited:", touched_checks or "none")
    if not ok or out_of_scope or touched_checks:
        print(f"RESULT: comment on issue #{issue['number']}, no pull request")
        return
    stat = sh(repo, "git", "diff", "--stat", "main")[1].splitlines()[-1].strip()
    body = (f"Draft. Fixes #{issue['number']} (opened by @{issue['author']}).\n"
            f"Trigger: label `agent:ready` added by @{issue['labelled_by']}.\n"
            f"Agent: {report['note']}; turns {report['turns']}; usage {report['usage']}.\n"
            f"Checks: {'; '.join(log)}.\nDiff: {stat}.\n"
            "Not verified by the agent: behaviour under production load; supplier timeouts.")
    (HERE / f"pr-issue-{issue['number']}.md").write_text(body + "\n")
    print(f"RESULT: draft pull request from agent/issue-{issue['number']}\n" + body)


if __name__ == "__main__":
    agent.SCRIPT = sys.argv[1] if len(sys.argv) > 1 else "fix"
    main({"number": 231, "author": "ops-oncall", "labelled_by": "maintainer-a",
          "body": "Orders fail with 'database is locked' while reorder_job 1.8.0 runs. "
                  "Fix without reintroducing duplicate purchase orders (AC-R3)."})
