import importlib.util
import os
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch


path = Path(__file__).resolve().parents[2] / ".github/scripts/calendar_audit.py"
spec = importlib.util.spec_from_file_location("calendar_audit", path)
audit = importlib.util.module_from_spec(spec)
spec.loader.exec_module(audit)


class CalendarAuditTest(unittest.TestCase):
    def test_repeated_training_report_creates_one_issue(self):
        url = "https://calendar.example/api/health"
        report = audit.collect(url, True)
        verdict = {"summary": "Учебный ответ 503.", "action": "Проверить доступность.", "duplicate": None}
        with TemporaryDirectory() as temp, patch.dict(os.environ, {"GITHUB_STEP_SUMMARY": str(Path(temp) / "summary")}), patch.object(audit.subprocess, "run") as gh:
            gh.return_value.stdout = "https://example/issues/42"
            journal = {"number": 23, "body": "<!-- calendar-audit:live:bbc484c947439b74:journal -->"}
            audit.publish(report, {**verdict, "duplicate": 23}, [journal], "https://example/run/1")
            body = gh.call_args.kwargs["input"]
            self.assertIn("Учебная находка", body)
            self.assertIn("https://example/run/1", body)
            audit.publish(report, verdict, [{"number": 42, "body": body}], "https://example/run/2")
            self.assertEqual(gh.call_count, 1)

    def test_health_contract_and_missing_data(self):
        self.assertEqual(audit.classify({"status": None}), "no-data")
        self.assertEqual(audit.classify({"status": 200, "healthy_body": True}), "healthy")
        self.assertEqual(audit.classify({"status": 200, "healthy_body": False}), "unexpected-body")


if __name__ == "__main__":
    unittest.main()