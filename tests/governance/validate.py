"""Static governance contract tests; never grants permission or calls a platform."""
import copy
import json
from datetime import datetime, timedelta, timezone
from pathlib import Path
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from jsonschema import Draft202012Validator, ValidationError

ROOT = Path(__file__).resolve().parents[2]
EXTERNAL = {"write-external", "merge", "deploy", "publish", "delete-external"}
DELIVERY = EXTERNAL - {"write-external"}
ACTIVE = {"scheduled", "event-driven", "conditional", "feedback"}
TRIGGER_CAP = dict(zip(sorted(ACTIVE), ["conditional-trigger", "event-trigger", "feedback-trigger", "scheduled-trigger"]))
BASE_CAPS = {"agent-execution", "permission-enforcement", "durable-state", "atomic-budget", "stop-control"}
NOW = datetime(2026, 12, 7, 10, 5, tzinfo=timezone.utc)


def load(path):
    return json.loads((ROOT / path).read_text(encoding="utf-8"))


def require(ok, message):
    if not ok:
        raise ValueError(message)


def instant(value):
    return datetime.fromisoformat(value.replace("Z", "+00:00"))


def record(kind, data):
    return {"schema_version": "0.1.0", "kind": kind, "data": data}


def index(records, kind, field):
    items = [r["data"] for r in records if r["kind"] == kind]
    table = {r[field]: r for r in items}
    require(len(table) == len(items), f"Duplicate {kind} identifier")
    return table


def pair(rule):
    return rule["action"], rule["resource_ref"]


def supports(provider, required, environment):
    require(provider["environment_ref"] == environment, "Wrong provider environment")
    capabilities = {c["capability"]: c for c in provider["capabilities"]}
    require(all(c in capabilities and capabilities[c]["status"] == "supported" and capabilities[c]["evidence_refs"] for c in required), "Capability not verified in synthetic inputs")


def check_config(records, roles):
    budgets = index(records, "budget", "budget_ref")
    policies = index(records, "policy", "policy_ref")
    triggers = index(records, "trigger", "trigger_id")
    providers = index(records, "provider", "provider_id")
    gates = index(records, "gate", "gate_id")
    index(records, "approval", "approval_id")
    index(records, "audit", "audit_id")
    for policy in policies.values():
        require(policy["budget_ref"] in budgets, "Unknown policy budget")
        require(set(policy["role_ids"]) <= roles.keys(), "Unknown policy role")
        for rule in policy["allowed"] + policy["denied"]:
            require(not any(c in rule["resource_ref"] for c in "*?[]"), "Resource must be exact, not wildcard")
    for trigger in triggers.values():
        policy = policies[trigger["policy_ref"]]
        require(trigger["project_id"] == policy["project_id"] and trigger["role_id"] in policy["role_ids"], "Trigger outside policy scope")
        require(trigger["budget_ref"] == policy["budget_ref"], "Trigger budget mismatch")
        if trigger["type"] == "scheduled":
            schedule = trigger["schedule"]
            require(len(schedule["cron"].split()) == 5, "Expected five cron fields; provider must validate semantics")
            try:
                ZoneInfo(schedule["timezone"])
            except ZoneInfoNotFoundError as exc:
                raise ValueError("Unknown schedule time zone") from exc
        if trigger["enabled"]:
            require(policy["enabled"], "Disabled policy")
            require(trigger["type"] not in ACTIVE or policy["autonomy_level"] != "L0", "L0 cannot activate autonomous trigger")
    for provider in providers.values():
        require(len({c["capability"] for c in provider["capabilities"]}) == len(provider["capabilities"]), "Duplicate capability")
    for gate in gates.values():
        policy = policies[gate["policy_ref"]]
        require(gate["project_id"] == policy["project_id"], "Gate project mismatch")
        require(set(gate["required_verifier_roles"]) <= set(policy["role_ids"]), "Verifier outside policy")
        require(all("independent-verification" in roles[r]["capabilities"] for r in gate["required_verifier_roles"]), "Unqualified verifier")
    return budgets, policies, triggers, providers, gates


def check_task(task, policy, budget):
    require(policy["enabled"] and task["policy_ref"] == policy["policy_ref"], "Missing or disabled policy")
    require(task["project_id"] == policy["project_id"] and task["owner_role_id"] in policy["role_ids"], "Task outside policy scope")
    require(task["budget_ref"] == policy["budget_ref"] == budget["budget_ref"], "Task budget mismatch")
    require(task["attempt"] <= budget["max_attempts"], "Attempt limit")
    require(task["deadline_at"] is None or NOW < instant(task["deadline_at"]), "Task deadline elapsed")


def check_event(trigger, policy, provider, event, *, environment, seen, last_run=None, condition_met=False, stopped=False):
    require(trigger["enabled"] and policy["enabled"] and not stopped, "Trigger disabled or stopped")
    require(trigger["type"] in ACTIVE and policy["autonomy_level"] != "L0", "Active trigger not authorized")
    require(trigger["policy_ref"] == policy["policy_ref"] and trigger["project_id"] == policy["project_id"] and trigger["role_id"] in policy["role_ids"] and trigger["budget_ref"] == policy["budget_ref"], "Trigger policy mismatch")
    supports(provider, BASE_CAPS | {TRIGGER_CAP[trigger["type"]]}, environment)
    require(event["project_id"] == trigger["project_id"] and event["trigger"] == trigger["type"], "Event project or type mismatch")
    require(event["source_ref"] == trigger["source_ref"] and event["subject_ref"] == trigger["subject_ref"], "Event source or subject mismatch")
    require(not trigger["event_types"] or event["event_type"] in trigger["event_types"], "Event not subscribed")
    occurred, received = instant(event["occurred_at"]), instant(event["received_at"])
    require(occurred <= received <= NOW and NOW - occurred <= timedelta(seconds=trigger["max_event_age_seconds"]), "Stale or future event")
    require(trigger["type"] != "feedback" or event["root_task_id"] is not None, "Feedback lacks root")
    require(trigger["type"] != "conditional" or condition_met, "Condition not established")
    key = (event["project_id"], event["source_ref"], event["dedup_key"])
    require(key not in seen or NOW - seen[key] >= timedelta(seconds=trigger["dedup_window_seconds"]), "Duplicate event")
    require(last_run is None or NOW - last_run >= timedelta(seconds=trigger["cooldown_seconds"]), "Trigger cooldown")


def check_budget(budget, usage, reserve):
    limits = {"duration_seconds": "max_duration_seconds", "tokens": "max_tokens", "cost_micros": "max_cost_micros", "concurrency": "max_concurrency"}
    require(usage.keys() == reserve.keys() == limits.keys(), "Unknown budget dimension")
    for k, limit in limits.items():
        require(type(usage[k]) is int and type(reserve[k]) is int and min(usage[k], reserve[k]) >= 0, "Unknown or negative usage")
        require(usage[k] + reserve[k] <= budget[limit], f"Budget exhausted: {k}")


def check_action(task, policy, provider, action, resource, *, environment, actor_authorized, scope_allowed, ancestor_allowed, manual_root, stopped=False):
    require(policy["enabled"] and not stopped and task["policy_ref"] == policy["policy_ref"], "Execution not enabled")
    require(task["project_id"] == policy["project_id"] and task["owner_role_id"] in policy["role_ids"], "Role outside policy")
    require(actor_authorized and scope_allowed and ancestor_allowed, "Effective permission missing")
    require((action, resource) in {pair(x) for x in policy["allowed"]} and (action, resource) not in {pair(x) for x in policy["denied"]}, "Default deny or explicit deny")
    level = policy["autonomy_level"]
    require(level != "L0" or manual_root, "L0 requires manual root")
    require(level != "L1" or action in {"read", "paid-call"}, "L1 discovery only")
    require(level not in {"L1", "L2"} or action not in DELIVERY, "Level prohibits delivery")
    caps = set(BASE_CAPS)
    if action in {"execute-isolated", "write-isolated"}:
        caps.add("isolated-execution")
    if action in EXTERNAL:
        caps |= {"approval-enforcement", "idempotent-delivery"}
    if action in DELIVERY:
        caps.add("independent-verification")
    supports(provider, caps, environment)


def check_approval(task, policy, approval, decision, action, resource, actor, artifacts):
    expected = {"project_id": task["project_id"], "task_id": task["task_id"], "task_revision": task["revision"], "attempt": task["attempt"], "policy_ref": policy["policy_ref"], "role_id": task["owner_role_id"], "actor_id": actor, "action": action, "resource_ref": resource}
    require(all(approval[k] == v for k, v in expected.items()), "Approval binding mismatch")
    require(approval["status"] == "approved" and approval["authority_ref"] in policy["approval_authority_refs"], "Approval not valid")
    require(instant(approval["issued_at"]) <= NOW < instant(approval["expires_at"]), "Approval expired or not yet valid")
    require(set(approval["artifact_ids"]) == set(artifacts), "Approval artifact mismatch")
    require(decision["decision_id"] == approval["decision_id"] and decision["kind"] == "approval" and decision["status"] == "approved", "Trusted decision absent or not approved")
    require(decision["project_id"] == task["project_id"] and decision["task_id"] == task["task_id"] and decision["attempt"] == task["attempt"] and decision["action"] == action and decision["authority_ref"] == approval["authority_ref"], "Decision binding mismatch")
    require(decision["expires_at"] is not None and instant(decision["decided_at"]) <= instant(approval["issued_at"]) and instant(approval["expires_at"]) <= instant(decision["expires_at"]), "Decision validity mismatch")
    require(set(decision["artifact_ids"]) == set(artifacts) and bool(decision["basis_refs"]), "Decision evidence mismatch")


def check_gate(task, policy, gate, result, checks, artifacts, action, *, external_gate_passed):
    require(task["status"] in {"awaiting-approval", "delivering"}, "Wrong delivery state")
    require(gate["project_id"] == task["project_id"] and gate["policy_ref"] == policy["policy_ref"] and action in gate["actions"], "No matching quality gate")
    require(external_gate_passed and gate["require_external_gate"], "External gate not passed")
    require(result["project_id"] == task["project_id"] and result["task_id"] == task["task_id"] and result["attempt"] == task["attempt"] and result["role_id"] == task["owner_role_id"] and result["outcome"] == "succeeded" and not result["unverified"], "Current execution not ready")
    require(bool(artifacts) and set(result["artifact_ids"]) == set(artifacts), "Wrong output version")
    required = {x["check_id"] for x in task["acceptance"]}
    for role in gate["required_verifier_roles"]:
        matching = [v for v in checks if v["verifier_role_id"] == role and v["task_id"] == task["task_id"] and v["attempt"] == task["attempt"] and v["project_id"] == task["project_id"]]
        require(bool(matching), "Missing independent verifier")
        # Conservative: unresolved failure in this attempt requires a new attempt.
        for v in matching:
            require(v["verifier_role_id"] != result["role_id"] and v["verifier_actor_id"] != result["actor_id"], "Self verification")
            require(v["outcome"] == "pass" and set(v["artifact_ids"]) == set(artifacts) and instant(v["checked_at"]) >= instant(result["finished_at"]), "Stale or failed verification")
            require({c["check_id"] for c in v["checks"]} == required and len(v["checks"]) == len(required) and all(c["outcome"] == "pass" and c["evidence_artifact_ids"] for c in v["checks"]), "Acceptance incomplete")


def check_retry(audit, key, *, reconciled_no_effect=False):
    previous = [a for a in audit if a["idempotency_key"] == key]
    require(not any(a["outcome"] == "succeeded" for a in previous), "Operation already succeeded")
    require(not previous or (reconciled_no_effect and all(a["outcome"] in {"reserved", "unknown", "failed", "denied"} for a in previous)), "Reconcile external result before retry")


def main():
    schema = load("core/schemas/governance.schema.json")
    old_schema = load("core/schemas/collaboration.schema.json")
    for s in (schema, old_schema):
        Draft202012Validator.check_schema(s)
    validator = Draft202012Validator(schema, format_checker=Draft202012Validator.FORMAT_CHECKER)
    old_validator = Draft202012Validator(old_schema, format_checker=Draft202012Validator.FORMAT_CHECKER)
    registry = load("core/registry.json")
    old_validator.validate(registry)
    roles = {r["role_id"]: r for r in registry["data"]["roles"]}
    records = load("tests/governance/fixtures.json")["records"]
    for rec in records:
        validator.validate(rec)
    budgets, policies, triggers, providers, gates = check_config(records, roles)
    budget = budgets["fixture:bounded"]
    scenarios = load("tests/contracts/fixtures.json")["scenarios"]
    task_count = 0
    for scenario in scenarios:
        for rec in scenario["records"]:
            old_validator.validate(rec)
            if rec["kind"] == "task":
                task = copy.deepcopy(rec["data"])
                # Existing fixtures deliberately use a dummy policy reference.
                # Bind a copy to the matching synthetic policy, never rewrite the old fixture.
                task["policy_ref"] = task["project_id"] + "/policy"
                old_validator.validate(record("task", task))
                check_task(task, policies[task["policy_ref"]], budget)
                task_count += 1
    print(f"PASS {len(records)} governance records; {len(roles)} roles; {task_count} existing tasks compatible with resolved synthetic policies")
    p = copy.deepcopy(policies["demo-sw/policy"])
    t = copy.deepcopy(triggers["demo-sw/schedule"])
    provider = copy.deepcopy(providers["fixture:provider"])
    for capability in provider["capabilities"]:
        capability.update(status="supported", evidence_refs=["fixture:simulated-probe"])
    validator.validate(record("provider", provider))
    environment = provider["environment_ref"]
    p["autonomy_level"] = "L2"
    t["enabled"] = True
    event = dict(next(r["data"] for r in scenarios[0]["records"] if r["kind"] == "event"), trigger="scheduled", source_ref=t["source_ref"], subject_ref=t["subject_ref"])
    old_validator.validate(record("event", event))
    check_event(t, p, provider, event, environment=environment, seen={})
    key = (event["project_id"], event["source_ref"], event["dedup_key"])
    usage = {"duration_seconds": 0, "tokens": 0, "cost_micros": 0, "concurrency": 0}
    reservation = {"duration_seconds": 60, "tokens": 100, "cost_micros": 1000, "concurrency": 1}
    check_budget(budget, usage, reservation)
    sw = scenarios[0]["records"]
    task = dict(next(r["data"] for r in sw if r["kind"] == "task" and r["data"]["task_id"] == "demo-sw/repair"), policy_ref=p["policy_ref"])
    result = next(r["data"] for r in sw if r["kind"] == "result" and r["data"]["task_id"] == task["task_id"])
    verifications = [r["data"] for r in sw if r["kind"] == "verification"]
    decision = dict(next(r["data"] for r in sw if r["kind"] == "decision"), status="approved", authority_ref="fixture:owner", expires_at="2026-12-07T11:00:00Z")
    old_validator.validate(record("decision", decision))
    p["autonomy_level"] = "L3"
    resource = "fixture:demo-sw"
    p["allowed"].append({"action": "merge", "resource_ref": resource})
    actor, artifacts = result["actor_id"], result["artifact_ids"]
    approval = {"approval_id": "fixture:approval", "project_id": task["project_id"], "task_id": task["task_id"], "task_revision": task["revision"], "attempt": task["attempt"], "policy_ref": p["policy_ref"], "role_id": task["owner_role_id"], "actor_id": actor, "action": "merge", "resource_ref": resource, "artifact_ids": artifacts, "decision_id": decision["decision_id"], "authority_ref": decision["authority_ref"], "issued_at": "2026-12-07T10:01:00Z", "expires_at": "2026-12-07T10:30:00Z", "status": "approved"}
    validator.validate(record("approval", approval))
    gate = gates["demo-sw/gate"]
    action_args = dict(environment=environment, actor_authorized=True, scope_allowed=True, ancestor_allowed=True, manual_root=False)
    check_task(task, p, budget)
    check_action(task, p, provider, "merge", resource, **action_args)
    check_approval(task, p, approval, decision, "merge", resource, actor, artifacts)
    check_gate(task, p, gate, result, verifications, artifacts, "merge", external_gate_passed=True)
    audit = {"audit_id": "fixture:audit", "project_id": task["project_id"], "task_id": task["task_id"], "attempt": task["attempt"], "actor_id": actor, "action": "merge", "resource_ref": resource, "idempotency_key": "fixture:merge-once", "occurred_at": "2026-12-07T10:05:00Z", "outcome": "unknown", "external_ref": None, "evidence_refs": []}
    validator.validate(record("audit", audit))
    check_retry([], audit["idempotency_key"])
    check_retry([audit], audit["idempotency_key"], reconciled_no_effect=True)
    print("PASS synthetic trigger, budget reservation, scoped approval, independent delivery gate, recovery checks (no real execution)")
    tests = []
    def reject(name, callback):
        tests.append((name, callback))
    reject("unknown schema version", lambda: validator.validate(dict(records[0], schema_version="99.0.0")))
    reject("negative budget", lambda: validator.validate(record("budget", dict(budget, max_tokens=-1))))
    reject("schedule missing", lambda: validator.validate(record("trigger", dict(t, schedule=None))))
    reject("evidence-free supported capability", lambda: validator.validate(record("provider", dict(provider, capabilities=[dict(provider["capabilities"][0], evidence_refs=[])]))))
    reject("gate cannot disable external checks", lambda: validator.validate(record("gate", dict(gate, require_external_gate=False))))
    reject("unknown policy role", lambda: check_config([record("policy", dict(p, role_ids=["core/unknown"])), record("budget", budget)], roles))
    reject("wrong trigger budget", lambda: check_config([record("policy", p), record("budget", budget), record("trigger", dict(t, budget_ref="wrong"))], roles))
    reject("wildcard permission", lambda: check_config([record("policy", dict(p, allowed=[{"action": "read", "resource_ref": "*"}])), record("budget", budget)], roles))
    reject("unqualified verifier", lambda: check_config([record("policy", p), record("budget", budget), record("gate", dict(gate, required_verifier_roles=[task["owner_role_id"]]))], roles))
    reject("disabled trigger", lambda: check_event(dict(t, enabled=False), p, provider, event, environment=environment, seen={}))
    reject("manual-only autonomy", lambda: check_event(t, dict(p, autonomy_level="L0"), provider, event, environment=environment, seen={}))
    reject("unknown platform capability", lambda: check_event(t, p, providers["fixture:provider"], event, environment=environment, seen={}))
    reject("wrong environment", lambda: check_event(t, p, provider, event, environment="fixture:other", seen={}))
    reject("untrusted source mismatch", lambda: check_event(t, p, provider, dict(event, source_ref="other"), environment=environment, seen={}))
    reject("stale event", lambda: check_event(t, p, provider, dict(event, occurred_at="2026-12-06T10:00:00Z"), environment=environment, seen={}))
    reject("duplicate event", lambda: check_event(t, p, provider, event, environment=environment, seen={key: NOW}))
    reject("cooldown", lambda: check_event(t, p, provider, event, environment=environment, seen={}, last_run=NOW))
    reject("stop control", lambda: check_event(t, p, provider, event, environment=environment, seen={}, stopped=True))
    reject("cost exhaustion", lambda: check_budget(budget, dict(usage, cost_micros=budget["max_cost_micros"]), reservation))
    reject("concurrency exhaustion", lambda: check_budget(budget, dict(usage, concurrency=budget["max_concurrency"]), reservation))
    reject("unknown usage", lambda: check_budget(budget, dict(usage, tokens=None), reservation))
    reject("attempt exhaustion", lambda: check_task(dict(task, attempt=budget["max_attempts"]+1), p, budget))
    reject("unlisted external action", lambda: check_action(task, p, provider, "deploy", resource, **action_args))
    reject("explicit deny overrides allow", lambda: check_action(task, dict(p, denied=[{"action":"merge", "resource_ref":resource}]), provider, "merge", resource, **action_args))
    reject("ancestor restriction", lambda: check_action(task, p, provider, "merge", resource, **dict(action_args, ancestor_allowed=False)))
    reject("L2 cannot publish or merge", lambda: check_action(task, dict(p, autonomy_level="L2"), provider, "merge", resource, **action_args))
    reject("wrong resource", lambda: check_action(task, p, provider, "merge", "fixture:other", **action_args))
    reject("approval revoked", lambda: check_approval(task, p, dict(approval, status="revoked"), decision, "merge", resource, actor, artifacts))
    reject("approval expired", lambda: check_approval(task, p, dict(approval, expires_at="2026-12-07T10:03:00Z"), decision, "merge", resource, actor, artifacts))
    reject("approval stale revision", lambda: check_approval(dict(task, revision=2), p, approval, decision, "merge", resource, actor, artifacts))
    reject("approval actor mismatch", lambda: check_approval(task, p, approval, decision, "merge", resource, "actor:other", artifacts))
    reject("approval wrong resource", lambda: check_approval(task, p, approval, decision, "merge", "fixture:other", actor, artifacts))
    reject("approval wrong output", lambda: check_approval(task, p, approval, decision, "merge", resource, actor, ["demo-sw/new-patch"]))
    reject("model proposal not authorization", lambda: check_approval(task, p, approval, dict(decision, status="proposed"), "merge", resource, actor, artifacts))
    reject("external gate failed", lambda: check_gate(task, p, gate, result, verifications, artifacts, "merge", external_gate_passed=False))
    reject("missing independent review", lambda: check_gate(task, p, gate, result, [], artifacts, "merge", external_gate_passed=True))
    reject("self verification", lambda: check_gate(task, p, gate, result, [dict(verifications[0], verifier_actor_id=actor)], artifacts, "merge", external_gate_passed=True))
    reject("stale verification attempt", lambda: check_gate(task, p, gate, result, [dict(verifications[0], attempt=2)], artifacts, "merge", external_gate_passed=True))
    reject("unresolved verification failure", lambda: check_gate(task, p, gate, result, verifications+[dict(verifications[0], outcome="fail")], artifacts, "merge", external_gate_passed=True))
    reject("unknown delivery result", lambda: check_retry([audit], audit["idempotency_key"]))
    reject("already delivered", lambda: check_retry([dict(audit, outcome="succeeded")], audit["idempotency_key"], reconciled_no_effect=True))
    for name, callback in tests:
        try:
            callback()
        except (ValidationError, ValueError, KeyError):
            print(f"PASS reject: {name}")
        else:
            raise AssertionError(f"Invalid case accepted: {name}")
    print(f"PASS {len(tests)} rejection cases; static governance checks only")


if __name__ == "__main__":
    main()
