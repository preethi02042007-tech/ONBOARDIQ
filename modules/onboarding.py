
def create_onboarding(user_name, role):

    tasks = [
        "Create user account",
        "Provide email access",
        "Assign system permissions",
        "Share welcome documents",
        "Schedule orientation meeting",
        "Assign mentor",
        "Complete onboarding training"
    ]

    onboarding = {
        "user_name": user_name,
        "role": role,
        "status": "In Progress",
        "tasks": tasks
    }

    return onboarding


if __name__ == "__main__":

    print("ONBOARDING AUTOMATION SYSTEM")
    print("----------------------------")

    name = input("Enter new employee/student name: ")
    role = input("Enter role or department: ")

    result = create_onboarding(name, role)

    print("\nONBOARDING CREATED SUCCESSFULLY")
    print("Name:", result["user_name"])
    print("Role:", result["role"])
    print("Status:", result["status"])

    print("\nONBOARDING TASK CHECKLIST:")

    for number, task in enumerate(result["tasks"], start=1):
        print(f"{number}. [ ] {task}")
