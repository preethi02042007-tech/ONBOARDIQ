
def classify_intent(message):
    message = message.lower()

    # 1. Policy questions
    policy_words = ["policy", "leave", "holidays", "working hours",
                    "work from home", "company rules", "salary"]

    # 2. Software access requests
    access_words = ["access", "permission", "install", "software",
                    "github", "python", "vscode", "slack"]

    # 3. Mentor meeting requests
    mentor_words = ["mentor", "meeting", "schedule", "appointment",
                    "meet", "discussion"]

    # 4. Setup checklist requests
    checklist_words = ["checklist", "setup", "onboarding",
                       "tasks", "new employee", "getting started"]

    if any(word in message for word in policy_words):
        return "POLICY_QUESTION"

    elif any(word in message for word in access_words):
        return "SOFTWARE_ACCESS"

    elif any(word in message for word in mentor_words):
        return "MENTOR_MEETING"

    elif any(word in message for word in checklist_words):
        return "SETUP_CHECKLIST"

    else:
        return "UNKNOWN"
