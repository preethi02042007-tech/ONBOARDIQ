
import unittest

from agent.agent import process_request


class TestChecklistWorkflow(unittest.TestCase):

    def test_generate_and_update_checklist(self):
        employee_id = "EMP301"

        generated = process_request(
            "Generate my onboarding checklist",
            employee_id
        )

        response = generated["agent_response"]

        self.assertEqual(response["intent"], "SETUP_CHECKLIST")
        self.assertEqual(len(response["result"]["tasks"]), 7)

        updated = process_request(
            "Mark task 1 as complete",
            employee_id
        )

        update_response = updated["agent_response"]

        self.assertEqual(update_response["intent"], "UPDATE_CHECKLIST")
        self.assertTrue(update_response["result"]["success"])
        self.assertTrue(
            update_response["result"]["checklist"]["tasks"][0]["completed"]
        )

    def test_update_invalid_task_number(self):
        employee_id = "EMP302"

        process_request(
            "Generate my onboarding checklist",
            employee_id
        )

        result = process_request(
            "Mark task 99 as complete",
            employee_id
        )

        response = result["agent_response"]

        self.assertEqual(response["intent"], "UPDATE_CHECKLIST")
        self.assertFalse(response["result"]["success"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
