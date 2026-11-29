import importlib.util
import json
import os
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch


path = Path(__file__).resolve().parents[2] / ".github/scripts/calendar_audit.py"
spec = importlib.util.spec_from_file_location("calendar_audit", path)
audit = importlib.util.module_from_spec(spec)
spec.loader.exec_module(audit)


def load_training_report(metric):
    return json.loads((audit.TRAINING_REPORTS / f"{metric}.report.json").read_text(encoding="utf-8"))


class CalendarAuditTest(unittest.TestCase):
    def test_workflow_copies_the_training_report_and_extracts_its_finding(self):
        for metric in ("largest-contentful-paint", "total-blocking-time"):
            with self.subTest(metric=metric), TemporaryDirectory() as temp:
                with patch.dict(os.environ, {"RUNNER_TEMP": temp, "AUDIT_REPORT": metric}), \
                        patch.object(sys, "argv", ["calendar_audit.py", "prepare"]):
                    audit.main()

                original = audit.TRAINING_REPORTS / f"{metric}.report.json"
                copied = Path(temp) / "lighthouse/training.report.json"
                self.assertEqual(copied.read_bytes(), original.read_bytes())
                evidence = json.loads((Path(temp) / "calendar-lighthouse-evidence.json").read_text())
                self.assertTrue(evidence["training"])
                self.assertEqual(evidence["kind"], metric)
    def test_same_metric_matches_and_another_metric_creates_issue(self):
        report = audit.summarize(load_training_report("largest-contentful-paint"))
        new_report = audit.summarize(load_training_report("total-blocking-time"))
        issue = {"number": 42, "html_url": "https://example/issues/42",
                 "body": audit.issue_marker(report)}
        with patch.object(audit.subprocess, "run") as api:
            api.return_value.stdout = json.dumps([[issue]])
            existing = audit.find_issue(report, "owner/repo")
            self.assertEqual(existing["number"], 42)
            self.assertIsNone(audit.find_issue(new_report, "owner/repo"))

        with patch.object(audit, "gh", return_value="https://example/issues/43") as gh:
            run = "https://example/run/1"
            result = audit.publish(report, "owner/repo", run, existing, "LCP", "Measure again")
            self.assertEqual(result["decision"], "duplicate")
            gh.assert_not_called()
            result = audit.publish(new_report, "owner/repo", run, None, "TBT", "Profile scripts")
            self.assertEqual(result["decision"], "created")
            self.assertIn("Учебная находка", gh.call_args.kwargs["body"])
            self.assertIn(run, gh.call_args.kwargs["body"])

    def test_runner_ports_do_not_change_the_issue_key(self):
        metric = "largest-contentful-paint"
        first = audit.summarize({**load_training_report(metric), "requestedUrl": "http://localhost:5001/"})
        second = audit.summarize({**load_training_report(metric), "requestedUrl": "http://localhost:5002/"})
        self.assertEqual(audit.issue_marker(first), audit.issue_marker(second))

    def test_threshold_and_missing_data(self):
        url = "https://calendar.example/"
        metric = "largest-contentful-paint"
        raw = load_training_report(metric)
        self.assertEqual(audit.summarize(raw)["kind"], metric)
        raw["audits"][metric]["score"] = 0.5
        self.assertEqual(audit.summarize(raw)["kind"], "healthy")
        raw["runtimeError"] = {"code": "ERRORED_DOCUMENT_REQUEST"}
        self.assertEqual(audit.summarize(raw)["kind"], "no-data")
        self.assertEqual(audit.summarize({"requestedUrl": url})["kind"], "no-data")


if __name__ == "__main__":
    unittest.main()
