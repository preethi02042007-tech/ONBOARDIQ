
from datetime import datetime
import uuid


def create_access_ticket(employee_id, software):
    ticket = {
        "ticket_id": "TKT-" + str(uuid.uuid4())[:8].upper(),
        "employee_id": employee_id,
        "software": software,
        "status": "Pending Approval",
        "created_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    }

    return ticket
