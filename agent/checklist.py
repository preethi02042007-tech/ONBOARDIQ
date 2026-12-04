
def generate_checklist(employee_id):
    checklist = {
        "employee_id": employee_id,
        "tasks": [
            {"task": "Create company email account", "completed": False},
            {"task": "Set up laptop and required software", "completed": False},
            {"task": "Request GitHub access", "completed": False},
            {"task": "Read company policies", "completed": False},
            {"task": "Meet assigned mentor", "completed": False},
            {"task": "Complete security training", "completed": False},
            {"task": "Complete team introduction", "completed": False}
        ]
    }

    return checklist


def update_checklist(checklist, task_number):
    tasks = checklist["tasks"]

    if 1 <= task_number <= len(tasks):
        tasks[task_number - 1]["completed"] = True
        return {
            "success": True,
            "message": "Task marked as completed.",
            "checklist": checklist
        }

    return {
        "success": False,
        "message": "Invalid task number."
    }
