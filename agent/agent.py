
from agent.tools import execute_tool
from agent.ticket_api import create_access_ticket
from agent.calendar_api import schedule_mentor


def process_request(message, employee_id):
    result = execute_tool(message, employee_id)

    return {
        "employee_id": employee_id,
        "request": message,
        "agent_response": result
    }


# Functions available for other team members

__all__ = [
    "process_request",
    "create_access_ticket",
    "schedule_mentor"
]
