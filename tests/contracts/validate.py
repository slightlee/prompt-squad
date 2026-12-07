"""Validate draft collaboration records and synthetic snapshot invariants.

Requires jsonschema with format support. This is not a runtime policy engine.
"""
import copy
import json
from pathlib import Path

from jsonschema import Draft202012Validator, ValidationError

ROOT = Path(__file__).resolve().parents[2]


def load(path):
    return json.loads((ROOT / path).read_text(encoding="utf-8"))


def require(condition, message):
    if not condition:
        raise ValueError(message)


def index(items, key):
    output = {item[key]: item for item in items}
    require(len(output) == len(items), f"Duplicate {key}")
    return output


def validate_registry(registry):
    roles = index(registry["data"]["roles"], "role_id")
    squads = index(registry["data"]["squads"], "squad_id")
    globals_ = [r for r in roles.values() if r["role_type"] == "global-orchestrator"]
    require(len(globals_) == 1, "Expected one global orchestrator")
    for rid, role in roles.items():
        if role["role_type"] == "global-orchestrator":
            require(role["squad_id"] is None and rid.startswith("core/"), "Invalid global scope")
        else:
            sid = role["squad_id"]
            require(sid in squads and rid.startswith(sid + "/"), "Invalid role scope")
    for sid, squad in squads.items():
        lead = roles[squad["lead_role_id"]]
        require(lead["squad_id"] == sid and lead["role_type"] == "domain-orchestrator", "Invalid lead")
        members = {r["role_id"] for r in roles.values() if r["squad_id"] == sid and r["role_type"] == "specialist"}
        require(set(squad["specialist_role_ids"]) == members, "Invalid membership")
        leads = [r for r in roles.values() if r["squad_id"] == sid and r["role_type"] == "domain-orchestrator"]
        require(len(leads) == 1, "Expected one domain orchestrator per squad")
    return roles


def validate_snapshot(records, roles):
    kinds = ("event", "context", "task", "artifact", "result", "verification", "decision")
    tables = {kind: index([r["data"] for r in records if r["kind"] == kind], kind + "_id") for kind in kinds}
    events, contexts, tasks, artifacts, results, verifications, decisions = (tables[k] for k in kinds)
    project_ids = {r["data"]["project_id"] for r in records}
    require(len(project_ids) == 1, "Snapshot crosses project boundaries")
    event_keys = {(e["source_ref"], e["dedup_key"]) for e in events.values()}
    require(len(event_keys) == len(events), "Duplicate event")
    for event in events.values():
        if event["root_task_id"] is not None:
            root = tasks[event["root_task_id"]]
            require(root["parent_task_id"] is None and root["root_task_id"] == root["task_id"], "Event root is not a root task")
    for context in contexts.values():
        require(set(context["fact_artifact_ids"]) <= artifacts.keys(), "Missing context artifact")
        require(set(context["decision_ids"]) <= decisions.keys(), "Missing context decision")

    def acyclic(edges):
        visiting, done = set(), set()

        def visit(node):
            require(node not in visiting, "Task cycle")
            if node in done:
                return
            visiting.add(node)
            for other in edges(node):
                visit(other)
            visiting.remove(node)
            done.add(node)

        for node in tasks:
            visit(node)

    for tid, task in tasks.items():
        owner = roles[task["owner_role_id"]]
        require(owner["squad_id"] == task["squad_id"], "Owner squad mismatch")
        require(task["event_id"] in events, "Missing source event")
        require(contexts[task["context_id"]]["revision"] == task["context_revision"], "Context revision mismatch")
        root = tasks[task["root_task_id"]]
        require(root["parent_task_id"] is None and root["root_task_id"] == root["task_id"], "Invalid task root")
        parent_id = task["parent_task_id"]
        if parent_id is None:
            require(tid == task["root_task_id"], "Root ID mismatch")
        else:
            parent = tasks[parent_id]
            require(parent["root_task_id"] == task["root_task_id"], "Parent root mismatch")
            parent_role = roles[parent["owner_role_id"]]
            valid_route = (parent_role["role_type"] == "global-orchestrator" and owner["role_type"] == "domain-orchestrator") or (parent_role["role_type"] == "domain-orchestrator" and owner["role_type"] == "specialist" and parent_role["squad_id"] == owner["squad_id"])
            require(valid_route, "Invalid team delegation")
        require(set(task["dependency_task_ids"]) <= tasks.keys(), "Missing dependency")
        require(set(task["input_artifact_ids"]) <= artifacts.keys(), "Missing task input")
        require(len({c["check_id"] for c in task["acceptance"]}) == len(task["acceptance"]), "Duplicate acceptance check")
        for aid in task["input_artifact_ids"]:
            require(task["owner_role_id"] in artifacts[aid]["access_scope"], "Input role lacks access scope")
        if task["status"] in {"ready", "running", "verifying", "awaiting-approval", "delivering", "completed"}:
            require(all(tasks[d]["status"] == "completed" for d in task["dependency_task_ids"]), "Unmet dependency")
    acyclic(lambda tid: tasks[tid]["dependency_task_ids"])
    acyclic(lambda tid: [tasks[tid]["parent_task_id"]] if tasks[tid]["parent_task_id"] else [])
    attempts = {}
    for result in results.values():
        task = tasks[result["task_id"]]
        key = (result["task_id"], result["attempt"])
        require(key not in attempts, "Duplicate result attempt")
        attempts[key] = result
        require(result["attempt"] <= task["attempt"] and result["role_id"] == task["owner_role_id"], "Invalid result owner or attempt")
        for aid in result["artifact_ids"]:
            art = artifacts[aid]
            require((art["producer_task_id"], art["producer_attempt"]) == key, "Artifact producer mismatch")
    for aid, art in artifacts.items():
        producer = attempts[(art["producer_task_id"], art["producer_attempt"])]
        require(aid in producer["artifact_ids"], "Unrecorded artifact")
        require(set(art["access_scope"]) <= roles.keys(), "Unknown artifact access role")
    for task in tasks.values():
        for aid in task["input_artifact_ids"]:
            art = artifacts[aid]
            require(attempts[(art["producer_task_id"], art["producer_attempt"])]["outcome"] == "succeeded", "Input from unsuccessful execution")
    for verification in verifications.values():
        task = tasks[verification["task_id"]]
        execution = attempts[(task["task_id"], verification["attempt"])]
        reviewer = roles[verification["verifier_role_id"]]
        require(verification["attempt"] <= task["attempt"], "Invalid verification attempt")
        require(verification["verifier_actor_id"] != execution["actor_id"] and verification["verifier_role_id"] != execution["role_id"], "Self verification")
        require("independent-verification" in reviewer["capabilities"], "Reviewer lacks verification capability")
        require(set(verification["artifact_ids"]) == set(execution["artifact_ids"]), "Verification artifact mismatch")
        checks = index(verification["checks"], "check_id")
        required = {c["check_id"] for c in task["acceptance"]}
        require(checks.keys() <= required, "Unknown verification check")
        for aid in verification["artifact_ids"]:
            require(reviewer["role_id"] in artifacts[aid]["access_scope"], "Reviewer lacks artifact access")
        for check in checks.values():
            for aid in check["evidence_artifact_ids"]:
                require(reviewer["role_id"] in artifacts[aid]["access_scope"], "Reviewer lacks evidence access")
            if check["outcome"] == "pass":
                require(bool(check["evidence_artifact_ids"]), "Pass without evidence")
        if verification["outcome"] == "pass":
            require(execution["outcome"] == "succeeded" and checks.keys() == required and all(c["outcome"] == "pass" for c in checks.values()), "False verification pass")
    for decision in decisions.values():
        task = tasks[decision["task_id"]]
        require(decision["attempt"] <= task["attempt"], "Invalid decision attempt")
        require(set(decision["artifact_ids"]) <= artifacts.keys(), "Missing decision artifact")
        if decision["kind"] == "approval" and decision["status"] == "approved":
            require(decision["attempt"] == task["attempt"] and decision["expires_at"] is not None, "Stale or unbounded approval")
            require(bool(decision["basis_refs"]), "Approval lacks basis")


def main():
    schema = load("core/schemas/collaboration.schema.json")
    Draft202012Validator.check_schema(schema)
    validator = Draft202012Validator(schema, format_checker=Draft202012Validator.FORMAT_CHECKER)
    registry = load("core/registry.json")
    validator.validate(registry)
    roles = validate_registry(registry)
    fixtures = load("tests/contracts/fixtures.json")["scenarios"]
    for scenario in fixtures:
        for record in scenario["records"]:
            validator.validate(record)
        validate_snapshot(scenario["records"], roles)
        print(f"PASS {scenario['name']}: {len(scenario['records'])} records")

    def reject(name, callback):
        try:
            callback()
        except (ValidationError, ValueError, KeyError):
            print(f"PASS reject: {name}")
        else:
            raise AssertionError(f"Invalid case accepted: {name}")

    def mutate(kind, change):
        records = copy.deepcopy(fixtures[0]["records"])
        change(next(r["data"] for r in records if r["kind"] == kind), records)
        for record in records:
            validator.validate(record)
        validate_snapshot(records, roles)

    reject("unsupported schema version", lambda: validator.validate({**registry, "schema_version": "99.0.0"}))
    reject("invalid status", lambda: mutate("task", lambda t, _: t.update(status="unknown")))
    reject("unknown field", lambda: mutate("task", lambda t, _: t.update(admin=True)))
    reject("invalid timestamp", lambda: mutate("event", lambda e, _: e.update(occurred_at="yesterday")))
    reject("duplicate event", lambda: mutate("event", lambda e, rs: rs.append({"schema_version": "0.1.0", "kind": "event", "data": {**e, "event_id": "duplicate"}})))
    reject("missing input artifact", lambda: mutate("task", lambda t, _: t.update(input_artifact_ids=["missing"])))
    reject("unknown owner", lambda: mutate("task", lambda t, _: t.update(owner_role_id="software-development/unknown")))
    reject("owner squad mismatch", lambda: mutate("task", lambda t, _: t.update(squad_id="content-creation")))
    reject("dependency cycle", lambda: mutate("task", lambda t, _: t.update(dependency_task_ids=[t["task_id"]], status="completed")))
    reject("invalid root", lambda: mutate("task", lambda t, _: t.update(root_task_id="missing")))
    reject("self verification", lambda: mutate("verification", lambda v, _: v.update(verifier_actor_id="actor:software-development/software-engineer")))
    reject("wrong verification artifact", lambda: mutate("verification", lambda v, _: v.update(artifact_ids=["demo-sw/repro-evidence"])))
    reject("pass without evidence", lambda: mutate("verification", lambda v, _: v["checks"][0].update(evidence_artifact_ids=[])))
    reject("false verification pass", lambda: mutate("verification", lambda v, _: v["checks"][0].update(outcome="fail")))
    reject("unbounded approval", lambda: mutate("decision", lambda d, _: d.update(status="approved")))
    reject("invalid delegation", lambda: mutate("task", lambda t, _: t.update(owner_role_id="software-development/product-manager")))
    reject("context revision mismatch", lambda: mutate("task", lambda t, _: t.update(context_revision=2)))
    reject("unmet dependency", lambda: mutate("task", lambda t, _: t.update(dependency_task_ids=["demo-sw/repair"])))
    reject("future verification attempt", lambda: mutate("verification", lambda v, _: v.update(attempt=2)))
    reject("missing approval artifact", lambda: mutate("decision", lambda d, _: d.update(artifact_ids=["missing"])))
    duplicate = copy.deepcopy(registry)
    duplicate["data"]["roles"].append(duplicate["data"]["roles"][0])
    reject("duplicate registry role", lambda: validate_registry(duplicate))
    print(f"PASS registry: {len(roles)} roles, {len(registry['data']['squads'])} squads; 21 rejection cases")


if __name__ == "__main__":
    main()
