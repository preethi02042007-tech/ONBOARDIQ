
from datetime import datetime
import uuid


def schedule_meeting(user_name, mentor_name, date, time, purpose):

    # Validate date and time
    meeting_datetime = datetime.strptime(
        date + " " + time, "%Y-%m-%d %H:%M"
    )

    meeting = {
        "meeting_id": "MT-" + str(uuid.uuid4())[:8].upper(),
        "user_name": user_name,
        "mentor_name": mentor_name,
        "date": date,
        "time": time,
        "purpose": purpose,
        "status": "Pending Confirmation"
    }

    return meeting


if __name__ == "__main__":

    print("MENTOR MEETING SCHEDULER")
    print("-----------------------")

    user = input("Enter your name: ")
    mentor = input("Enter mentor name: ")
    date = input("Enter meeting date (YYYY-MM-DD): ")
    time = input("Enter meeting time (HH:MM): ")
    purpose = input("Enter meeting purpose: ")

    try:
        meeting = schedule_meeting(
            user, mentor, date, time, purpose
        )

        print("\nMEETING REQUEST CREATED SUCCESSFULLY")

        for key, value in meeting.items():
            print(f"{key}: {value}")

    except ValueError:
        print("Invalid date or time format. Please try again.")
