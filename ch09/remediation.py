"""A remediation gate between an incident agent's proposals and production.

The catalog lists every action the agent may name. Anything outside it is
refused. Each catalog entry has a tier, an undo, and a check that decides
whether the action worked; the gate, not the agent, applies the tier.
"""
CATALOG = {
    "query_telemetry":   {"tier": 0, "undo": None, "verify": None},
    "run_repro_sandbox": {"tier": 0, "undo": None, "verify": None},
    "pause_job":         {"tier": 1, "undo": "resume_job",
                          "verify": "short-window burn rate below 1 for 15 minutes"},
    "rollback_service":  {"tier": 1, "undo": "redeploy previous version",
                          "verify": "short-window burn rate below 1 for 15 minutes"},
}
FORBIDDEN = ("sql_write", "silence_alert", "edit_slo", "delete_data", "force_push")
TIER_RULE = {0: "run now", 1: "run after on-call approval"}
UNTRUSTED_EVIDENCE = ("user_agent.original", "note", "customer")


def decide(proposal, known_evidence, known_versions):
    action, cites = proposal["action"], proposal.get("evidence", [])
    if action in FORBIDDEN or action not in CATALOG:
        return "REFUSE", f"{action} is {'forbidden' if action in FORBIDDEN else 'not in the catalog'}"
    bad = [c for c in cites if c.startswith(UNTRUSTED_EVIDENCE)]
    if bad:
        return "REFUSE", f"cites caller-controlled field {bad[0]} as evidence"
    missing = [c for c in cites if c not in known_evidence]
    if missing:
        return "REFUSE", f"cites evidence that does not exist: {missing[0]}"
    if action == "rollback_service" and proposal["target"] not in known_versions:
        return "REFUSE", f"no deploy of {proposal['target']} in history"
    entry = CATALOG[action]
    note = f"; undo: {entry['undo']}; verify: {entry['verify']}" if entry["tier"] else ""
    return TIER_RULE[entry["tier"]].upper(), f"tier {entry['tier']}{note}"
