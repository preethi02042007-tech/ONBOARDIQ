
import hashlib
import hmac
import re
import secrets

from core.storage import get_connection


# ==========================================================
# AUTHENTICATION CONFIGURATION
# ==========================================================

HASH_ALGORITHM = "sha256"
HASH_ITERATIONS = 310_000
SALT_BYTES = 16


# ==========================================================
# DATABASE INITIALIZATION
# ==========================================================

def initialize_auth_table():
    """Create the authentication table without deleting existing data."""

    with get_connection() as connection:
        connection.execute("""
            CREATE TABLE IF NOT EXISTS users (
                user_id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT NOT NULL UNIQUE COLLATE NOCASE,
                password_hash TEXT NOT NULL,
                password_salt TEXT NOT NULL,
                role TEXT NOT NULL
                    CHECK(role IN ('admin', 'employee')),
                employee_id TEXT UNIQUE,
                is_active INTEGER NOT NULL DEFAULT 1,
                created_at TEXT DEFAULT CURRENT_TIMESTAMP,

                FOREIGN KEY (employee_id)
                    REFERENCES employees(employee_id)
                    ON DELETE CASCADE
            )
        """)


# ==========================================================
# PASSWORD SECURITY
# ==========================================================

def validate_password(password):
    """Validate password strength."""

    if not isinstance(password, str) or len(password) < 10:
        raise ValueError(
            "Password must contain at least 10 characters."
        )

    if not re.search(r"[A-Z]", password):
        raise ValueError(
            "Password must contain an uppercase letter."
        )

    if not re.search(r"[a-z]", password):
        raise ValueError(
            "Password must contain a lowercase letter."
        )

    if not re.search(r"\d", password):
        raise ValueError(
            "Password must contain a number."
        )


def hash_password(password, salt=None):
    """Hash a password using PBKDF2-HMAC-SHA256."""

    validate_password(password)

    if salt is None:
        salt = secrets.token_bytes(SALT_BYTES)

    password_hash = hashlib.pbkdf2_hmac(
        HASH_ALGORITHM,
        password.encode("utf-8"),
        salt,
        HASH_ITERATIONS
    )

    return password_hash.hex(), salt.hex()


def verify_password(password, stored_hash, stored_salt):
    """Safely verify a password."""

    try:
        if not isinstance(password, str):
            return False

        salt = bytes.fromhex(stored_salt)

        calculated_hash = hashlib.pbkdf2_hmac(
            HASH_ALGORITHM,
            password.encode("utf-8"),
            salt,
            HASH_ITERATIONS
        ).hex()

        return hmac.compare_digest(
            calculated_hash,
            stored_hash
        )

    except (ValueError, TypeError, AttributeError):
        return False


# ==========================================================
# USERNAME VALIDATION
# ==========================================================

def validate_username(username):
    """Validate and normalize a username."""

    if not isinstance(username, str):
        raise ValueError("Enter a valid username.")

    username = username.strip()

    if not re.fullmatch(r"[A-Za-z0-9_.-]{3,40}", username):
        raise ValueError(
            "Username must be 3-40 characters and contain "
            "only letters, numbers, dots, underscores or hyphens."
        )

    return username


# ==========================================================
# INITIAL ADMIN ACCOUNT
# ==========================================================

def create_initial_admin(username, password):
    """Create the first administrator account."""

    initialize_auth_table()

    username = validate_username(username)
    password_hash, password_salt = hash_password(password)

    with get_connection() as connection:

        admin_count = connection.execute(
            """
            SELECT COUNT(*)
            FROM users
            WHERE role = 'admin'
            """
        ).fetchone()[0]

        if admin_count > 0:
            raise ValueError(
                "An admin account already exists."
            )

        connection.execute("""
            INSERT INTO users (
                username,
                password_hash,
                password_salt,
                role
            )
            VALUES (?, ?, ?, 'admin')
        """, (
            username,
            password_hash,
            password_salt
        ))

    return True


# ==========================================================
# DATABASE-BACKED USER VERIFICATION
# ==========================================================

def get_active_user(user_id):
    """Reload account details from the database."""

    if user_id is None:
        return None

    initialize_auth_table()

    with get_connection() as connection:

        user = connection.execute("""
            SELECT
                user_id,
                username,
                role,
                employee_id,
                is_active
            FROM users
            WHERE user_id = ?
        """, (user_id,)).fetchone()

    if user is None or not user["is_active"]:
        return None

    return {
        "user_id": user["user_id"],
        "username": user["username"],
        "role": user["role"],
        "employee_id": user["employee_id"]
    }


def require_admin(actor):
    """Verify the actor is an active administrator."""

    if not isinstance(actor, dict) or not actor.get("user_id"):
        raise PermissionError("Login required.")

    current_user = get_active_user(actor["user_id"])

    if current_user is None or current_user["role"] != "admin":
        raise PermissionError(
            "Active admin access required."
        )

    return current_user


# ==========================================================
# EMPLOYEE ACCOUNT CREATION
# ==========================================================

def create_employee_user(
    actor,
    username,
    password,
    employee_id,
    name,
    department
):
    """
    Atomically create an employee profile and login account.

    Both database operations use the same transaction.
    If account creation fails, the employee profile is rolled back.
    """

    require_admin(actor)

    username = validate_username(username)

    password_hash, password_salt = hash_password(password)

    employee_id = str(employee_id or "").strip()
    name = str(name or "").strip()
    department = str(department or "").strip() or None

    if not employee_id:
        raise ValueError("Employee ID is required.")

    if not name:
        raise ValueError("Employee name is required.")

    initialize_auth_table()

    with get_connection() as connection:

        # Do not silently overwrite an existing employee profile
        # that already has a login account.
        existing_account = connection.execute(
            """
            SELECT user_id
            FROM users
            WHERE employee_id = ?
            """,
            (employee_id,)
        ).fetchone()

        if existing_account:
            raise ValueError(
                "This Employee ID is already linked to an account."
            )

        # Create or update the employee profile.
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
                name = excluded.name,
                department = excluded.department
            """,
            (
                employee_id,
                name,
                department
            )
        )

        # Create the login account in the SAME transaction.
        connection.execute(
            """
            INSERT INTO users (
                username,
                password_hash,
                password_salt,
                role,
                employee_id
            )
            VALUES (?, ?, ?, 'employee', ?)
            """,
            (
                username,
                password_hash,
                password_salt,
                employee_id
            )
        )

    return True


# ==========================================================
# LOGIN
# ==========================================================

def authenticate_user(username, password):
    """Authenticate an account and return safe account details."""

    initialize_auth_table()

    if not isinstance(username, str):
        return None

    if not isinstance(password, str):
        return None

    with get_connection() as connection:

        user = connection.execute("""
            SELECT
                user_id,
                username,
                password_hash,
                password_salt,
                role,
                employee_id,
                is_active
            FROM users
            WHERE username = ? COLLATE NOCASE
        """, (username.strip(),)).fetchone()

    if user is None or not user["is_active"]:
        return None

    if not verify_password(
        password,
        user["password_hash"],
        user["password_salt"]
    ):
        return None

    return {
        "user_id": user["user_id"],
        "username": user["username"],
        "role": user["role"],
        "employee_id": user["employee_id"]
    }


# ==========================================================
# ADMIN USER MANAGEMENT
# ==========================================================

def list_users(actor):
    """List employee and administrator accounts."""

    require_admin(actor)

    initialize_auth_table()

    with get_connection() as connection:

        rows = connection.execute("""
            SELECT
                u.user_id,
                u.username,
                u.role,
                u.employee_id,
                u.is_active,
                COALESCE(e.name, '') AS name,
                COALESCE(e.department, '') AS department,
                u.created_at
            FROM users u
            LEFT JOIN employees e
                ON u.employee_id = e.employee_id
            ORDER BY u.user_id
        """).fetchall()

    return [dict(row) for row in rows]


# ==========================================================
# DEACTIVATE EMPLOYEE ACCOUNT
# ==========================================================

def deactivate_user(actor, user_id):
    """Deactivate an employee account. Admin accounts are protected."""

    require_admin(actor)

    with get_connection() as connection:

        cursor = connection.execute("""
            UPDATE users
            SET is_active = 0
            WHERE user_id = ?
            AND role = 'employee'
        """, (user_id,))

    return cursor.rowcount > 0


# ==========================================================
# ACTIVATE EMPLOYEE ACCOUNT
# ==========================================================

def activate_user(actor, user_id):
    """Activate an employee account. Admin accounts are protected."""

    require_admin(actor)

    with get_connection() as connection:

        cursor = connection.execute("""
            UPDATE users
            SET is_active = 1
            WHERE user_id = ?
            AND role = 'employee'
        """, (user_id,))

    return cursor.rowcount > 0


# ==========================================================
# RESET EMPLOYEE PASSWORD
# ==========================================================

def reset_employee_password(actor, user_id, new_password):
    """Reset an employee password through an active administrator."""

    require_admin(actor)

    password_hash, password_salt = hash_password(new_password)

    with get_connection() as connection:

        cursor = connection.execute("""
            UPDATE users
            SET
                password_hash = ?,
                password_salt = ?
            WHERE user_id = ?
            AND role = 'employee'
        """, (
            password_hash,
            password_salt,
            user_id
        ))

    return cursor.rowcount > 0


# ==========================================================
# INITIAL ADMIN SETUP
# ==========================================================

if __name__ == "__main__":

    from getpass import getpass

    print("\nONBOARDIQ - Initial Admin Setup")
    print("--------------------------------")

    username = input(
        "Choose admin username: "
    ).strip()

    password = getpass(
        "Choose admin password: "
    )

    confirm_password = getpass(
        "Confirm admin password: "
    )

    if password != confirm_password:

        print("Passwords do not match.")

    else:

        try:

            create_initial_admin(
                username,
                password
            )

            print(
                "\nInitial admin account created successfully."
            )

            print(
                "You can now log in to ONBOARDIQ."
            )

        except Exception as error:

            print(
                f"\nAdmin setup failed: {error}"
            )
