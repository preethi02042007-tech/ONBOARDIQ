
import re


def classify_intent(message):
    message = message.lower().strip()

    # Checklist task update requests
    if (
        re.search(r"\btask\s+\d+\b", message)
        and any(word in message for word in [
            "complete",
            "completed",
            "done",
            "finish",
            "finished",
            "mark",
            "update"
        ])
    ):
        return "UPDATE_CHECKLIST"

    policy_words = [
        "policy",
        "leave",
        "holidays",
        "working hours",
        "work from home",
        "company rules",
        "salary"
    ]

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

    checklist_words = [
        "checklist",
        "setup",
        "onboarding",
        "tasks",
        "new employee",
        "getting started"
    ]

    # Prioritize explicit meeting requests.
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

    else:
        return "UNKNOWN"
