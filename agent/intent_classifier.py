
import re


def classify_intent(message):
    message = message.lower().strip()

    # ==================================================
    # 1. CHECKLIST UPDATE REQUESTS
    # ==================================================

    update_actions = [
        "complete",
        "completed",
        "finish",
        "finished",
        "done",
        "mark",
        "update"
    ]

    checklist_task_hints = [
        "company email",
        "email account",
        "laptop",
        "required software",
        "github access",
        "company policies",
        "company policy",
        "assigned mentor",
        "security training",
        "team introduction"
    ]

    has_update_action = any(
        re.search(r"\b" + re.escape(word) + r"\b", message)
        for word in update_actions
    )

    has_task_number = bool(
        re.search(r"\btask\s+\d+\b", message)
    )

    has_task_name = any(
        hint in message
        for hint in checklist_task_hints
    )

    if (
        has_update_action
        and (has_task_number or has_task_name)
    ):
        return "UPDATE_CHECKLIST"

    # ==================================================
    # 2. POLICY QUESTIONS
    # ==================================================

    policy_words = [
        "policy",
        "leave",
        "holidays",
        "working hours",
        "work from home",
        "company rules",
        "salary"
    ]

    # ==================================================
    # 3. SOFTWARE ACCESS
    # ==================================================

    access_words = [
        "access",
        "permission",
        "install",
        "software",
        "github",
        "python",
        "vscode",
        "slack",
        "figma"
    ]

    # ==================================================
    # 4. MENTOR MEETING
    # ==================================================

    meeting_action_words = [
        "schedule",
        "book",
        "arrange",
        "set up",
        "organize",
        "plan"
    ]

    meeting_subject_words = [
        "meeting",
        "mentor",
        "appointment",
        "discussion"
    ]

    mentor_words = [
        "mentor",
        "meeting",
        "schedule",
        "appointment",
        "meet",
        "discussion"
    ]

    # ==================================================
    # 5. CHECKLIST GENERATION
    # ==================================================

    checklist_words = [
        "checklist",
        "setup",
        "onboarding",
        "tasks",
        "new employee",
        "getting started"
    ]

    # ==================================================
    # INTENT PRIORITY
    # ==================================================

    if (
        any(word in message for word in meeting_action_words)
        and any(word in message for word in meeting_subject_words)
    ):
        return "MENTOR_MEETING"

    elif any(word in message for word in policy_words):
        return "POLICY_QUESTION"

    elif any(word in message for word in access_words):
        return "SOFTWARE_ACCESS"

    elif any(word in message for word in mentor_words):
        return "MENTOR_MEETING"

    elif any(word in message for word in checklist_words):
        return "SETUP_CHECKLIST"

    return "UNKNOWN"
