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
    def test_same_report_matches_and_new_http_status_creates_issue(self):
        url = "https://calendar.example/api/health"
        report = audit.collect(url, 503)
        new_report = audit.collect(url, 502)
        issue = {"number": 42, "html_url": "https://example/issues/42",
                 "body": audit.issue_marker(report)}
        with patch.object(audit.subprocess, "run") as api:
            api.return_value.stdout = json.dumps([[issue]])
            existing = audit.find_issue(report, "owner/repo")
            self.assertEqual(existing["number"], 42)
            self.assertIsNone(audit.find_issue(new_report, "owner/repo"))

        with patch.object(audit, "gh", return_value="https://example/issues/43") as gh:
            run = "https://example/run/1"
            result = audit.publish(report, "owner/repo", run, existing, "HTTP 503", "Retry")
            self.assertEqual(result["decision"], "duplicate")
            gh.assert_not_called()
            result = audit.publish(new_report, "owner/repo", run, None, "HTTP 502", "Retry")
            self.assertEqual(result["decision"], "created")
            self.assertIn("Учебная находка", gh.call_args.kwargs["body"])
            self.assertIn(run, gh.call_args.kwargs["body"])

    def test_health_contract_and_missing_data(self):
        self.assertEqual(audit.classify({"status": None}), "no-data")
        self.assertEqual(audit.classify({"status": 200, "healthy_body": True}), "healthy")
        self.assertEqual(audit.classify({"status": 200, "healthy_body": False}), "unexpected-body")


if __name__ == "__main__":
    unittest.main()
