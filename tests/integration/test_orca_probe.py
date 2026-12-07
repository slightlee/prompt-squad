"""Offline tests; mocked Orca receipts are not a live integration result."""
import copy
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from core.runtime import check_action, validate_root_task
from integrations.orca.cli import prepare, start, extract_report, QA


class ProbeTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.run = self.root / "run"
        self.bundle = prepare(self.root, self.run, QA)

    def test_real_registry_and_contract(self):
        self.assertIn("Prompt Squad", (self.run / "spec.md").read_text(encoding="utf-8"))
        self.assertEqual(self.bundle["task"]["data"]["owner_role_id"], QA)
        self.assertTrue(self.bundle["prompt_sha256"])
        with self.assertRaises(ValueError):
            check_action(self.bundle["policy"], "publish", self.root.as_uri())

    def test_unknown_role(self):
        with self.assertRaises(ValueError):
            prepare(self.root, self.root / "other", "unknown/role")
        self.assertFalse((self.root / "other").exists())

    def test_mismatched_policy(self):
        b = copy.deepcopy(self.bundle)
        b["task"]["data"]["policy_ref"] = "other"
        with self.assertRaises(ValueError):
            validate_root_task(*(b[k] for k in ("task", "event", "context", "policy", "budget")))

    @patch("integrations.orca.cli.invoke")
    def test_no_implicit_start(self, invoke):
        with self.assertRaises(ValueError):
            start("orca", self.run, False)
        invoke.assert_not_called()

    @patch("integrations.orca.cli.invoke")
    @patch("integrations.orca.cli.status")
    def test_native_start_once(self, status, invoke):
        status.return_value = {"appVersion": "1.4.294", "runtimeId": "test-runtime"}
        invoke.return_value = {"exit_code": 0, "response": {"ok": True, "result": {
            "state": "ready", "dispatchId": "d1", "taskId": "t1", "runId": "r1"}}}
        self.assertEqual(start("orca", self.run, True)["dispatchId"], "d1")
        self.assertIn("--spec-file", invoke.call_args.args[1])
        with self.assertRaises(ValueError):
            start("orca", self.run, True)
        self.assertEqual(invoke.call_count, 1)

    def report(self):
        native = {"dispatchId": "d1", "taskId": "t1", "runId": "r1"}
        show = {"dispatch": {"id": "d1", "taskId": "t1", "runId": "r1"}}
        data = {"task_id": self.bundle["task"]["data"]["task_id"], "nonce": self.bundle["nonce"],
                "observed": -1, "expected": 5, "summary": "subtract instead of add"}
        message = {"type": "worker_done", "run_id": "r1", "payload": json.dumps({
            "dispatchId": "d1", "taskId": "t1", "outcome": "succeeded"}), "body": json.dumps(data)}
        return native, show, {"messages": [message]}

    def test_result_contract_and_mismatches(self):
        native, show, mail = self.report()
        result = extract_report(native, show, mail, self.bundle)
        self.assertEqual(result["data"]["actor_id"], "orca:d1")
        self.assertTrue(result["data"]["unverified"])
        with self.assertRaises(ValueError):
            extract_report(native, show, {"messages": []}, self.bundle)
        wrong = copy.deepcopy(mail)
        body = json.loads(wrong["messages"][0]["body"])
        body["observed"] = 5
        wrong["messages"][0]["body"] = json.dumps(body)
        with self.assertRaises(ValueError):
            extract_report(native, show, wrong, self.bundle)
        show["dispatch"]["id"] = "wrong"
        with self.assertRaises(ValueError):
            extract_report(native, show, mail, self.bundle)


if __name__ == "__main__":
    unittest.main()
