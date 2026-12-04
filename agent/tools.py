
import re

from agent.intent_classifier import classify_intent
from agent.ticket_api import create_access_ticket
from agent.calendar_api import schedule_mentor
from agent.checklist import generate_checklist, update_checklist


# In-memory checklist storage.
# Each employee has their own checklist.
employee_checklists = {}


def execute_tool(message, employee_id):
    intent = classify_intent(message)

    # POLICY QUESTION
    if intent == "POLICY_QUESTION":
        message_lower = message.lower()

        if "leave" in message_lower:
            answer = (
                "Sample policy: Employees should apply for leave "
                "through the HR system and get manager approval."
            )

        elif (
            "working hours" in message_lower
            or "work hours" in message_lower
        ):
            answer = (
                "Sample policy: Standard working hours are "
                "9 AM to 5 PM, Monday to Friday."
            )

        elif (
            "work from home" in message_lower
            or "remote work" in message_lower
        ):
            answer = (
                "Sample policy: Employees should obtain "
                "manager approval before working remotely."
            )

        elif "holiday" in message_lower:
            answer = (
                "Sample policy: Company holidays are listed "
                "in the official holiday calendar."
            )

        else:
            answer = (
                "I don't have an answer for that policy question. "
                "Please contact HR."
            )

        return {
            "intent": intent,
            "message": answer
        }

    # SOFTWARE ACCESS REQUEST
    elif intent == "SOFTWARE_ACCESS":
        words = message.split()
        software = None

        known_software = [
            "github",
            "python",
            "vscode",
            "slack",
            "zoom",
            "excel",
            "figma"
        ]

        for word in words:
            clean_word = word.lower().strip(".,!?;:")

            if clean_word in known_software:
                software = clean_word.capitalize()
                break

        if software is None:
            return {
                "intent": intent,
                "needs_more_info": True,
                "message": "Which software do you need access to?"
            }

        return {
            "intent": intent,
            "result": create_access_ticket(employee_id, software)
        }

    # MENTOR MEETING REQUEST
    elif intent == "MENTOR_MEETING":
        date_match = re.search(r"\d{4}-\d{2}-\d{2}", message)
        time_match = re.search(r"\b\d{2}:\d{2}\b", message)

        if not date_match or not time_match:
            return {
                "intent": intent,
                "needs_more_info": True,
                "message": (
                    "Please provide your meeting date "
                    "(YYYY-MM-DD) and time (HH:MM)."
                )
            }

        date = date_match.group()
        time = time_match.group()

        return {
            "intent": intent,
            "result": schedule_mentor(employee_id, date, time)
        }

    # GENERATE ONBOARDING CHECKLIST
    elif intent == "SETUP_CHECKLIST":
        checklist = generate_checklist(employee_id)

        # Save checklist for this employee.
        employee_checklists[employee_id] = checklist

        return {
            "intent": intent,
            "result": checklist
        }

    # UPDATE ONBOARDING CHECKLIST
    elif intent == "UPDATE_CHECKLIST":

        # Check whether this employee has generated a checklist.
        if employee_id not in employee_checklists:
            return {
                "intent": intent,
                "success": False,
                "message": (
                    "No onboarding checklist found. "
                    "Please generate your checklist first."
                )
            }

        # Extract task number from the request.
        task_match = re.search(r"\btask\s+(\d+)\b", message.lower())

        if not task_match:
            return {
                "intent": intent,
                "success": False,
                "message": "Please specify the task number."
            }

        task_number = int(task_match.group(1))

        checklist = employee_checklists[employee_id]

        result = update_checklist(checklist, task_number)

        return {
            "intent": intent,
            "result": result
        }

    # UNKNOWN REQUEST
    else:
        return {
            "intent": "UNKNOWN",
            "message": (
                "I could not understand your request. "
                "Please explain what you need."
            )
        }
