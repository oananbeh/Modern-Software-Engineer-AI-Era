"""First step of the workflow: apply the rules of dispatch.py to the event. Exits 1 unless the verdict is RUN.

It runs inside GitHub Actions and needs the gh command. To use it, copy this file and dispatch.py to ci/ in your repository."""
import json, os, subprocess, sys
import dispatch
dispatch.WRITERS = {os.environ["GITHUB_REPOSITORY_OWNER"]}      # this repository has one maintainer, its owner
gh = lambda *a: json.loads(subprocess.run(["gh", *a], capture_output=True, text=True, check=True).stdout)
ev = json.load(open(sys.argv[1]))
prs = gh("pr", "list", "--state", "open", "--json", "headRefName")
today = gh("run", "list", "--workflow", "agent-issue.yml", "--created", ev["issue"]["updated_at"][:10], "--json", "databaseId")
state = {"open_agent_prs": {int(p["headRefName"].rsplit("-", 1)[1]) for p in prs if p["headRefName"].startswith("agent/issue-")},
         "runs_today": max(0, len(today) - 1), "fix_attempts": {}}
verdict, why = dispatch.decide({"event": "issues", "label": ev["label"]["name"], "actor": ev["sender"]["login"],
                                "issue": ev["issue"]["number"]}, state)
print(verdict, why); sys.exit(verdict != "RUN")
