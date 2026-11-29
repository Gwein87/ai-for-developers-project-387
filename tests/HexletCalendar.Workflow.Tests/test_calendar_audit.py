import importlib.util
import json
from pathlib import Path
import unittest
from unittest.mock import patch


path = Path(__file__).resolve().parents[2] / ".github/scripts/calendar_audit.py"
spec = importlib.util.spec_from_file_location("calendar_audit", path)
audit = importlib.util.module_from_spec(spec)
spec.loader.exec_module(audit)


class CalendarAuditTest(unittest.TestCase):
    def test_same_metric_matches_and_another_metric_creates_issue(self):
        url = "https://calendar.example/"
        report = audit.summarize(audit.training_report(url, "largest-contentful-paint"))
        new_report = audit.summarize(audit.training_report(url, "total-blocking-time"))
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
        first = audit.summarize(audit.training_report("http://localhost:5001/", metric))
        second = audit.summarize(audit.training_report("http://localhost:5002/", metric))
        self.assertEqual(audit.issue_marker(first), audit.issue_marker(second))

    def test_threshold_and_missing_data(self):
        url = "https://calendar.example/"
        metric = "largest-contentful-paint"
        raw = audit.training_report(url, metric)
        self.assertEqual(audit.summarize(raw)["kind"], metric)
        raw["audits"][metric]["score"] = 0.5
        self.assertEqual(audit.summarize(raw)["kind"], "healthy")
        raw["runtimeError"] = {"code": "ERRORED_DOCUMENT_REQUEST"}
        self.assertEqual(audit.summarize(raw)["kind"], "no-data")
        self.assertEqual(audit.summarize({"requestedUrl": url})["kind"], "no-data")


if __name__ == "__main__":
    unittest.main()
