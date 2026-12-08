import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from adapters.orca import deploy as d


class DeploymentTests(unittest.TestCase):
    def setUp(self):
        self.roles, self.squads = d.catalog()

    def test_registry_and_all_roles(self):
        self.assertEqual(len(self.roles), 13)
        self.assertEqual(len(self.squads), 2)
        for squad in self.squads:
            self.assertEqual(len(d.selection(self.roles, self.squads, squad=squad)), 6)
        self.assertEqual(d.selection(self.roles, self.squads, role="core/squad-orchestrator"),
                         ["core/squad-orchestrator"])

    def test_unknown_role(self):
        with self.assertRaises(ValueError):
            d.selection(self.roles, self.squads, role="not-found")

    def test_existing_name_and_alias(self):
        ids = d.selection(self.roles, self.squads, squad="software-development")
        bots = [{"id": "a", "name": self.roles[ids[0]][0]["display_name"]},
                {"id": "b", "name": "My QA"}]
        plan = d.make_plan(self.roles, self.squads, ids, "software-development", bots,
                           {ids[-1]: "b"}, "runtime")
        self.assertEqual(plan["roles"][0]["state"], "review-existing")
        self.assertEqual(plan["roles"][-1]["state"], "bound-by-owner")
        self.assertEqual(sum(e["state"] == "missing" for e in plan["roles"]), 4)

    def test_invalid_binding(self):
        rid = "core/squad-orchestrator"
        with self.assertRaises(ValueError):
            d.make_plan(self.roles, self.squads, [rid], None, [], {rid: "missing"}, "runtime")

    @patch.object(d, "runtime", return_value="runtime")
    @patch.object(d, "roster", return_value=[])
    def test_prepare_preserves_exact_prompts(self, roster, runtime):
        with tempfile.TemporaryDirectory() as tmp:
            output = Path(tmp) / "new"
            result = d.prepare("orca", None, "software-development", str(output), [])
            for entry in result["plan"]["roles"]:
                self.assertEqual((output / entry["prompt"]).read_bytes(),
                                 self.roles[entry["role_id"]][1])
            self.assertTrue((output / "INSTALL.md").is_file())
            with self.assertRaises(FileExistsError):
                d.prepare("orca", None, "software-development", str(output), [])

    @patch.object(d, "runtime", return_value="runtime")
    @patch.object(d, "roster", return_value=[])
    @patch.object(d, "call", return_value={"offered": True})
    def test_native_offer_once(self, call, roster, runtime):
        with tempfile.TemporaryDirectory() as tmp:
            rid = "software-development/qa-engineer"
            output = Path(tmp) / "new"
            d.prepare("orca", rid, None, str(output), [])
            with self.assertRaises(ValueError):
                d.propose("orca", output, [rid], False, False)
            call.assert_not_called()
            result = d.propose("orca", output, [rid], False, True)
            self.assertEqual(result["offers"][0]["state"], "offered-not-created")
            self.assertEqual(call.call_args.args[1][:3], ["bot", "create", "--offer"])
            with self.assertRaises(ValueError):
                d.propose("orca", output, [rid], False, True)
            call.assert_called_once()

    @patch.object(d, "runtime", return_value="runtime")
    @patch.object(d, "roster", return_value=[])
    @patch.object(d, "call")
    def test_tamper_and_existing_recheck(self, call, roster, runtime):
        with tempfile.TemporaryDirectory() as tmp:
            rid = "software-development/qa-engineer"
            output = Path(tmp) / "new"
            result = d.prepare("orca", rid, None, str(output), [])
            entry = result["plan"]["roles"][0]
            path = output / entry["prompt"]
            path.write_text("tampered", encoding="utf-8")
            with self.assertRaises(ValueError):
                d.propose("orca", output, [rid], False, True)
            path.write_bytes(self.roles[rid][1])
            roster.return_value = [{"id": "new", "name": entry["name"]}]
            result = d.propose("orca", output, [rid], False, True)
            self.assertEqual(result["offers"][0]["state"], "existing-review")
            call.assert_not_called()

    @patch.object(d, "runtime", return_value="runtime")
    @patch.object(d, "roster", return_value=[])
    @patch.object(d, "call", side_effect=ValueError("unknown outcome"))
    def test_uncertain_offer_is_not_retried(self, call, roster, runtime):
        with tempfile.TemporaryDirectory() as tmp:
            rid = "software-development/qa-engineer"
            output = Path(tmp) / "new"
            d.prepare("orca", rid, None, str(output), [])
            for _ in range(2):
                with self.assertRaises(ValueError):
                    d.propose("orca", output, [rid], False, True)
            call.assert_called_once()


if __name__ == "__main__":
    unittest.main()
