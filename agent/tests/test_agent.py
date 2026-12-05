
import unittest
from unittest.mock import patch

from agent.agent import process_request
from agent.intent_classifier import classify_intent
from agent.checklist import generate_checklist, update_checklist
from agent.tests.test_helpers import AgentTestDatabase


class TestIntentClassifier(unittest.TestCase):

    def test_policy_intent(self):
        self.assertEqual(
            classify_intent("What is the leave policy?"),
            "POLICY_QUESTION"
        )

    def test_software_access_intent(self):
        self.assertEqual(
            classify_intent("I need GitHub access"),
            "SOFTWARE_ACCESS"
        )

    def test_mentor_intent(self):
        self.assertEqual(
            classify_intent("I want to schedule a mentor meeting"),
            "MENTOR_MEETING"
        )

    def test_checklist_intent(self):
        self.assertEqual(
            classify_intent("Generate my onboarding checklist"),
            "SETUP_CHECKLIST"
        )

    def test_unknown_intent(self):
        self.assertEqual(
            classify_intent("Hello"),
            "UNKNOWN"
        )

    def test_meeting_with_policy_word_is_mentor_intent(self):
        self.assertEqual(
            classify_intent("Schedule a meeting about leave policy"),
            "MENTOR_MEETING"
        )


class TestAgentWorkflows(unittest.TestCase):

    def setUp(self):
        self.test_db = AgentTestDatabase([
            "EMP101",
            "EMP102",
            "EMP103",
            "EMP104",
            "EMP105",
            "EMP106",
            "EMP107",
            "EMP108",
        ])

    def tearDown(self):
        self.test_db.close()

    def test_github_access_ticket(self):
        result = process_request(
            "I need GitHub access",
            "EMP101",
            self.test_db.actor
        )
        response = result["agent_response"]

        self.assertEqual(response["intent"], "SOFTWARE_ACCESS")
        self.assertEqual(response["result"]["employee_id"], "EMP101")
        self.assertEqual(response["result"]["software"], "Github")
        self.assertEqual(
            response["result"]["status"],
            "Pending Approval"
        )

    def test_figma_access_ticket(self):
        result = process_request(
            "I need access to Figma",
            "EMP108",
            self.test_db.actor
        )
        response = result["agent_response"]

        self.assertEqual(response["intent"], "SOFTWARE_ACCESS")
        self.assertEqual(response["result"]["software"], "Figma")

    def test_policy_question(self):
        with patch(
            "agent.tools.ask_company_policy",
            return_value={
                "answer": "Sample policy: employees may request leave according to company guidelines.",
                "sources": []
            }
        ):
            result = process_request(
                "What is the leave policy?",
                "EMP102",
                self.test_db.actor
            )

        response = result["agent_response"]

        self.assertEqual(response["intent"], "POLICY_QUESTION")
        self.assertIn("Sample policy", response["message"])

    def test_mentor_missing_details(self):
        result = process_request(
            "I want to schedule a mentor meeting",
            "EMP103",
            self.test_db.actor
        )

        response = result["agent_response"]

        self.assertTrue(response["needs_more_info"])
        self.assertEqual(response["intent"], "MENTOR_MEETING")

    def test_valid_mentor_meeting(self):
        result = process_request(
            "Schedule a mentor meeting on 2026-12-08 at 10:30",
            "EMP104",
            self.test_db.actor
        )

        response = result["agent_response"]

        self.assertTrue(response["result"]["success"])
        self.assertEqual(
            response["result"]["meeting"]["date"],
            "2026-12-08"
        )

    def test_invalid_mentor_date(self):
        result = process_request(
            "Schedule a mentor meeting on 2026-99-99 at 25:90",
            "EMP105",
            self.test_db.actor
        )

        self.assertFalse(
            result["agent_response"]["result"]["success"]
        )

    def test_checklist_generation(self):
        result = process_request(
            "Generate my onboarding checklist",
            "EMP106",
            self.test_db.actor
        )

        tasks = result["agent_response"]["result"]["tasks"]

        self.assertEqual(len(tasks), 7)
        self.assertTrue(
            all(task["completed"] is False for task in tasks)
        )

    def test_unknown_request(self):
        result = process_request(
            "Hello",
            "EMP107",
            self.test_db.actor
        )

        self.assertEqual(
            result["agent_response"]["intent"],
            "UNKNOWN"
        )


class TestChecklistUpdates(unittest.TestCase):

    def test_valid_task_update(self):
        checklist = generate_checklist("EMP201")
        result = update_checklist(checklist, 1)

        self.assertTrue(result["success"])
        self.assertTrue(
            result["checklist"]["tasks"][0]["completed"]
        )

    def test_invalid_task_update(self):
        checklist = generate_checklist("EMP202")
        result = update_checklist(checklist, 99)

        self.assertFalse(result["success"])

    def test_empty_checklist(self):
        checklist = generate_checklist("EMP203")

        self.assertEqual(len(checklist["tasks"]), 7)


if __name__ == "__main__":
    unittest.main(verbosity=2)
