import runpy
import unittest
from pathlib import Path

context = runpy.run_path(str(Path(__file__).resolve().parents[2] / ".github/scripts/review_context.py"))


class IssueReferencesTest(unittest.TestCase):
    def test_includes_approval_and_tickets_only_from_this_repository(self):
        body = """Approval: https://github.com/team/calendar/issues/41#issuecomment-123
        Tickets: #42, #41, team/calendar#45. Other: team/other#43 and https://github.com/team/other/issues/44"""
        self.assertEqual(context["issue_numbers"](body, "team/calendar"), [41, 42, 45])


if __name__ == "__main__":
    unittest.main()
