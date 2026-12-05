
import os
import sqlite3
from contextlib import contextmanager
from pathlib import Path


# ==========================================================
# DATABASE LOCATION
# ==========================================================

PROJECT_ROOT = Path(__file__).resolve().parent.parent

# Railway uses its persistent volume.
# Local development continues using the project directory.
RAILWAY_VOLUME_PATH = os.getenv("RAILWAY_VOLUME_MOUNT_PATH")

if RAILWAY_VOLUME_PATH:
    DATA_DIRECTORY = Path(RAILWAY_VOLUME_PATH)
else:
    DATA_DIRECTORY = PROJECT_ROOT

DATA_DIRECTORY.mkdir(parents=True, exist_ok=True)

DB_PATH = DATA_DIRECTORY / "onboardiq.db"


# ==========================================================
# DATABASE CONNECTION AND TABLE CREATION
# ==========================================================

def initialize_database(connection):
    connection.executescript(
        """
        CREATE TABLE IF NOT EXISTS employees (
            employee_id TEXT PRIMARY KEY,
            name TEXT,
            department TEXT,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP
        );

        CREATE TABLE IF NOT EXISTS onboarding_tasks (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            employee_id TEXT NOT NULL,
            task_order INTEGER NOT NULL,
            task TEXT NOT NULL,
            completed INTEGER NOT NULL DEFAULT 0,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP,

            FOREIGN KEY (employee_id)
                REFERENCES employees(employee_id)
                ON DELETE CASCADE,

            UNIQUE(employee_id, task_order)
        );

        CREATE TABLE IF NOT EXISTS tickets (
            ticket_id TEXT PRIMARY KEY,
            employee_id TEXT NOT NULL,
            software TEXT NOT NULL,
            status TEXT NOT NULL,
            created_at TEXT NOT NULL,

            FOREIGN KEY (employee_id)
                REFERENCES employees(employee_id)
                ON DELETE CASCADE
        );

        CREATE TABLE IF NOT EXISTS meetings (
            meeting_id TEXT PRIMARY KEY,
            employee_id TEXT NOT NULL,
            date TEXT NOT NULL,
            time TEXT NOT NULL,
            status TEXT NOT NULL,

            FOREIGN KEY (employee_id)
                REFERENCES employees(employee_id)
                ON DELETE CASCADE
        );
        """
    )


@contextmanager
def get_connection():
    connection = sqlite3.connect(
        str(DB_PATH),
        timeout=30
    )

    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")

    try:
        initialize_database(connection)
        yield connection
        connection.commit()

    except Exception:
        connection.rollback()
        raise

    finally:
        connection.close()


# ==========================================================
# EMPLOYEE STORAGE
# ==========================================================

def ensure_employee(employee_id, name=None, department=None):

    with get_connection() as connection:
        connection.execute(
            """
            INSERT INTO employees (
                employee_id,
                name,
                department
            )
            VALUES (?, ?, ?)

            ON CONFLICT(employee_id)
            DO UPDATE SET
                name = COALESCE(excluded.name, employees.name),
                department = COALESCE(
                    excluded.department,
                    employees.department
                )
            """,
            (employee_id, name, department)
        )


# ==========================================================
# ONBOARDING CHECKLIST STORAGE
# ==========================================================

def save_checklist(checklist):

    employee_id = checklist["employee_id"]

    with get_connection() as connection:

        connection.execute(
            """
            INSERT OR IGNORE INTO employees (employee_id)
            VALUES (?)
            """,
            (employee_id,)
        )

        for index, task_data in enumerate(
            checklist["tasks"],
            start=1
        ):
            connection.execute(
                """
                INSERT OR IGNORE INTO onboarding_tasks (
                    employee_id,
                    task_order,
                    task,
                    completed
                )
                VALUES (?, ?, ?, ?)
                """,
                (
                    employee_id,
                    index,
                    task_data["task"],
                    int(task_data["completed"])
                )
            )


def get_checklist(employee_id):

    with get_connection() as connection:

        rows = connection.execute(
            """
            SELECT task, completed
            FROM onboarding_tasks
            WHERE employee_id = ?
            ORDER BY task_order
            """,
            (employee_id,)
        ).fetchall()

    if not rows:
        return None

    return {
        "employee_id": employee_id,
        "tasks": [
            {
                "task": row["task"],
                "completed": bool(row["completed"])
            }
            for row in rows
        ]
    }


def update_task_completion(
    employee_id,
    task_number,
    completed=True
):

    with get_connection() as connection:

        cursor = connection.execute(
            """
            UPDATE onboarding_tasks
            SET completed = ?
            WHERE employee_id = ?
            AND task_order = ?
            """,
            (
                int(completed),
                employee_id,
                task_number
            )
        )

        return cursor.rowcount > 0


# ==========================================================
# SOFTWARE ACCESS TICKET STORAGE
# ==========================================================

def save_ticket(ticket):

    with get_connection() as connection:

        connection.execute(
            """
            INSERT OR REPLACE INTO tickets (
                ticket_id,
                employee_id,
                software,
                status,
                created_at
            )
            VALUES (?, ?, ?, ?, ?)
            """,
            (
                ticket["ticket_id"],
                ticket["employee_id"],
                ticket["software"],
                ticket["status"],
                ticket["created_at"]
            )
        )


# ==========================================================
# MENTOR MEETING STORAGE
# ==========================================================

def save_meeting(meeting):

    with get_connection() as connection:

        connection.execute(
            """
            INSERT OR REPLACE INTO meetings (
                meeting_id,
                employee_id,
                date,
                time,
                status
            )
            VALUES (?, ?, ?, ?, ?)
            """,
            (
                meeting["meeting_id"],
                meeting["employee_id"],
                meeting["date"],
                meeting["time"],
                meeting["status"]
            )
        )


# ==========================================================
# ANALYTICS DASHBOARD
# ==========================================================

def get_dashboard_metrics():

    with get_connection() as connection:

        employee_count = connection.execute(
            "SELECT COUNT(*) FROM employees"
        ).fetchone()[0]

        task_stats = connection.execute(
            """
            SELECT
                COUNT(*) AS total_tasks,
                COALESCE(SUM(completed), 0) AS completed_tasks
            FROM onboarding_tasks
            """
        ).fetchone()

        ticket_count = connection.execute(
            "SELECT COUNT(*) FROM tickets"
        ).fetchone()[0]

        meeting_count = connection.execute(
            "SELECT COUNT(*) FROM meetings"
        ).fetchone()[0]

    total_tasks = task_stats["total_tasks"]
    completed_tasks = task_stats["completed_tasks"]

    return {
        "total_employees": employee_count,
        "total_tasks": total_tasks,
        "completed_tasks": completed_tasks,
        "pending_tasks": total_tasks - completed_tasks,
        "completion_rate": (
            round(completed_tasks / total_tasks * 100, 1)
            if total_tasks else 0
        ),
        "total_tickets": ticket_count,
        "total_meetings": meeting_count,
    }


def get_employee_progress():

    with get_connection() as connection:

        rows = connection.execute(
            """
            SELECT
                e.employee_id,
                COALESCE(e.name, '') AS name,
                COALESCE(e.department, 'Unassigned') AS department,
                COUNT(t.id) AS total_tasks,
                COALESCE(SUM(t.completed), 0) AS completed_tasks
            FROM employees e
            LEFT JOIN onboarding_tasks t
                ON e.employee_id = t.employee_id
            GROUP BY
                e.employee_id,
                e.name,
                e.department
            ORDER BY e.employee_id
            """
        ).fetchall()

    employees = []

    for row in rows:
        total = row["total_tasks"]
        completed = row["completed_tasks"]

        employees.append({
            "employee_id": row["employee_id"],
            "name": row["name"] or row["employee_id"],
            "department": row["department"],
            "total_tasks": total,
            "completed_tasks": completed,
            "pending_tasks": total - completed,
            "completion_rate": (
                round(completed / total * 100, 1)
                if total else 0
            ),
        })

    return employees


def get_department_progress():

    with get_connection() as connection:

        rows = connection.execute(
            """
            SELECT
                COALESCE(e.department, 'Unassigned') AS department,
                COUNT(DISTINCT e.employee_id) AS employee_count,
                COUNT(t.id) AS total_tasks,
                COALESCE(SUM(t.completed), 0) AS completed_tasks
            FROM employees e
            LEFT JOIN onboarding_tasks t
                ON e.employee_id = t.employee_id
            GROUP BY COALESCE(e.department, 'Unassigned')
            ORDER BY department
            """
        ).fetchall()

    departments = []

    for row in rows:
        total = row["total_tasks"]
        completed = row["completed_tasks"]

        departments.append({
            "department": row["department"],
            "employee_count": row["employee_count"],
            "total_tasks": total,
            "completed_tasks": completed,
            "pending_tasks": total - completed,
            "completion_rate": (
                round(completed / total * 100, 1)
                if total else 0
            ),
        })

    return departments


def get_recent_activity(limit=10):

    with get_connection() as connection:

        rows = connection.execute(
            """
            SELECT * FROM (
                SELECT
                    e.created_at AS activity_time,
                    e.employee_id,
                    'Employee registered' AS activity,
                    'Employee' AS activity_type
                FROM employees e

                UNION ALL

                SELECT
                    t.created_at AS activity_time,
                    t.employee_id,
                    'Onboarding task added: ' || t.task AS activity,
                    'Task' AS activity_type
                FROM onboarding_tasks t

                UNION ALL

                SELECT
                    tk.created_at AS activity_time,
                    tk.employee_id,
                    'Access request: ' || tk.software AS activity,
                    'Ticket' AS activity_type
                FROM tickets tk

                UNION ALL

                SELECT
                    m.date || ' ' || m.time AS activity_time,
                    m.employee_id,
                    'Mentor meeting scheduled' AS activity,
                    'Meeting' AS activity_type
                FROM meetings m
            )
            ORDER BY activity_time DESC
            LIMIT ?
            """,
            (limit,)
        ).fetchall()

    return [dict(row) for row in rows]
