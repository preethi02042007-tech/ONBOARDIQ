
import re

from agent.intent_classifier import classify_intent
from agent.ticket_api import create_access_ticket
from agent.calendar_api import schedule_mentor
from agent.checklist import generate_checklist, update_checklist

from rag.rag_pipeline import ask_company_policy

from core.auth import get_active_user, require_admin

from core.storage import (
    get_connection,
    save_checklist,
    get_checklist,
    update_task_completion,
    save_ticket,
    save_meeting,
)


# ==================================================
# CHECKLIST TASK MATCHING
# ==================================================

def find_task_number(message, checklist):
    """
    Find a checklist task using either its number
    or its name.
    """

    message_lower = message.lower()

    task_match = re.search(
        r"\btask\s+(\d+)\b",
        message_lower
    )

    if task_match:
        task_number = int(task_match.group(1))

        if 1 <= task_number <= len(checklist["tasks"]):
            return task_number

        return None

    message_words = set(
        re.findall(r"[a-z0-9]+", message_lower)
    )

    ignored_words = {
        "i", "have", "has", "had", "the", "a", "an",
        "please", "for", "employee", "mark", "as",
        "completed", "complete", "done", "finish",
        "finished", "update", "my", "is", "been",
        "to", "it", "this", "that", "and", "with"
    }

    useful_message_words = message_words - ignored_words

    task_aliases = {
        "create company email account": [
            {"company", "email", "account"},
            {"email", "account"}
        ],
        "set up laptop and required software": [
            {"laptop", "required", "software"},
            {"laptop"},
            {"software", "setup"}
        ],
        "request github access": [
            {"github", "access"},
            {"github"}
        ],
        "read company policies": [
            {"company", "policies"},
            {"company", "policy"},
            {"policies"},
            {"policy"}
        ],
        "meet assigned mentor": [
            {"assigned", "mentor"},
            {"mentor"}
        ],
        "complete security training": [
            {"security", "training"},
            {"security"}
        ],
        "complete team introduction": [
            {"team", "introduction"}
        ]
    }

    for index, task in enumerate(checklist["tasks"], start=1):

        task_name = task["task"].lower()

        task_words = (
            set(re.findall(r"[a-z0-9]+", task_name))
            - ignored_words
        )

        if task_words and task_words.issubset(useful_message_words):
            return index

        aliases = task_aliases.get(task_name, [])

        for alias in aliases:
            if alias.issubset(useful_message_words):
                return index

    return None


# ==================================================
# BACKEND AUTHORIZATION
# ==================================================

def authorize_agent_request(actor, requested_employee_id):
    """
    Verify the authenticated caller and authorize
    access to the requested employee's records.

    Admins may select any existing employee.
    Employees may access only their own records.

    The employee must already exist in the database.
    """

    # Validate the logged-in user information.
    if not isinstance(actor, dict) or not actor.get("user_id"):
        raise PermissionError("Login required.")

    # Validate the requested employee ID.
    if not isinstance(requested_employee_id, str):
        raise ValueError("Please select a valid employee.")

    requested_employee_id = requested_employee_id.strip()

    if not requested_employee_id:
        raise ValueError("Please select an employee.")

    # Always reload the account from the database.
    # Do not trust old session information.
    current_user = get_active_user(actor["user_id"])

    if current_user is None:
        raise PermissionError(
            "Your account is inactive or unavailable."
        )

    # --------------------------------------------------
    # ADMIN ACCESS
    # --------------------------------------------------

    if current_user["role"] == "admin":

        # Recheck current admin privileges.
        current_user = require_admin(current_user)

        authorized_employee_id = requested_employee_id

    # --------------------------------------------------
    # EMPLOYEE ACCESS
    # --------------------------------------------------

    elif current_user["role"] == "employee":

        own_employee_id = current_user.get("employee_id")

        if not own_employee_id:
            raise PermissionError(
                "Your account has no linked employee ID."
            )

        if requested_employee_id != own_employee_id:
            raise PermissionError(
                "You are not allowed to access another employee's records."
            )

        authorized_employee_id = own_employee_id

    else:
        raise PermissionError(
            "You are not authorized to use the onboarding agent."
        )

    # --------------------------------------------------
    # VERIFY THAT THE EMPLOYEE EXISTS
    # --------------------------------------------------

    with get_connection() as connection:

        employee = connection.execute(
            """
            SELECT employee_id
            FROM employees
            WHERE employee_id = ?
            """,
            (authorized_employee_id,)
        ).fetchone()

    if employee is None:
        raise ValueError(
            "The selected employee does not exist. "
            "Please create the employee account first."
        )

    return current_user, authorized_employee_id


# ==================================================
# MAIN AGENT TOOL EXECUTION
# ==================================================

def execute_tool(message, employee_id, actor):
    """
    Execute an onboarding request only after
    validating the authenticated user's permissions.
    """

    # Authorization must happen before accessing
    # employee onboarding data.
    actor, employee_id = authorize_agent_request(
        actor,
        employee_id
    )

    intent = classify_intent(message)

    # ==================================================
    # POLICY QUESTION - REAL RAG INTEGRATION
    # ==================================================

    if intent == "POLICY_QUESTION":

        try:
            policy_result = ask_company_policy(message)

            return {
                "intent": intent,
                "message": policy_result.get(
                    "answer",
                    "I could not generate a policy answer."
                ),
                "sources": policy_result.get("sources", [])
            }

        except Exception as error:

            print("Policy Assistant Error:", error)

            return {
                "intent": intent,
                "message": (
                    "The Policy Assistant could not process "
                    "your question right now. Please try again "
                    "or contact HR."
                ),
                "sources": []
            }

    # ==================================================
    # SOFTWARE ACCESS REQUEST
    # ==================================================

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

        ticket = create_access_ticket(employee_id, software)

        save_ticket(ticket)

        return {
            "intent": intent,
            "result": ticket
        }

    # ==================================================
    # MENTOR MEETING REQUEST
    # ==================================================

    elif intent == "MENTOR_MEETING":

        date_match = re.search(
            r"\d{4}-\d{2}-\d{2}",
            message
        )

        time_match = re.search(
            r"\b\d{2}:\d{2}\b",
            message
        )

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

        result = schedule_mentor(
            employee_id,
            date,
            time
        )

        if result.get("success") and result.get("meeting"):
            save_meeting(result["meeting"])

        return {
            "intent": intent,
            "result": result
        }

    # ==================================================
    # GENERATE ONBOARDING CHECKLIST
    # ==================================================

    elif intent == "SETUP_CHECKLIST":

        existing_checklist = get_checklist(employee_id)

        if existing_checklist is None:

            checklist = generate_checklist(employee_id)

            save_checklist(checklist)

        else:

            checklist = existing_checklist

        return {
            "intent": intent,
            "result": checklist
        }

    # ==================================================
    # UPDATE ONBOARDING CHECKLIST
    # ==================================================

    elif intent == "UPDATE_CHECKLIST":

        checklist = get_checklist(employee_id)

        if checklist is None:

            return {
                "intent": intent,
                "success": False,
                "message": (
                    "No onboarding checklist found. "
                    "Please generate your checklist first."
                )
            }

        task_number = find_task_number(
            message,
            checklist
        )

        if task_number is None:

            return {
                "intent": intent,
                "success": False,
                "message": (
                    "I could not identify the checklist task. "
                    "Please mention a valid task number or name."
                )
            }

        result = update_checklist(
            checklist,
            task_number
        )

        if result["success"]:

            update_task_completion(
                employee_id,
                task_number,
                True
            )

            result["checklist"] = get_checklist(employee_id)

        return {
            "intent": intent,
            "result": result
        }

    # ==================================================
    # UNKNOWN REQUEST
    # ==================================================

    return {
        "intent": "UNKNOWN",
        "message": (
            "I could not understand your request. "
            "Please explain what you need."
        )
    }
