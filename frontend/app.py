
import sys
import streamlit as st
import tempfile
import shutil

from pathlib import Path
from unittest.mock import patch


# ==================================================
# PROJECT ROOT - IMPORTANT IMPORT FIX
# ==================================================

PROJECT_ROOT = Path(__file__).resolve().parent.parent

if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))


# ==================================================
# ONBOARDIQ MODULE IMPORTS
# ==================================================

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


# ==================================================
# PAGE CONFIGURATION
# ==================================================

st.set_page_config(
    page_title="ONBOARDIQ | Onboarding Copilot",
    page_icon="🎓",
    layout="wide",
)


# ==================================================
# SESSION STATE
# ==================================================

defaults = {
    "project_path": None,
    "project_info": None,
    "readme_info": None,
    "source_files": None,
    "project_temp_dir": None,
    "employee_id": "EMP001",
    "agent_history": [],
}

for key, value in defaults.items():

    if key not in st.session_state:
        st.session_state[key] = value


# ==================================================
# SIDEBAR NAVIGATION
# ==================================================

st.sidebar.title("🎓 ONBOARDIQ")

st.sidebar.caption(
    "Smart Campus-to-Corporate Onboarding & Policy Copilot"
)

page = st.sidebar.radio(
    "Navigation",
    [
        "Home",
        "Policy Assistant",
        "Onboarding Agent",
        "Codebase Explainer",
    ],
)

st.sidebar.divider()

st.sidebar.subheader("Employee Profile")

st.session_state.employee_id = st.sidebar.text_input(
    "Employee ID",
    value=st.session_state.employee_id,
)

st.sidebar.divider()

try:

    document_count = get_document_count()

    st.sidebar.metric(
        "Indexed Policy Chunks",
        document_count,
    )

except Exception as error:

    st.sidebar.warning(
        f"Policy database unavailable: {error}"
    )


# ==================================================
# HOME PAGE
# ==================================================

if page == "Home":

    st.title("🎓 Welcome to ONBOARDIQ")

    st.subheader(
        "Your AI-powered Campus-to-Corporate Onboarding Copilot"
    )

    st.write(
        "ONBOARDIQ brings company policy intelligence, "
        "onboarding automation and codebase understanding "
        "into one platform."
    )

    st.divider()

    col1, col2, col3 = st.columns(3)

    with col1:

        st.subheader("📚 Policy Assistant")

        st.write(
            "Upload company policy PDFs and ask questions "
            "with document-based answers and page citations."
        )

    with col2:

        st.subheader("🤖 Onboarding Agent")

        st.write(
            "Generate onboarding checklists, request software "
            "access and schedule mentor meetings."
        )

    with col3:

        st.subheader("💻 Codebase Explainer")

        st.write(
            "Upload a software project ZIP, explore its "
            "structure and ask AI questions about its code."
        )

    st.divider()

    st.subheader("Platform Modules")

    st.success("RAG Document Intelligence integrated")

    st.success("Agentic Automation integrated")

    st.success("Codebase Explainer integrated")

    st.info(
        "Choose a module from the sidebar to get started."
    )


# ==================================================
# POLICY ASSISTANT
# ==================================================

elif page == "Policy Assistant":

    st.title("📚 Company Policy Assistant")

    st.write(
        "Upload company policy documents and ask questions. "
        "Answers are generated using retrieved document content."
    )

    st.divider()

    # PDF UPLOAD

    st.header("1. Upload Policy Documents")

    uploaded_pdfs = st.file_uploader(
        "Choose company policy PDF files",
        type=["pdf"],
        accept_multiple_files=True,
        key="policy_pdf_upload",
    )

    if st.button(
        "Process Policy Documents",
        type="primary",
    ):

        if not uploaded_pdfs:

            st.warning(
                "Please upload at least one PDF."
            )

        else:

            for pdf in uploaded_pdfs:

                try:

                    with st.spinner(
                        f"Processing {pdf.name}..."
                    ):

                        result = ingest_policy_pdf(
                            pdf,
                            source_name=pdf.name,
                        )

                    st.success(
                        f"{result['source']} processed successfully"
                    )

                    st.write(
                        f"Pages: {result['pages_processed']} | "
                        f"Chunks created: {result['chunks_created']} | "
                        f"Chunks stored: {result['chunks_stored']}"
                    )

                except Exception as error:

                    st.error(
                        f"Could not process {pdf.name}: {error}"
                    )

    st.divider()

    # ASK POLICY QUESTION

    st.header("2. Ask a Policy Question")

    question = st.text_area(
        "Enter your question",
        placeholder=(
            "Example: What is the company's work-from-home policy?"
        ),
        key="policy_question",
    )

    if st.button(
        "Ask Policy Assistant",
        type="primary",
    ):

        if not question.strip():

            st.warning(
                "Please enter a question."
            )

        else:

            try:

                with st.spinner(
                    "Searching policy documents and generating answer..."
                ):

                    result = ask_company_policy(question)

                st.subheader("AI Answer")

                st.markdown(
                    result["answer"]
                )

                st.subheader("Retrieved Sources")

                if result["sources"]:

                    for source in result["sources"]:

                        st.write(
                            f"📄 {source['document']} "
                            f"| Page {source['page']}"
                        )

                else:

                    st.info(
                        "No sufficiently relevant sources found."
                    )

            except Exception as error:

                st.error(
                    f"Unable to answer policy question: {error}"
                )


# ==================================================
# ONBOARDING AGENT
# ==================================================

elif page == "Onboarding Agent":

    st.title("🤖 Agentic Onboarding Assistant")

    st.write(
        "Make onboarding requests using natural language."
    )

    st.info(
        f"Current Employee ID: {st.session_state.employee_id}"
    )

    st.divider()

    st.subheader("Example Requests")

    st.markdown(
        """
        - Generate my onboarding checklist
        - I need GitHub access
        - I need Python software access
        - Schedule a mentor meeting on 2026-12-10 at 14:30
        - Mark task 1 as complete
        """
    )

    st.divider()

    st.subheader("Ask ONBOARDIQ")

    agent_message = st.text_area(
        "Enter your request",
        placeholder="Example: Generate my onboarding checklist",
        key="agent_message",
    )

    if st.button(
        "Submit Request",
        type="primary",
    ):

        if not st.session_state.employee_id.strip():

            st.warning(
                "Please enter an Employee ID in the sidebar."
            )

        elif not agent_message.strip():

            st.warning(
                "Please enter a request."
            )

        else:

            try:

                with st.spinner(
                    "ONBOARDIQ is processing your request..."
                ):

                    result = process_request(
                        agent_message.strip(),
                        st.session_state.employee_id.strip(),
                    )

                st.session_state.agent_history.append(
                    result
                )

                st.subheader("Agent Response")

                response = result["agent_response"]

                if isinstance(response, dict):

                    if "message" in response:

                        st.write(
                            response["message"]
                        )

                    if "result" in response:

                        st.json(
                            response["result"]
                        )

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

                else:

                    st.write(response)

                st.caption(
                    "Demo note: software tickets and mentor meetings "
                    "are simulated workflows, not live external bookings."
                )

            except Exception as error:

                st.error(
                    f"Agent request failed: {error}"
                )

    # RECENT REQUESTS

    if st.session_state.agent_history:

        st.divider()

        st.subheader("Recent Requests")

        for index, item in enumerate(
            reversed(
                st.session_state.agent_history[-5:]
            ),
            start=1,
        ):

            with st.expander(
                f"Request {index}"
            ):

                st.write(
                    "Request:",
                    item["request"],
                )

                st.json(
                    item["agent_response"]
                )


# ==================================================
# CODEBASE EXPLAINER
# ==================================================

elif page == "Codebase Explainer":

    st.title("💻 Smart Codebase Explainer")

    st.write(
        "Upload a software project ZIP, understand its structure, "
        "explore source code and ask AI questions."
    )

    st.divider()

    # PROJECT UPLOAD

    st.header("1. Upload Your Project")

    uploaded_file = st.file_uploader(
        "Choose a project ZIP file",
        type=["zip"],
        key="codebase_zip_upload",
    )

    if uploaded_file is not None:

        if st.button(
            "Analyze Project",
            type="primary",
        ):

            temp_dir = tempfile.mkdtemp(
                prefix="onboardiq_"
            )

            temp_path = Path(temp_dir)

            zip_path = (
                temp_path / "uploaded_project.zip"
            )

            try:

                with open(zip_path, "wb") as file:

                    file.write(
                        uploaded_file.getvalue()
                    )

                with st.spinner(
                    "Extracting and analyzing project..."
                ):

                    # SAFE ZIP EXTRACTION

                    with patch(
                        "codebase.zip_handler.UPLOAD_DIR",
                        temp_path / "uploads",
                    ):

                        project_path = extract_project_zip(
                            zip_path,
                            "uploaded_project",
                        )

                    # PROJECT ANALYSIS

                    project_info = analyze_project(
                        project_path
                    )

                    # README ANALYSIS

                    try:

                        readme_info = analyze_readme(
                            project_path
                        )

                    except FileNotFoundError:

                        readme_info = None

                    # SOURCE CODE READING

                    source_files = read_project_source_files(
                        project_path
                    )

                # REMOVE OLD PROJECT TEMP DIRECTORY

                old_temp_dir = (
                    st.session_state.project_temp_dir
                )

                if old_temp_dir:

                    shutil.rmtree(
                        old_temp_dir,
                        ignore_errors=True,
                    )

                # SAVE PROJECT INFORMATION

                st.session_state.project_path = str(
                    project_path
                )

                st.session_state.project_info = (
                    project_info
                )

                st.session_state.readme_info = (
                    readme_info
                )

                st.session_state.source_files = (
                    source_files
                )

                st.session_state.project_temp_dir = (
                    temp_dir
                )

                st.success(
                    "Project uploaded and analyzed successfully!"
                )

            except Exception as error:

                shutil.rmtree(
                    temp_dir,
                    ignore_errors=True,
                )

                st.error(
                    f"Project analysis failed: {error}"
                )

    # DISPLAY PROJECT

    if st.session_state.project_path:

        project_info = (
            st.session_state.project_info
        )

        readme_info = (
            st.session_state.readme_info
        )

        source_files = (
            st.session_state.source_files
        )

        st.divider()

        st.header("2. Project Overview")

        col1, col2, col3 = st.columns(3)

        col1.metric(
            "Project Files",
            project_info["total_files"],
        )

        col2.metric(
            "Directories",
            project_info["total_directories"],
        )

        col3.metric(
            "Source Files Read",
            len(source_files),
        )

        # LANGUAGES

        st.subheader("Detected Languages")

        languages = project_info.get(
            "languages",
            {},
        )

        if languages:

            st.write(
                ", ".join(
                    f"{language}: {count}"
                    for language, count in languages.items()
                )
            )

        else:

            st.info(
                "No programming languages detected."
            )

        # PROJECT TREE

        st.subheader("Project Structure")

        st.code(
            project_info["tree"],
            language="text",
        )

        # README

        st.divider()

        st.header("3. README Documentation")

        if readme_info:

            st.write(
                readme_info["project_description"]
                or "No project description found."
            )

            if readme_info["headings"]:

                st.write(
                    "**Documentation headings:**"
                )

                for heading in readme_info["headings"]:

                    st.write(
                        f"- {heading}"
                    )

            with st.expander(
                "Installation Instructions"
            ):

                st.markdown(
                    readme_info["installation_instructions"]
                    or "No installation instructions found."
                )

            with st.expander(
                "Usage Instructions"
            ):

                st.markdown(
                    readme_info["usage_instructions"]
                    or "No usage instructions found."
                )

            with st.expander(
                "View Complete README"
            ):

                st.markdown(
                    readme_info["content"]
                )

        else:

            st.info(
                "No README file was found in this project."
            )

        # SOURCE CODE EXPLORER

        st.divider()

        st.header("4. Source Code Explorer")

        if source_files:

            file_options = [
                item.get(
                    "relative_path",
                    item["file_name"],
                )
                for item in source_files
            ]

            selected_file = st.selectbox(
                "Select a source file",
                file_options,
            )

            selected_source = next(
                item
                for item in source_files
                if item.get(
                    "relative_path",
                    item["file_name"],
                ) == selected_file
            )

            st.caption(
                f"Lines: {selected_source['total_lines']} | "
                f"Size: {selected_source['size_bytes']} bytes"
            )

            st.code(
                selected_source["content"]
            )

        else:

            st.info(
                "No supported source files were found."
            )

        # CODEBASE QUESTIONS

        st.divider()

        st.header("5. Ask Questions About Your Code")

        code_question = st.text_area(
            "Enter your question",
            placeholder="Example: Explain how main.py works.",
            key="codebase_question",
        )

        if st.button(
            "Ask Codebase Assistant",
            type="primary",
        ):

            if not code_question.strip():

                st.warning(
                    "Please enter a question."
                )

            else:

                try:

                    with st.spinner(
                        "ONBOARDIQ is analyzing your code..."
                    ):

                        result = ask_codebase_question(
                            st.session_state.project_path,
                            code_question,
                        )

                    st.subheader("AI Answer")

                    st.markdown(
                        result["answer"]
                    )

                    if result["context_truncated"]:

                        st.warning(
                            "The project context was shortened "
                            "to fit the configured context limit."
                        )

                except Exception as error:

                    st.error(
                        f"Unable to answer your question: {error}"
                    )


# ==================================================
# FOOTER
# ==================================================

st.divider()

st.caption(
    "ONBOARDIQ | Smart Campus-to-Corporate Onboarding & Policy Copilot"
)
