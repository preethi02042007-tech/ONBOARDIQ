
import unittest

from agent.agent import process_request
from agent.tests.test_helpers import AgentTestDatabase


class TestChecklistWorkflow(unittest.TestCase):

    def setUp(self):
        self.test_db = AgentTestDatabase([
            "EMP301",
            "EMP302",
        ])

    def tearDown(self):
        self.test_db.close()

    def test_generate_and_update_checklist(self):
        employee_id = "EMP301"

        generated = process_request(
            "Generate my onboarding checklist",
            employee_id,
            self.test_db.actor
        )

        self.assertEqual(
            generated["agent_response"]["intent"],
            "SETUP_CHECKLIST"
        )

        tasks = generated["agent_response"]["result"]["tasks"]
        self.assertEqual(len(tasks), 7)

        updated = process_request(
            "Mark task 1 as complete",
            employee_id,
            self.test_db.actor
        )

        response = updated["agent_response"]

        self.assertEqual(response["intent"], "UPDATE_CHECKLIST")
        self.assertTrue(response["result"]["success"])
        self.assertTrue(
            response["result"]["checklist"]["tasks"][0]["completed"]
        )

    def test_update_invalid_task_number(self):
        employee_id = "EMP302"

        process_request(
            "Generate my onboarding checklist",
            employee_id,
            self.test_db.actor
        )

        result = process_request(
            "Mark task 99 as complete",
            employee_id,
            self.test_db.actor
        )

        response = result["agent_response"]

        self.assertEqual(response["intent"], "UPDATE_CHECKLIST")
        self.assertFalse(response["success"])
        self.assertIn(
            "could not identify the checklist task",
            response["message"].lower()
        )


if __name__ == "__main__":
    unittest.main(verbosity=2)
