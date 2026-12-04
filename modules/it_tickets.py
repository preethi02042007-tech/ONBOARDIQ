
import uuid
from datetime import datetime


def create_ticket(user_name, request):
    ticket = {
        "ticket_id": "IT-" + str(uuid.uuid4())[:8].upper(),
        "user_name": user_name,
        "request": request,
        "status": "Pending",
        "created_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    }

    return ticket


if __name__ == "__main__":
    name = input("Enter your name: ")
    request = input("What IT access do you need? ")

    ticket = create_ticket(name, request)

    print("\n IT ACCESS TICKET CREATED")
    print("-------------------------")

    for key, value in ticket.items():
        print(f"{key}: {value}")
