
import sys
import tempfile
import shutil
import streamlit as st
import pandas as pd

from pathlib import Path
from unittest.mock import patch

# ==========================================================
# PROJECT ROOT
# ==========================================================

PROJECT_ROOT = Path(__file__).resolve().parent.parent

if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))


# ==========================================================
# BACKEND IMPORTS
# ==========================================================

from core.auth import (
    authenticate_user,
    get_active_user,
    create_employee_user,
    list_users,
    activate_user,
    deactivate_user,
    reset_employee_password,
    validate_username,
)

from core.storage import (
    get_connection,
    get_dashboard_metrics,
    get_employee_progress,
    get_department_progress,
    get_recent_activity,
)

from rag.rag_pipeline import (
    ingest_policy_pdf,
    ask_company_policy,
)

from rag.vector_store import get_document_count

from agent.agent import process_request

from codebase.zip_handler import extract_project_zip
from codebase.project_analyzer import analyze_project
from codebase.readme_analyzer import analyze_readme
from codebase.code_reader import read_project_source_files
from codebase.codebase_qa import ask_codebase_question


# ==========================================================
# PAGE CONFIGURATION
# ==========================================================

st.set_page_config(
    page_title="ONBOARDIQ | Employee Intelligence",
    page_icon="🎓",
    layout="wide",
    initial_sidebar_state="expanded",
)


# ==========================================================
# DESIGN SYSTEM
# ==========================================================

st.markdown("""
<style>

/* MAIN APPLICATION */

.stApp {
    background: #F4F6FA;
    color: #17243A;
    font-family: 'Inter', sans-serif;
}

.block-container {
    max-width: 1450px;
    padding-top: 2.5rem !important;
    padding-bottom: 3rem;
}

/* SIDEBAR */

[data-testid="stSidebar"] {
    background: #17243A;
}

[data-testid="stSidebar"] * {
    color: #E8EEF8;
}

[data-testid="stSidebar"] h1,
[data-testid="stSidebar"] h2,
[data-testid="stSidebar"] h3 {
    color: white !important;
}

/* HEADINGS */

h1 {
    color: #17243A !important;
    font-weight: 750 !important;
}

h2, h3 {
    color: #233650 !important;
}

/* PRIMARY BUTTONS */

.stButton > button[kind="primary"],
.stFormSubmitButton > button[kind="primary"] {
    background: #315FAD !important;
    color: white !important;
    border: 1px solid #315FAD !important;
    border-radius: 9px !important;
    font-weight: 650 !important;
    min-height: 42px;
}

.stButton > button[kind="primary"] *,
.stFormSubmitButton > button[kind="primary"] * {
    color: white !important;
}

.stButton > button:not([kind="primary"]) {
    border-radius: 9px;
}

/* METRICS */

[data-testid="stMetric"] {
    background: white;
    border: 1px solid #E5EAF2;
    border-radius: 12px;
    padding: 14px;
}

/* CONTAINERS */

[data-testid="stVerticalBlockBorderWrapper"] {
    background: white;
    border: 1px solid #E5EAF2;
    border-radius: 13px;
}

/* FILE UPLOADER */

[data-testid="stFileUploader"] {
    background: white;
    border: 1px dashed #B8C6DA;
    border-radius: 12px;
    padding: 12px;
}

/* ALL TEXT INPUT FIELDS */

[data-testid="stTextInput"] input,
.stTextInput input {
    background-color: #FFFFFF !important;
    color: #17243A !important;
    border: 1px solid #AAB8CC !important;
    border-radius: 9px !important;
    min-height: 42px;
    opacity: 1 !important;
    -webkit-text-fill-color: #17243A !important;
    caret-color: #315FAD !important;
    box-shadow: none !important;
}

/* ALL TEXT AREAS */

[data-testid="stTextArea"] textarea,
.stTextArea textarea {
    display: block !important;
    visibility: visible !important;
    opacity: 1 !important;
    background-color: #FFFFFF !important;
    color: #17243A !important;
    border: 1px solid #AAB8CC !important;
    border-radius: 10px !important;
    min-height: 120px !important;
    width: 100% !important;
    padding: 12px !important;
    font-size: 15px !important;
    line-height: 1.5 !important;
    -webkit-text-fill-color: #17243A !important;
    caret-color: #315FAD !important;
    box-shadow: none !important;
}

/* TEXT AREA PLACEHOLDER */

[data-testid="stTextArea"] textarea::placeholder,
.stTextArea textarea::placeholder {
    color: #8491A5 !important;
    opacity: 1 !important;
    -webkit-text-fill-color: #8491A5 !important;
}

/* INPUT PLACEHOLDER */

[data-testid="stTextInput"] input::placeholder {
    color: #8491A5 !important;
    opacity: 1 !important;
    -webkit-text-fill-color: #8491A5 !important;
}

/* FOCUS EFFECT */

[data-testid="stTextArea"] textarea:focus,
[data-testid="stTextInput"] input:focus {
    border: 1px solid #315FAD !important;
    outline: none !important;
    box-shadow: 0 0 0 2px rgba(49, 95, 173, 0.15) !important;
}

/* BASEWEB TEXT AREA */

div[data-baseweb="textarea"] {
    background-color: #FFFFFF !important;
    border: 1px solid #AAB8CC !important;
    border-radius: 10px !important;
}

div[data-baseweb="textarea"] textarea {
    background-color: #FFFFFF !important;
    color: #17243A !important;
    -webkit-text-fill-color: #17243A !important;
}

/* INPUT LABELS */

[data-testid="stTextArea"] label,
[data-testid="stTextInput"] label {
    color: #233650 !important;
    font-weight: 600 !important;
}

/* FOOTER */

footer {
    visibility: hidden;
}

</style>
""", unsafe_allow_html=True)


# ==========================================================
# HTML HELPER
# ==========================================================

def render_html(content):
    if content is not None:
        st.html(str(content))


# ==========================================================
# REUSABLE UI HELPERS
# ==========================================================

def page_header(title, subtitle, icon="🎓"):

    render_html(f"""
    <div style="margin-bottom:22px;">
        <div style="
            color:#315FAD;
            font-size:14px;
            font-weight:700;
            margin-bottom:8px;">
            {icon} ONBOARDIQ WORKSPACE
        </div>

        <h1 style="
            margin:0;
            color:#17243A;
            font-size:34px;
            font-weight:750;">
            {title}
        </h1>

        <p style="
            color:#68768D;
            font-size:15px;
            margin-top:8px;">
            {subtitle}
        </p>
    </div>
    """)


def section_heading(number, title, description=None):

    st.markdown(f"### {number}. {title}")

    if description:
        st.caption(description)


def module_card(icon, title, description, tag):

    with st.container(border=True):
        st.markdown(f"### {icon} {title}")
        st.write(description)
        st.caption(tag)


# ==========================================================
# SESSION STATE
# ==========================================================

defaults = {
    "auth_user": None,
    "project_path": None,
    "project_info": None,
    "readme_info": None,
    "source_files": None,
    "project_temp_dir": None,
    "agent_history": [],
    "history_employee_id": None,
}

for key, value in defaults.items():

    if key not in st.session_state:
        st.session_state[key] = value


# ==========================================================
# EMPLOYEE PROFILE LOADER
# ==========================================================

def load_employee_profile(employee_id):

    if not employee_id:

        return {
            "name": "",
            "department": "",
        }

    with get_connection() as connection:

        employee = connection.execute("""
            SELECT employee_id, name, department
            FROM employees
            WHERE employee_id = ?
        """, (employee_id,)).fetchone()

    if employee is None:

        return {
            "name": "",
            "department": "",
        }

    return {
        "name": employee["name"] or "",
        "department": employee["department"] or "",
    }


# ==========================================================
# LOGIN PAGE
# ==========================================================

def show_login_page():

    st.markdown("<br><br>", unsafe_allow_html=True)

    left, center, right = st.columns([1, 1.4, 1])

    with center:

        with st.container(border=True):

            st.markdown(
                "<h1 style='text-align:center;color:#315FAD'>"
                "🎓 ONBOARDIQ</h1>",
                unsafe_allow_html=True,
            )

            st.markdown(
                "<p style='text-align:center;color:#68768D'>"
                "AI-powered Campus-to-Corporate Onboarding Platform"
                "</p>",
                unsafe_allow_html=True,
            )

            st.divider()

            st.markdown("### Welcome Back")
            st.caption("Sign in using your ONBOARDIQ account.")

            with st.form("login_form"):

                username = st.text_input(
                    "Username",
                    placeholder="Enter your username",
                    label_visibility="visible",
                )

                password = st.text_input(
                    "Password",
                    type="password",
                    placeholder="Enter your password",
                    label_visibility="visible",
                )

                submitted = st.form_submit_button(
                    "Sign In",
                    type="primary",
                    width="stretch",
                )

            if submitted:

                if not username.strip() or not password:

                    st.warning("Enter both username and password.")

                else:

                    try:

                        user = authenticate_user(
                            username.strip(),
                            password,
                        )

                        if user is None:

                            st.error("Invalid username or password.")

                        else:

                            st.session_state.auth_user = user
                            st.session_state.agent_history = []
                            st.session_state.history_employee_id = None

                            st.rerun()

                    except Exception as error:

                        st.error(f"Login failed: {error}")

            st.divider()

            st.caption(
                "Access is provided through administrator-created "
                "employee accounts."
            )


# ==========================================================
# AUTHENTICATION CHECK
# ==========================================================

if st.session_state.auth_user is None:

    show_login_page()
    st.stop()


try:

    current_user = get_active_user(
        st.session_state.auth_user.get("user_id")
    )

except Exception as error:

    st.error(f"Unable to verify your account: {error}")
    st.stop()


if current_user is None:

    st.session_state.clear()

    st.warning(
        "Your account is inactive or your session has expired. "
        "Please sign in again."
    )

    st.rerun()


st.session_state.auth_user = current_user

USER = current_user
ROLE = USER["role"]
USERNAME = USER["username"]
EMPLOYEE_ID = USER.get("employee_id")


# ==========================================================
# EMPLOYEE IDENTITY
# ==========================================================

if ROLE == "employee":

    if not EMPLOYEE_ID:

        st.error(
            "Your employee account is not linked to an employee ID. "
            "Contact your administrator."
        )

        st.stop()

    EMPLOYEE_PROFILE = load_employee_profile(EMPLOYEE_ID)

    EMPLOYEE_NAME = EMPLOYEE_PROFILE["name"]
    EMPLOYEE_DEPARTMENT = EMPLOYEE_PROFILE["department"]

else:

    EMPLOYEE_NAME = ""
    EMPLOYEE_DEPARTMENT = ""


# ==========================================================
# ROLE-BASED NAVIGATION
# ==========================================================

if ROLE == "admin":

    navigation = [
        "Home",
        "Employee Analytics",
        "Employee Management",
        "Policy Assistant",
        "Onboarding Agent",
        "Codebase Explainer",
    ]

else:

    navigation = [
        "Home",
        "My Onboarding",
        "Policy Assistant",
    ]


# ==========================================================
# SIDEBAR
# ==========================================================

with st.sidebar:

    st.markdown("## 🎓 ONBOARDIQ")

    st.caption("EMPLOYEE INTELLIGENCE PLATFORM")

    st.divider()

    st.markdown("### ACCOUNT")

    st.write(f"**{USERNAME}**")

    st.caption(
        "Administrator" if ROLE == "admin" else "Employee"
    )

    if ROLE == "employee":

        st.caption(f"Employee ID: {EMPLOYEE_ID}")

        if EMPLOYEE_NAME:
            st.caption(f"Name: {EMPLOYEE_NAME}")

        if EMPLOYEE_DEPARTMENT:
            st.caption(f"Department: {EMPLOYEE_DEPARTMENT}")

    st.divider()

    st.markdown("### WORKSPACE")

    page = st.radio(
        "Navigation",
        navigation,
        format_func=lambda item: {
            "Home": "🏠 Dashboard",
            "Employee Analytics": "📊 Employee Analytics",
            "Employee Management": "👥 Employee Management",
            "Policy Assistant": "📚 Policy Assistant",
            "Onboarding Agent": "🤖 Onboarding Agent",
            "My Onboarding": "🤖 My Onboarding",
            "Codebase Explainer": "💻 Codebase Explainer",
        }[item],
        label_visibility="collapsed",
    )

    st.divider()

    st.caption("SYSTEM STATUS")

    try:

        st.metric(
            "Indexed Policy Chunks",
            get_document_count(),
        )

    except Exception:

        st.warning("Policy database unavailable.")

    st.divider()

    if st.button(
        "🚪 Logout",
        width="stretch",
    ):

        if st.session_state.project_temp_dir:

            shutil.rmtree(
                st.session_state.project_temp_dir,
                ignore_errors=True,
            )

        st.session_state.clear()
        st.rerun()

    st.caption("ONBOARDIQ v2.0")


# ==========================================================
# HOME DASHBOARD
# ==========================================================

if page == "Home":

    if ROLE == "admin":

        render_html("""
        <div style="
            background:linear-gradient(115deg,#17243A,#315FAD);
            padding:32px;
            border-radius:18px;
            margin-bottom:26px;">

            <div style="
                color:#BFD4F7;
                font-size:12px;
                font-weight:750;
                letter-spacing:1.5px;">
                ADMINISTRATOR WORKSPACE
            </div>

            <div style="
                color:#FFFFFF;
                font-size:34px;
                font-weight:800;
                margin-top:12px;">
                Welcome to ONBOARDIQ
            </div>

            <div style="
                color:#E0EAF9;
                font-size:15px;
                margin-top:10px;">
                Manage employee onboarding, company knowledge,
                analytics and intelligent workflows.
            </div>
        </div>
        """)

        try:

            metrics = get_dashboard_metrics()

            c1, c2, c3, c4 = st.columns(4)

            c1.metric("Employees", metrics["total_employees"])
            c2.metric("Completion Rate", f'{metrics["completion_rate"]}%')
            c3.metric("Completed Tasks", metrics["completed_tasks"])
            c4.metric("Pending Tasks", metrics["pending_tasks"])

        except Exception as error:

            st.warning(f"Dashboard metrics unavailable: {error}")

        st.markdown("### Administrator Tools")

        a, b, c = st.columns(3)

        with a:

            module_card(
                "👥",
                "Employee Management",
                "Create employee accounts and manage access.",
                "USER MANAGEMENT",
            )

        with b:

            module_card(
                "📊",
                "Employee Analytics",
                "Monitor onboarding progress and department performance.",
                "ANALYTICS",
            )

        with c:

            module_card(
                "💻",
                "Codebase Explainer",
                "Analyze software projects and understand their architecture.",
                "CODE INTELLIGENCE",
            )

    else:

        page_header(
            f"Welcome, {EMPLOYEE_NAME or USERNAME}",
            "Your personal employee onboarding workspace.",
            "👋",
        )

        st.info(
            f"Employee ID: {EMPLOYEE_ID} | "
            f"Department: {EMPLOYEE_DEPARTMENT or 'Not assigned'}"
        )

        try:

            employees = get_employee_progress()

            my_progress = next(
                (
                    employee for employee in employees
                    if employee["employee_id"] == EMPLOYEE_ID
                ),
                None,
            )

            if my_progress:

                c1, c2, c3 = st.columns(3)

                c1.metric("Total Tasks", my_progress["total_tasks"])
                c2.metric("Completed", my_progress["completed_tasks"])
                c3.metric("Completion", f'{my_progress["completion_rate"]}%')

                st.progress(
                    min(my_progress["completion_rate"] / 100, 1.0)
                )

            else:

                st.info(
                    "Your onboarding checklist has not been generated yet."
                )

        except Exception as error:

            st.warning(f"Unable to load your progress: {error}")

        st.markdown("### Your Workspace")

        a, b = st.columns(2)

        with a:

            module_card(
                "🤖",
                "My Onboarding",
                "Generate your checklist, request software access "
                "and schedule mentor meetings.",
                "ONBOARDING ASSISTANT",
            )

        with b:

            module_card(
                "📚",
                "Policy Assistant",
                "Ask questions about company policies and documents.",
                "DOCUMENT INTELLIGENCE",
            )


# ==========================================================
# EMPLOYEE ANALYTICS
# ADMIN ONLY
# ==========================================================

elif page == "Employee Analytics":

    if ROLE != "admin":

        st.error("Administrator access required.")
        st.stop()

    page_header(
        "Employee Onboarding Analytics",
        "Monitor onboarding progress, employee performance and workflow activity.",
        "📊",
    )

    if st.button(
        "🔄 Refresh Data",
        type="primary",
        key="refresh_analytics",
    ):

        st.rerun()

    try:

        metrics = get_dashboard_metrics()
        employees = get_employee_progress()
        departments = get_department_progress()
        activities = get_recent_activity(10)

    except Exception as error:

        st.error(f"Unable to load analytics data: {error}")
        st.stop()

    section_heading(
        "01",
        "Onboarding Overview",
        "Organization-wide employee onboarding statistics.",
    )

    c1, c2, c3, c4 = st.columns(4)

    c1.metric("Total Employees", metrics["total_employees"])
    c2.metric("Completion Rate", f'{metrics["completion_rate"]}%')
    c3.metric("Completed Tasks", metrics["completed_tasks"])
    c4.metric("Pending Tasks", metrics["pending_tasks"])

    c5, c6 = st.columns(2)

    c5.metric("Software Access Tickets", metrics["total_tickets"])
    c6.metric("Mentor Meetings", metrics["total_meetings"])

    section_heading("02", "Overall Onboarding Progress")

    with st.container(border=True):

        if metrics["total_tasks"] > 0:

            st.progress(
                min(metrics["completion_rate"] / 100, 1.0)
            )

            p1, p2, p3 = st.columns(3)

            p1.metric("Total Tasks", metrics["total_tasks"])
            p2.metric("Completed", metrics["completed_tasks"])
            p3.metric("Remaining", metrics["pending_tasks"])

        else:

            st.info("No onboarding checklist tasks recorded.")

    section_heading("03", "Department-wise Progress")

    with st.container(border=True):

        if departments:

            department_df = pd.DataFrame(departments)

            display_department_df = department_df[
                [
                    "department",
                    "employee_count",
                    "total_tasks",
                    "completed_tasks",
                    "pending_tasks",
                    "completion_rate",
                ]
            ].rename(columns={
                "department": "Department",
                "employee_count": "Employees",
                "total_tasks": "Total Tasks",
                "completed_tasks": "Completed",
                "pending_tasks": "Pending",
                "completion_rate": "Completion Rate (%)",
            })

            st.dataframe(
                display_department_df,
                width="stretch",
                hide_index=True,
            )

            st.bar_chart(
                department_df.set_index("department")[
                    ["completed_tasks", "pending_tasks"]
                ]
            )

        else:

            st.info("No department data available.")

    section_heading("04", "Employee-wise Progress")

    with st.container(border=True):

        if employees:

            employee_df = pd.DataFrame(employees)

            display_employee_df = employee_df[
                [
                    "employee_id",
                    "name",
                    "department",
                    "total_tasks",
                    "completed_tasks",
                    "pending_tasks",
                    "completion_rate",
                ]
            ].rename(columns={
                "employee_id": "Employee ID",
                "name": "Employee Name",
                "department": "Department",
                "total_tasks": "Total Tasks",
                "completed_tasks": "Completed",
                "pending_tasks": "Pending",
                "completion_rate": "Completion (%)",
            })

            st.dataframe(
                display_employee_df,
                width="stretch",
                hide_index=True,
            )

            st.bar_chart(
                employee_df[
                    ["employee_id", "completion_rate"]
                ].set_index("employee_id")
            )

        else:

            st.info("No employee records available.")

    section_heading("05", "Recent Onboarding Activity")

    with st.container(border=True):

        if activities:

            activity_df = pd.DataFrame(activities).rename(columns={
                "activity_time": "Date / Time",
                "employee_id": "Employee ID",
                "activity": "Activity",
                "activity_type": "Type",
            })

            st.dataframe(
                activity_df,
                width="stretch",
                hide_index=True,
            )

        else:

            st.info("No recent activity available.")

    unassigned_count = sum(
        1 for employee in employees
        if employee.get("department") == "Unassigned"
    )

    no_checklist_count = sum(
        1 for employee in employees
        if employee.get("total_tasks", 0) == 0
    )

    if unassigned_count or no_checklist_count:

        st.warning(
            f"{unassigned_count} employee(s) have no assigned department. "
            f"{no_checklist_count} employee(s) have no recorded checklist."
        )

    st.caption(
        "Metrics are calculated from onboardiq.db. "
        "Demo and test records are included if present."
    )


# ==========================================================
# EMPLOYEE MANAGEMENT
# ADMIN ONLY
# ==========================================================

elif page == "Employee Management":

    if ROLE != "admin":

        st.error("Administrator access required.")
        st.stop()

    page_header(
        "Employee Management",
        "Create employee accounts, edit employee details and manage access.",
        "👥",
    )

    # CREATE EMPLOYEE ACCOUNT

    section_heading(
        "01",
        "Create Employee Account",
        "Enter all five details below to create a new employee login.",
    )

    with st.container(border=True):

        st.info(
            "Complete the employee's login information and company profile. "
            "All five fields are required."
        )

        with st.form(
            "create_employee_form",
            clear_on_submit=True,
        ):

            st.markdown("#### Login Information")

            new_username = st.text_input(
                "1. Login Username",
                placeholder="Example: rahul.s",
                help="The username the employee will enter on the login page.",
            )

            new_password = st.text_input(
                "2. Temporary Password",
                type="password",
                placeholder="Enter a temporary password",
                help="Create a temporary password and share it securely.",
            )

            st.markdown("#### Employee Information")

            new_employee_id = st.text_input(
                "3. Employee ID",
                placeholder="Example: EMP002",
            )

            new_name = st.text_input(
                "4. Employee Full Name",
                placeholder="Example: Rahul Sharma",
            )

            new_department = st.text_input(
                "5. Department",
                placeholder="Example: Engineering, HR, Finance",
            )

            st.divider()

            create_submitted = st.form_submit_button(
                "➕ Create Employee Account",
                type="primary",
                width="stretch",
            )

        if create_submitted:

            new_username = new_username.strip()
            new_employee_id = new_employee_id.strip()
            new_name = new_name.strip()
            new_department = new_department.strip()

            if not new_username:

                st.error("Please enter the Login Username.")

            elif not new_password:

                st.error("Please enter the Temporary Password.")

            elif not new_employee_id:

                st.error("Please enter the Employee ID.")

            elif not new_name:

                st.error("Please enter the Employee Full Name.")

            elif not new_department:

                st.error("Please enter the Department.")

            else:

                try:

                    if not validate_username(new_username):

                        raise ValueError(
                            "Username must be 3–40 characters and contain "
                            "only letters, numbers, dots, underscores or hyphens."
                        )

                    create_employee_user(
                        USER,
                        new_username,
                        new_password,
                        new_employee_id,
                        new_name,
                        new_department,
                    )

                    st.success(
                        f"Employee account '{new_username}' "
                        "created successfully."
                    )

                    st.rerun()

                except Exception as error:

                    st.error(f"Account creation failed: {error}")

    st.divider()

    # EXISTING ACCOUNTS

    section_heading(
        "02",
        "Existing Accounts",
        "View employee accounts and their access status.",
    )

    try:

        users = list_users(USER)

        if users:

            users_df = pd.DataFrame(users)

            users_df["Account Status"] = users_df["is_active"].apply(
                lambda value: "Active" if value else "Inactive"
            )

            display_users = users_df[
                [
                    "username",
                    "role",
                    "employee_id",
                    "name",
                    "department",
                    "Account Status",
                    "created_at",
                ]
            ].rename(columns={
                "username": "Username",
                "role": "Role",
                "employee_id": "Employee ID",
                "name": "Name",
                "department": "Department",
                "created_at": "Created At",
            })

            st.dataframe(
                display_users,
                width="stretch",
                hide_index=True,
            )

        else:

            st.info("No accounts available.")

    except Exception as error:

        st.error(f"Unable to retrieve accounts: {error}")
        users = []

    employee_users = [
        user for user in users
        if user["role"] == "employee"
    ]

    st.divider()

    # EDIT EMPLOYEE DETAILS

    section_heading(
        "03",
        "Edit Employee Details",
        "Update an employee's name, department and login username.",
    )

    if employee_users:

        edit_user_id = st.selectbox(
            "Select employee to edit",
            [user["user_id"] for user in employee_users],
            format_func=lambda user_id: next(
                (
                    f'{user["name"] or user["username"]} '
                    f'— {user["employee_id"]}'
                    for user in employee_users
                    if user["user_id"] == user_id
                ),
                str(user_id),
            ),
            key="edit_employee_selector",
        )

        edit_user = next(
            user for user in employee_users
            if user["user_id"] == edit_user_id
        )

        with st.container(border=True):

            st.markdown("### Employee Information")

            with st.form("edit_employee_details_form"):

                edited_name = st.text_input(
                    "Employee Full Name",
                    value=edit_user["name"] or "",
                )

                edited_department = st.text_input(
                    "Department",
                    value=edit_user["department"] or "",
                )

                edited_username = st.text_input(
                    "Login Username",
                    value=edit_user["username"],
                )

                st.text_input(
                    "Employee ID (Read Only)",
                    value=edit_user["employee_id"] or "",
                    disabled=True,
                )

                st.caption(
                    "Employee ID is read-only because onboarding tasks "
                    "and other records are linked to it."
                )

                edit_submitted = st.form_submit_button(
                    "Save Employee Changes",
                    type="primary",
                )

            if edit_submitted:

                try:

                    edited_name = edited_name.strip()
                    edited_department = edited_department.strip()
                    edited_username = edited_username.strip()

                    if not edited_name:
                        raise ValueError("Employee name cannot be empty.")

                    if not edited_department:
                        raise ValueError("Department cannot be empty.")

                    if not validate_username(edited_username):
                        raise ValueError("Please enter a valid username.")

                    with get_connection() as connection:

                        duplicate = connection.execute(
                            """
                            SELECT user_id
                            FROM users
                            WHERE username = ? COLLATE NOCASE
                            AND user_id != ?
                            """,
                            (edited_username, edit_user_id),
                        ).fetchone()

                        if duplicate:

                            raise ValueError(
                                "This username is already used by another account."
                            )

                        employee_update = connection.execute(
                            """
                            UPDATE employees
                            SET name = ?, department = ?
                            WHERE employee_id = ?
                            """,
                            (
                                edited_name,
                                edited_department,
                                edit_user["employee_id"],
                            ),
                        )

                        if employee_update.rowcount == 0:

                            raise ValueError("Employee profile was not found.")

                        account_update = connection.execute(
                            """
                            UPDATE users
                            SET username = ?
                            WHERE user_id = ?
                            AND role = 'employee'
                            """,
                            (edited_username, edit_user_id),
                        )

                        if account_update.rowcount == 0:

                            raise ValueError("Employee account was not found.")

                    st.success("Employee details updated successfully.")
                    st.rerun()

                except Exception as error:

                    st.error(f"Unable to update employee details: {error}")

    else:

        st.info("Create an employee account first to edit employee details.")

    st.divider()

    # MANAGE EMPLOYEE ACCESS

    section_heading(
        "04",
        "Manage Employee Access",
        "Activate or deactivate employee accounts.",
    )

    if employee_users:

        user_options = [user["user_id"] for user in employee_users]

        selected_user_id = st.selectbox(
            "Select an employee account",
            user_options,
            format_func=lambda user_id: next(
                (
                    f'{user["username"]} — {user["employee_id"]}'
                    for user in employee_users
                    if user["user_id"] == user_id
                ),
                str(user_id),
            ),
            key="manage_employee_selector",
        )

        selected_user = next(
            user for user in employee_users
            if user["user_id"] == selected_user_id
        )

        if selected_user["is_active"]:

            if st.button(
                "Deactivate Selected Employee",
                type="primary",
                key="deactivate_employee",
            ):

                try:

                    if deactivate_user(USER, selected_user_id):

                        st.success("Employee account deactivated.")
                        st.rerun()

                    else:

                        st.warning("Account was not changed.")

                except Exception as error:

                    st.error(str(error))

        else:

            if st.button(
                "Activate Selected Employee",
                type="primary",
                key="activate_employee",
            ):

                try:

                    if activate_user(USER, selected_user_id):

                        st.success("Employee account activated.")
                        st.rerun()

                    else:

                        st.warning("Account was not changed.")

                except Exception as error:

                    st.error(str(error))

        st.divider()

        # RESET EMPLOYEE PASSWORD

        section_heading(
            "05",
            "Reset Employee Password",
            "Set a new login password for the selected employee.",
        )

        with st.form("reset_employee_password_form"):

            reset_password = st.text_input(
                "New Password",
                type="password",
                placeholder="Enter the new password",
            )

            reset_submitted = st.form_submit_button(
                "Reset Password",
                type="primary",
            )

        if reset_submitted:

            if not reset_password:

                st.error("Please enter a new password.")

            else:

                try:

                    if reset_employee_password(
                        USER,
                        selected_user_id,
                        reset_password,
                    ):

                        st.success("Employee password reset successfully.")

                    else:

                        st.warning("Password was not changed.")

                except Exception as error:

                    st.error(f"Password reset failed: {error}")

    else:

        st.info("Create an employee account first to manage employee access.")

    st.caption(
        "Administrators cannot deactivate administrator accounts through "
        "this employee management interface."
    )


# ==========================================================
# POLICY ASSISTANT
# ==========================================================

elif page == "Policy Assistant":

    page_header(
        "Company Policy Assistant",
        "Ask questions about company policies using document-grounded AI.",
        "📚",
    )

    if ROLE == "admin":

        section_heading(
            "01",
            "Upload Policy Documents",
            "Upload company policy PDF files for indexing.",
        )

        with st.container(border=True):

            uploaded_pdfs = st.file_uploader(
                "Choose company policy PDF files",
                type=["pdf"],
                accept_multiple_files=True,
                key="policy_pdf_upload",
            )

            if uploaded_pdfs:

                st.caption(f"{len(uploaded_pdfs)} PDF file(s) selected.")

            if st.button(
                "⚡ Process Policy Documents",
                type="primary",
                key="process_policy",
            ):

                if not uploaded_pdfs:

                    st.warning("Please upload at least one PDF.")

                else:

                    for pdf in uploaded_pdfs:

                        try:

                            with st.spinner(f"Processing {pdf.name}..."):

                                result = ingest_policy_pdf(
                                    pdf,
                                    source_name=pdf.name,
                                )

                            st.success(
                                f"{result['source']} processed successfully."
                            )

                            a, b, c = st.columns(3)

                            a.metric("Pages", result["pages_processed"])
                            b.metric("Chunks Created", result["chunks_created"])
                            c.metric("Chunks Stored", result["chunks_stored"])

                        except Exception as error:

                            st.error(f"Could not process {pdf.name}: {error}")

    else:

        st.info(
            "Your administrator manages company policy documents. "
            "You can ask questions using the indexed documents below."
        )

    st.divider()

    section_heading(
        "02",
        "Ask a Policy Question",
        "Answers are generated using relevant indexed policy documents.",
    )

    with st.container(border=True):

        question = st.text_area(
            "Your question",
            placeholder="Example: What is the company's work-from-home policy?",
            key="policy_question",
            height=120,
        )

        if st.button(
            "🔍 Ask Policy Assistant",
            type="primary",
            key="ask_policy",
        ):

            if not question.strip():

                st.warning("Please enter a question.")

            else:

                try:

                    with st.spinner(
                        "Searching policy documents and generating answer..."
                    ):

                        result = ask_company_policy(question)

                    st.markdown("---")
                    st.markdown("### ✨ AI Answer")

                    with st.container(border=True):

                        st.markdown(result["answer"])

                    st.markdown("### 📑 Retrieved Sources")

                    if result["sources"]:

                        for source in result["sources"]:

                            with st.container(border=True):

                                st.markdown(f"📄 **{source['document']}**")
                                st.caption(f"Page {source['page']}")

                    else:

                        st.info("No sufficiently relevant sources found.")

                except Exception as error:

                    st.error(f"Unable to answer policy question: {error}")


# ==========================================================
# ONBOARDING AGENT
# ==========================================================

elif page in ["Onboarding Agent", "My Onboarding"]:

    if ROLE not in ["admin", "employee"]:

        st.error("Access denied.")
        st.stop()

    page_header(
        "Agentic Onboarding Assistant",
        "Automate employee onboarding activities using natural language.",
        "🤖",
    )

    # ------------------------------------------------------
    # SELECT EMPLOYEE
    # ------------------------------------------------------

    if ROLE == "admin":

        employees = get_employee_progress()

        if not employees:

            st.warning(
                "No employees are available. Create an employee account first."
            )

            st.stop()

        employee_options = [
            employee["employee_id"]
            for employee in employees
        ]

        selected_employee_id = st.selectbox(
            "Choose employee for onboarding operations",
            employee_options,
            format_func=lambda employee_id: next(
                (
                    f'{employee["name"]} ({employee_id})'
                    for employee in employees
                    if employee["employee_id"] == employee_id
                ),
                employee_id,
            ),
            key="onboarding_employee_selector",
        )

        selected_employee = next(
            employee for employee in employees
            if employee["employee_id"] == selected_employee_id
        )

        target_employee_id = selected_employee_id
        target_employee_name = selected_employee["name"]
        target_department = selected_employee["department"]

    else:

        target_employee_id = EMPLOYEE_ID
        target_employee_name = EMPLOYEE_NAME
        target_department = EMPLOYEE_DEPARTMENT

    # ------------------------------------------------------
    # CURRENT EMPLOYEE
    # ------------------------------------------------------

    with st.container(border=True):

        st.markdown("### 👤 Current Employee")

        a, b = st.columns(2)

        a.metric("Employee ID", target_employee_id)

        b.write(f"**Name:** {target_employee_name or 'Not provided'}")
        b.write(f"**Department:** {target_department or 'Not assigned'}")

    # ------------------------------------------------------
    # RESET HISTORY WHEN EMPLOYEE CHANGES
    # ------------------------------------------------------

    if st.session_state.history_employee_id != target_employee_id:

        st.session_state.agent_history = []
        st.session_state.history_employee_id = target_employee_id

    # ------------------------------------------------------
    # EXAMPLE REQUESTS
    # ------------------------------------------------------

    section_heading(
        "01",
        "Example Requests",
        "Communicate with the onboarding agent using natural language.",
    )

    examples = [
        "Generate my onboarding checklist",
        "I need GitHub access",
        "I need Python software access",
        "Schedule a mentor meeting on 2026-12-10 at 14:30",
        "Mark task 1 as complete",
    ]

    for example in examples:

        st.markdown(f"- {example}")

    # ------------------------------------------------------
    # ONBOARDING REQUEST INPUT
    # ------------------------------------------------------

    section_heading(
        "02",
        "Submit an Onboarding Request",
        "Type your request in the box below and submit it to the agent.",
    )

    with st.container(border=True):

        st.markdown("### 💬 Ask ONBOARDIQ")

        st.caption(
            "Enter a request such as generating your checklist, "
            "requesting software access or updating a task."
        )

        # IMPORTANT:
        # The form keeps the input and submit button together.
        # This ensures Streamlit submits the entered text reliably.

        with st.form(
            "onboarding_agent_form",
            clear_on_submit=True,
        ):

            agent_message = st.text_area(
                "Your request",
                placeholder="Type here: Generate my onboarding checklist",
                key="agent_message_input",
                height=150,
                label_visibility="visible",
            )

            agent_submitted = st.form_submit_button(
                "🚀 Submit Request",
                type="primary",
                width="stretch",
            )

        # --------------------------------------------------
        # PROCESS REQUEST
        # --------------------------------------------------

        if agent_submitted:

            if not agent_message or not agent_message.strip():

                st.warning(
                    "Please type your request in the text box before submitting."
                )

            else:

                try:

                    with st.spinner(
                        "ONBOARDIQ is processing your request..."
                    ):

                        # Pass the authenticated user to the backend.
                        # The backend checks permissions before allowing
                        # onboarding operations.

                        result = process_request(
                            agent_message.strip(),
                            target_employee_id,
                            USER,
                        )

                    st.session_state.agent_history.append(result)

                    st.markdown("---")
                    st.markdown("### ✨ Agent Response")

                    response = result["agent_response"]

                    with st.container(border=True):

                        if isinstance(response, dict):

                            if "message" in response:

                                st.write(response["message"])

                            if "result" in response:

                                st.json(response["result"])

                            if response.get("needs_more_info"):

                                st.warning(
                                    "More information is required."
                                )

                            if response.get("success") is False:

                                st.error(
                                    response.get(
                                        "message",
                                        "The request could not be completed.",
                                    )
                                )

                            if response.get("intent") == "UNKNOWN":

                                st.warning(
                                    "Try describing your request differently."
                                )

                            # Show the full response when no known
                            # display fields are available.

                            if not any(
                                key in response
                                for key in [
                                    "message",
                                    "result",
                                    "success",
                                    "needs_more_info",
                                    "intent",
                                ]
                            ):

                                st.json(response)

                        else:

                            st.write(response)

                    st.caption(
                        "Demo note: software tickets and mentor meetings "
                        "are simulated workflows, not live external bookings."
                    )

                except PermissionError as error:

                    st.error(f"Access denied: {error}")

                except Exception as error:

                    st.error(f"Agent request failed: {error}")

    # ------------------------------------------------------
    # RECENT REQUEST HISTORY
    # ------------------------------------------------------

    if st.session_state.agent_history:

        section_heading(
            "03",
            "Recent Requests",
            "Your latest onboarding requests and agent responses.",
        )

        for index, item in enumerate(
            reversed(st.session_state.agent_history[-5:]),
            start=1,
        ):

            with st.expander(
                f"📋 Request {index}",
                expanded=False,
            ):

                st.markdown("**Request**")
                st.write(item["request"])

                st.markdown("**Agent Response**")
                st.json(item["agent_response"])


# ==========================================================
# CODEBASE EXPLAINER
# ADMIN ONLY
# ==========================================================

elif page == "Codebase Explainer":

    if ROLE != "admin":

        st.error("Administrator access required.")
        st.stop()

    page_header(
        "Smart Codebase Explainer",
        "Understand software projects, explore source files and ask AI questions.",
        "💻",
    )

    section_heading(
        "01",
        "Upload Your Project",
        "Upload a ZIP archive containing your software project.",
    )

    with st.container(border=True):

        uploaded_file = st.file_uploader(
            "Choose a project ZIP file",
            type=["zip"],
            key="codebase_zip_upload",
        )

        if uploaded_file is not None:

            st.caption(f"Selected project: {uploaded_file.name}")

        if st.button(
            "🔍 Analyze Project",
            type="primary",
            key="analyze_project",
        ):

            if uploaded_file is None:

                st.warning("Please upload a project ZIP file.")

            else:

                temp_dir = tempfile.mkdtemp(prefix="onboardiq_")

                temp_path = Path(temp_dir)
                zip_path = temp_path / "uploaded_project.zip"

                try:

                    with open(zip_path, "wb") as file:

                        file.write(uploaded_file.getvalue())

                    with st.spinner(
                        "Extracting and analyzing project..."
                    ):

                        with patch(
                            "codebase.zip_handler.UPLOAD_DIR",
                            temp_path / "uploads",
                        ):

                            project_path = extract_project_zip(
                                zip_path,
                                "uploaded_project",
                            )

                        project_info = analyze_project(project_path)

                        try:

                            readme_info = analyze_readme(project_path)

                        except FileNotFoundError:

                            readme_info = None

                        source_files = read_project_source_files(project_path)

                    old_temp_dir = st.session_state.project_temp_dir

                    if old_temp_dir:

                        shutil.rmtree(
                            old_temp_dir,
                            ignore_errors=True,
                        )

                    st.session_state.project_path = str(project_path)
                    st.session_state.project_info = project_info
                    st.session_state.readme_info = readme_info
                    st.session_state.source_files = source_files
                    st.session_state.project_temp_dir = temp_dir

                    st.success(
                        "Project uploaded and analyzed successfully!"
                    )

                except Exception as error:

                    shutil.rmtree(temp_dir, ignore_errors=True)

                    st.error(f"Project analysis failed: {error}")

    if st.session_state.project_path:

        project_info = st.session_state.project_info
        readme_info = st.session_state.readme_info
        source_files = st.session_state.source_files

        section_heading("02", "Project Overview")

        col1, col2, col3 = st.columns(3)

        col1.metric("Project Files", project_info["total_files"])
        col2.metric("Directories", project_info["total_directories"])
        col3.metric("Source Files Read", len(source_files))

        st.markdown("### 🧩 Detected Languages")

        languages = project_info.get("languages", {})

        if languages:

            language_columns = st.columns(min(len(languages), 4))

            for index, (language, count) in enumerate(languages.items()):

                with language_columns[index % len(language_columns)]:

                    st.metric(language, count)

        else:

            st.info("No programming languages detected.")

        st.markdown("### 🌳 Project Structure")

        with st.container(border=True):

            st.code(project_info["tree"], language="text")

        section_heading("03", "README Documentation")

        if readme_info:

            with st.container(border=True):

                st.markdown("### 📖 Project Description")

                st.write(
                    readme_info["project_description"]
                    or "No project description found."
                )

                if readme_info["headings"]:

                    st.markdown("### Documentation Headings")

                    for heading in readme_info["headings"]:

                        st.markdown(f"- {heading}")

            with st.expander("📦 Installation Instructions"):

                st.markdown(
                    readme_info["installation_instructions"]
                    or "No installation instructions found."
                )

            with st.expander("🚀 Usage Instructions"):

                st.markdown(
                    readme_info["usage_instructions"]
                    or "No usage instructions found."
                )

            with st.expander("📄 View Complete README"):

                st.markdown(readme_info["content"])

        else:

            st.info("No README file was found in this project.")

        section_heading("04", "Source Code Explorer")

        with st.container(border=True):

            if source_files:

                file_options = [
                    item.get("relative_path", item["file_name"])
                    for item in source_files
                ]

                selected_file = st.selectbox(
                    "Select a source file",
                    file_options,
                    key="source_file_selector",
                )

                selected_source = next(
                    item for item in source_files
                    if item.get("relative_path", item["file_name"])
                    == selected_file
                )

                st.caption(
                    f"Lines: {selected_source['total_lines']} | "
                    f"Size: {selected_source['size_bytes']} bytes"
                )

                st.code(selected_source["content"])

            else:

                st.info("No supported source files were found.")

        section_heading(
            "05",
            "Ask Questions About Your Code",
        )

        with st.container(border=True):

            code_question = st.text_area(
                "Your question",
                placeholder="Example: Explain how main.py works.",
                key="codebase_question",
                height=120,
            )

            if st.button(
                "✨ Ask Codebase Assistant",
                type="primary",
                key="ask_codebase",
            ):

                if not code_question.strip():

                    st.warning("Please enter a question.")

                else:

                    try:

                        with st.spinner(
                            "ONBOARDIQ is analyzing your code..."
                        ):

                            result = ask_codebase_question(
                                st.session_state.project_path,
                                code_question,
                            )

                        st.markdown("---")
                        st.markdown("### ✨ AI Answer")

                        with st.container(border=True):

                            st.markdown(result["answer"])

                        if result["context_truncated"]:

                            st.warning(
                                "The project context was shortened "
                                "to fit the configured context limit."
                            )

                    except Exception as error:

                        st.error(
                            f"Unable to answer your question: {error}"
                        )


# ==========================================================
# FOOTER
# ==========================================================

st.markdown("<br>", unsafe_allow_html=True)

st.divider()

st.html("""
<div style="
    text-align:center;
    padding:10px;
    color:#8491A5;
    font-size:12px;
">
    <strong style="color:#315FAD;">ONBOARDIQ</strong>
    &nbsp; | &nbsp;
    Smart Campus-to-Corporate Onboarding &amp; Policy Copilot
    <br>
    Intelligent onboarding. Simplified.
</div>
""")
