"""Small executable helpers for the draft contracts; no platform dependencies."""
import hashlib
import json
from pathlib import Path

from jsonschema import Draft202012Validator, ValidationError

ROOT = Path(__file__).resolve().parents[1]


def read(path):
    return json.loads(Path(path).read_text(encoding="utf-8-sig"))


def write(path, value):
    with Path(path).open("x", encoding="utf-8") as stream:
        json.dump(value, stream, ensure_ascii=False, indent=2)
        stream.write("\n")


def record(kind, data):
    return {"schema_version": "0.1.0", "kind": kind, "data": data}


def validate(value, *, governance=False):
    name = "governance" if governance else "collaboration"
    schema = read(ROOT / "core" / "schemas" / (name + ".schema.json"))
    Draft202012Validator(schema, format_checker=Draft202012Validator.FORMAT_CHECKER).validate(value)
    return value["data"]


def require(condition, message):
    if not condition:
        raise ValueError(message)


def role(role_id):
    registry = read(ROOT / "core" / "registry.json")
    data = validate(registry)
    matches = [r for r in data["roles"] if r["role_id"] == role_id]
    require(len(matches) == 1, "Unknown or duplicate role: " + role_id)
    entry = matches[0]
    path = (ROOT / entry["prompt_path"]).resolve()
    require(ROOT.resolve() in path.parents and path.is_file(), "Invalid prompt path")
    raw = path.read_bytes()
    return entry, raw.decode("utf-8"), hashlib.sha256(raw).hexdigest()


def validate_root_task(task, event, context, policy, budget):
    t, e, c = [validate(x) for x in (task, event, context)]
    p, b = [validate(x, governance=True) for x in (policy, budget)]
    r, _, _ = role(t["owner_role_id"])
    require(t["squad_id"] == r["squad_id"], "Wrong squad")
    require(t["task_id"] == t["root_task_id"] and t["parent_task_id"] is None, "Root task only")
    require(t["project_id"] == e["project_id"] == c["project_id"] == p["project_id"], "Project mismatch")
    require(t["event_id"] == e["event_id"] and e["root_task_id"] == t["task_id"], "Event mismatch")
    require(t["context_id"] == c["context_id"] and t["context_revision"] == c["revision"], "Context mismatch")
    require(t["policy_ref"] == p["policy_ref"] and t["budget_ref"] == p["budget_ref"] == b["budget_ref"], "Unresolved policy or budget")
    require(p["enabled"] and t["owner_role_id"] in p["role_ids"], "Role not allowed")
    require(e["trigger"] == "manual" and p["autonomy_level"] == "L0", "Manual L0 only")
    require(t["status"] == "ready" and t["attempt"] == t["revision"] == 1, "Fresh ready task only")
    require(not t["dependency_task_ids"] and not t["input_artifact_ids"], "No unresolved inputs")
    require(len({a["check_id"] for a in t["acceptance"]}) == len(t["acceptance"]), "Duplicate acceptance check")
    return t


def check_action(policy, action, resource):
    p = validate(policy, governance=True)
    pair = {"action": action, "resource_ref": resource}
    require(p["enabled"] and pair in p["allowed"] and pair not in p["denied"], "Action not allowed: " + action)


def validate_result(task, result, actor_id):
    t, r = validate(task), validate(result)
    for key in ("task_id", "project_id", "attempt"):
        require(t[key] == r[key], "Result mismatch: " + key)
    require(r["role_id"] == t["owner_role_id"] and r["actor_id"] == actor_id, "Result identity mismatch")
    return r
