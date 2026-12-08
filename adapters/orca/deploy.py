"""Orca BOT deployment assistant (Python 3.10+, standard library only)."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import unicodedata

ROOT = Path(__file__).resolve().parents[2]
SUPPORTED = "1.4.294"


def require(condition, message):
    if not condition:
        raise ValueError(message)


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def save_json(path, data):
    with path.open("x", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
        f.write("\n")


def key(name):
    return unicodedata.normalize("NFKC", name).casefold().strip()


def digest(data):
    return hashlib.sha256(data).hexdigest()


def catalog(root=ROOT):
    value = read_json(root / "core/registry.json")
    require(value["kind"] == "registry", "Invalid registry")
    roles, squads = {}, {}
    for role in value["data"]["roles"]:
        rid = role["role_id"]
        require(re.fullmatch(r"[a-z0-9-]+/[a-z0-9-]+", rid), "Invalid role ID")
        require(rid not in roles, "Duplicate role ID")
        path = (root / role["prompt_path"]).resolve(strict=True)
        require(path.is_relative_to(root.resolve()) and path.is_file(), "Invalid prompt path")
        data = path.read_bytes()
        require(bool(data.decode("utf-8-sig").strip()), "Empty prompt")
        roles[rid] = (role, data)
    for squad in value["data"]["squads"]:
        sid = squad["squad_id"]
        members = [squad["lead_role_id"], *squad["specialist_role_ids"]]
        require(sid not in squads and len(set(members)) == len(members), "Duplicate squad/member")
        require(all(r in roles and roles[r][0]["squad_id"] == sid for r in members), "Invalid squad membership")
        squads[sid] = squad
    return roles, squads


def selection(roles, squads, role=None, squad=None):
    require(bool(role) != bool(squad), "Select exactly one role or squad")
    if role:
        require(role in roles, "Unknown role: " + role)
        return [role]
    require(squad in squads, "Unknown squad: " + squad)
    entry = squads[squad]
    return [entry["lead_role_id"], *entry["specialist_role_ids"]]


def find_orca(value=None):
    if value:
        path = Path(value).expanduser().resolve(strict=True)
    else:
        default = Path(os.environ.get("LOCALAPPDATA", str(Path.home()))) / "Programs/orca/resources/bin/orca.exe"
        found = str(default) if os.name == "nt" and default.is_file() else shutil.which("orca")
        require(found, "Orca executable not found; provide --orca")
        path = Path(found).resolve(strict=True)
    require(path.is_file(), "Orca executable is not a file")
    if os.name == "nt":
        require(path.suffix.lower() == ".exe", "Select the actual orca.exe on Windows")
    return str(path)


def call(orca, args):
    p = subprocess.run([orca, *args, "--environment", "local", "--json"],
                       shell=False, capture_output=True, encoding="utf-8", timeout=60)
    try:
        raw = json.loads(p.stdout)
    except ValueError as e:
        raise ValueError("Orca returned non-JSON output: " + p.stderr[:400]) from e
    require(p.returncode == 0 and isinstance(raw, dict) and raw.get("ok") is True
            and isinstance(raw.get("result"), dict), "Orca rejected command: " + p.stderr[:400])
    return raw["result"]


def runtime(orca):
    r = call(orca, ["status"])["runtime"]
    require(r.get("state") == "ready" and r.get("reachable") is True, "Orca runtime is not ready")
    require(r.get("appVersion") == SUPPORTED, "This adapter targets Orca " + SUPPORTED)
    require(isinstance(r.get("runtimeId"), str) and r["runtimeId"], "Missing runtime ID")
    return r["runtimeId"]


def roster(orca):
    result = call(orca, ["bot", "list"])
    rows = result["bots"]
    require(isinstance(rows, list) and all(isinstance(b, dict) and isinstance(b.get("id"), str)
            and isinstance(b.get("name"), str) for b in rows), "Unrecognized Orca BOT roster")
    # The native roster can contain paired computers. A matching name is a conflict,
    # not proof of local ownership, role identity, or prompt equality.
    require(not result.get("unreachable"), "Some paired servers are unreachable; cannot check duplicates")
    return [{"id": b["id"], "name": b["name"]} for b in rows]


def make_plan(roles, squads, ids, squad, bots, bindings, runtime_id):
    require(set(bindings) <= set(ids), "Binding outside selection")
    require(len(set(bindings.values())) == len(bindings), "One BOT cannot bind to multiple selected roles")
    require(len({key(roles[r][0]["display_name"]) for r in ids}) == len(ids), "Duplicate target names")
    entries = []
    for rid in ids:
        role, data = roles[rid]
        name = role["display_name"]
        matches = [b for b in bots if key(b["name"]) == key(name)]
        if rid in bindings:
            matches = [b for b in bots if b["id"] == bindings[rid]]
            require(len(matches) == 1, "Binding must identify exactly one visible BOT: " + rid)
            state = "bound-by-owner"
        else:
            state = "review-existing" if matches else "missing"
        entries.append(dict(role_id=rid, name=name, prompt="roles/" + rid + "/SOUL.md",
                            sha256=digest(data), state=state, candidates=matches))
    return dict(format=1, platform="orca", version=SUPPORTED, runtime_id=runtime_id,
                squad=squad, group_name=squads[squad]["display_name"] if squad else None,
                roles=entries, roster=bots)


def instructions(plan):
    lines = ["# Prompt Squad · Orca 部署清单", "",
             "先核对已有 BOT（含别名），同名不等于已安装。不要重复创建、覆盖记忆或改变权限。",
             "缺失角色可从现有 BOT 的独立会话发起原生创建卡片；每张卡由用户确认。",
             "创建卡片只写入简短用途，不会安装完整提示词。创建后先完成原生首次启动，",
             "再由用户在对应 BOT 中配置下列完整 SOUL.md（或授权该 BOT 读取文件并更新自己的 SOUL.md）。",
             "保留原有安全约束、用户个性配置及 MEMORY.md；如有冲突，先审查差异，不直接覆盖。",
             "核对实际保存的内容，必要时开启新的 Home Chat 验证角色。不要执行业务任务或启用自动化。", "",
             "| 角色 | 状态 | 完整提示词 |", "| --- | --- | --- |"]
    for entry in plan["roles"]:
        lines.append("| " + entry["name"] + " | " + entry["state"] + " | [" + entry["role_id"]
                     + "](" + entry["prompt"] + ") |")
    if plan["group_name"]:
        lines += ["", "最后在 Orca 原生界面创建或复用群组「" + plan["group_name"] + "」，",
                  "将以上已核对角色加入群组；本工具不调用私有群组 RPC。"]
    lines += ["", "此清单不是安装成功回执，配置完成须实机确认。", ""]
    return "\n".join(lines)


def prepare(orca, role, squad, output, bind):
    roles, squads = catalog()
    ids = selection(roles, squads, role, squad)
    bindings = {}
    for pair in bind:
        rid, sep, bid = pair.partition("=")
        require(sep and rid and bid and rid not in bindings, "Use --bind ROLE_ID=BOT_ID once per role")
        bindings[rid] = bid
    runtime_id = runtime(orca)
    plan = make_plan(roles, squads, ids, squad, roster(orca), bindings, runtime_id)
    if output:
        out = Path(output).expanduser().resolve()
        out.mkdir(parents=True, exist_ok=False)
    else:
        out = Path(tempfile.mkdtemp(prefix="prompt-squad-orca-"))
    for entry in plan["roles"]:
        path = out / entry["prompt"]
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(roles[entry["role_id"]][1])
    save_json(out / "plan.json", plan)
    (out / "INSTALL.md").write_text(instructions(plan), encoding="utf-8")
    return {"directory": str(out), "plan": plan}


def propose(orca, directory, selected, all_missing, confirmed):
    require(confirmed, "Owner must explicitly approve native creation offers")
    require(bool(selected) != bool(all_missing), "Select --role or --all-missing")
    directory = Path(directory).resolve(strict=True)
    plan = read_json(directory / "plan.json")
    require(plan["format"] == 1 and plan["platform"] == "orca" and plan["version"] == SUPPORTED,
            "Unsupported deployment plan")
    require(runtime(orca) == plan["runtime_id"], "Orca runtime changed; prepare a fresh plan")
    roles, _ = catalog()
    entries = {e["role_id"]: e for e in plan["roles"]}
    require(len(entries) == len(plan["roles"]), "Duplicate plan role")
    ids = [rid for rid, e in entries.items() if e["state"] == "missing"] if all_missing else selected
    require(len(set(ids)) == len(ids), "Duplicate selection")
    # Validate everything before the first side effect.
    for rid in ids:
        require(rid in entries and rid in roles and entries[rid]["state"] == "missing",
                "Only missing roles from the reviewed plan can be proposed")
        entry = entries[rid]
        expected = "roles/" + rid + "/SOUL.md"
        require(entry["prompt"] == expected and entry["name"] == roles[rid][0]["display_name"]
                and entry["sha256"] == digest(roles[rid][1])
                and digest((directory / expected).read_bytes()) == entry["sha256"], "Plan/prompt changed; prepare again")
    journal = directory / "offers"
    journal.mkdir(exist_ok=True)
    results = []
    for rid in ids:
        entry = entries[rid]
        name = entry["name"]
        if any(key(b["name"]) == key(name) for b in roster(orca)):
            results.append({"role_id": rid, "state": "existing-review"})
            continue
        stem = rid.replace("/", "--")
        intent = journal / (stem + ".intent.json")
        require(not intent.exists(), "Offer already attempted; inspect Orca cards before a new plan: " + rid)
        save_json(intent, {"role_id": rid, "name": name, "runtime_id": plan["runtime_id"]})
        # Native caller identity is inherited; Orca itself refuses calls outside an eligible BOT chat.
        # Never set caller tokens, call private RPC, change permissions, or retry uncertain offers.
        result = call(orca, ["bot", "create", "--offer", "--name", name, "--purpose",
                             "Prompt Squad 专业角色：" + name + "。先由用户配置完整角色提示词，再执行工作。"])
        save_json(journal / (stem + ".receipt.json"), result)
        require(result.get("offered") is True, "Orca did not show a creation card; inspect receipt")
        results.append({"role_id": rid, "state": "offered-not-created"})
    return {"offers": results, "note": "Approve native cards; configure full SOUL.md and group using INSTALL.md."}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--orca", help="Absolute Orca executable; otherwise discover locally")
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("list", help="List roles and squads (offline)")
    prep = commands.add_parser("prepare", help="Inspect Orca and export a deployment plan")
    select = prep.add_mutually_exclusive_group(required=True)
    select.add_argument("--role")
    select.add_argument("--squad")
    prep.add_argument("--output", help="New directory; otherwise a temporary directory")
    prep.add_argument("--bind", action="append", default=[], help="ROLE_ID=BOT_ID (owner-confirmed alias)")
    offer = commands.add_parser("propose", help="Show creation cards from an actual BOT chat")
    offer.add_argument("--plan", required=True, help="Deployment directory containing plan.json")
    target = offer.add_mutually_exclusive_group(required=True)
    target.add_argument("--role", action="append")
    target.add_argument("--all-missing", action="store_true")
    offer.add_argument("--confirm-offers", action="store_true")
    args = parser.parse_args()
    try:
        if args.command == "list":
            roles, squads = catalog()
            result = {"roles": [r for r, _ in roles.values()], "squads": list(squads.values())}
        elif args.command == "prepare":
            result = prepare(find_orca(args.orca), args.role, args.squad, args.output, args.bind)
        else:
            result = propose(find_orca(args.orca), args.plan, args.role, args.all_missing, args.confirm_offers)
        print(json.dumps(result, ensure_ascii=False, indent=2))
    except (ValueError, KeyError, TypeError, OSError, subprocess.SubprocessError) as e:
        print("Deployment stopped: " + str(e), file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    # Windows pipes/terminals may otherwise use a legacy code page.
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
        sys.stderr.reconfigure(encoding="utf-8")
    raise SystemExit(main())
