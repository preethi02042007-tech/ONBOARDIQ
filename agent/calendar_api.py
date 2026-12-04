
from datetime import datetime
import uuid


def schedule_mentor(employee_id, date, time):
    try:
        datetime.strptime(date, "%Y-%m-%d")
        datetime.strptime(time, "%H:%M")
    except ValueError:
        return {
            "success": False,
            "message": "Invalid date or time. Use YYYY-MM-DD and HH:MM format."
        }

    meeting = {
        "meeting_id": "MTG-" + str(uuid.uuid4())[:8].upper(),
        "employee_id": employee_id,
        "date": date,
        "time": time,
        "status": "Pending Confirmation"
    }

    return {
        "success": True,
        "meeting": meeting
    }
