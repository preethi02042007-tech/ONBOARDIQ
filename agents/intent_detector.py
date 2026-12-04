
def detect_intent(user_message):
    """
    Identify the user's intention from their message.
    """

    message = user_message.lower()

    # IT Access Request
    if any(word in message for word in [
        "access", "software", "login", "permission",
        "install", "system", "account"
    ]):
        return "IT_ACCESS"

    # Mentor Meeting
    elif any(word in message for word in [
        "mentor", "meeting", "schedule",
        "appointment", "discuss", "guidance"
    ]):
        return "MENTOR_MEETING"

    # Onboarding
    elif any(word in message for word in [
        "onboarding", "joining", "new employee",
        "new student", "orientation", "induction"
    ]):
        return "ONBOARDING"

    else:
        return "GENERAL"


if __name__ == "__main__":
    test_message = input("Enter your request: ")

    result = detect_intent(test_message)

    print("Detected Intent:", result)
