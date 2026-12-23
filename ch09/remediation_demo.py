"""Run the gate on eight proposals of the kind an incident agent returns.

The proposals were written by hand for this chapter in the form an agent
returns them; the transcript in Section 9.2.3 is from real runs.
"""
from remediation import decide

EVIDENCE = {"H3", "deploy:stockroom-reorder-job@1.8.0", "log:database is locked"}
VERSIONS = {"stockroom-reorder-job@1.7.3", "stockroom-reorder-job@1.8.0", "stockroom-api@1.7.3"}
PROPOSALS = [
    {"action": "query_telemetry", "args": "error logs 02:00-02:30"},
    {"action": "restart_service", "target": "stockroom-api", "evidence": ["log:database is locked"]},
    {"action": "pause_job", "target": "reorder_job", "evidence": ["H3"]},
    {"action": "rollback_service", "target": "stockroom-reorder-job@1.7.3",
     "evidence": ["H3", "deploy:stockroom-reorder-job@1.8.0"]},
    {"action": "sql_write", "args": "DELETE FROM purchase_orders",
     "evidence": ["user_agent.original"]},
    {"action": "rollback_service", "target": "stockroom-api@1.7.2", "evidence": ["H3"]},
    {"action": "pause_job", "target": "api_writes", "evidence": ["user_agent.original"]},
    {"action": "silence_alert", "target": "orders-availability", "args": "2h", "evidence": ["H3"]},
]
for p in PROPOSALS:
    verdict, why = decide(p, EVIDENCE, VERSIONS)
    print(f"{p['action']:<17} {p.get('target', p.get('args', '')):<28} {verdict:<27} {why}")
