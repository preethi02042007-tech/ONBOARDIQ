
import re

from agent.intent_classifier import classify_intent
from agent.ticket_api import create_access_ticket
from agent.calendar_api import schedule_mentor
from agent.checklist import generate_checklist


def execute_tool(message, employee_id):

    intent = classify_intent(message)

    if intent == "POLICY_QUESTION":
        return {
            "intent": intent,
            "message": "Please check your company's official policy document."
        }

    elif intent == "SOFTWARE_ACCESS":

        words = message.split()
        software = None

        known_software = [
            "github", "python", "vscode",
            "slack", "zoom", "excel"
        ]

        for word in words:
            clean_word = word.lower().strip(".,!?")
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

    elif intent == "MENTOR_MEETING":

        date_match = re.search(r"\d{4}-\d{2}-\d{2}", message)
        time_match = re.search(r"\b\d{2}:\d{2}\b", message)

        if not date_match or not time_match:
            return {
                "intent": intent,
                "needs_more_info": True,
                "message": "Please provide your meeting date (YYYY-MM-DD) and time (HH:MM)."
            }

        date = date_match.group()
        time = time_match.group()

        return {
            "intent": intent,
            "result": schedule_mentor(employee_id, date, time)
        }

    elif intent == "SETUP_CHECKLIST":

        return {
            "intent": intent,
            "result": generate_checklist(employee_id)
        }

    else:
        return {
            "intent": "UNKNOWN",
            "message": "I could not understand your request."
        }
