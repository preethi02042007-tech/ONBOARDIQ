
import tempfile
from pathlib import Path
from unittest.mock import patch

from core.auth import create_initial_admin, authenticate_user
from core.storage import ensure_employee


class AgentTestDatabase:
    """Provide an isolated database and authenticated admin for Agent tests."""

    def __init__(self, employee_ids):
        self.temp_directory = tempfile.TemporaryDirectory()

        self.database_patcher = patch(
            "core.storage.DB_PATH",
            Path(self.temp_directory.name) / "test_onboardiq.db"
        )

        self.database_patcher.start()

        try:
            create_initial_admin(
                "test.admin",
                "TestAdmin123"
            )

            self.actor = authenticate_user(
                "test.admin",
                "TestAdmin123"
            )

            if self.actor is None:
                raise RuntimeError("Could not authenticate test admin.")

            for employee_id in employee_ids:
                ensure_employee(
                    employee_id,
                    name=f"Test Employee {employee_id}",
                    department="Testing"
                )

        except Exception:
            self.close()
            raise

    def close(self):
        self.database_patcher.stop()
        self.temp_directory.cleanup()
