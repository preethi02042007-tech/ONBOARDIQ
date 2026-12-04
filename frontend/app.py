
import streamlit as st
import tempfile
import shutil
from pathlib import Path
from unittest.mock import patch

from codebase.zip_handler import extract_project_zip
from codebase.project_analyzer import analyze_project
from codebase.readme_analyzer import analyze_readme
from codebase.code_reader import read_project_source_files
from codebase.codebase_qa import ask_codebase_question


st.set_page_config(
    page_title="ONBOARDIQ | Codebase Explainer",
    page_icon="💻",
    layout="wide",
)

st.title("💻 ONBOARDIQ")
st.subheader("Smart Codebase Explainer")
st.write(
    "Upload a software project ZIP, understand its structure, "
    "explore source code, and ask AI questions about the project."
)

st.divider()

# Initialize session state.
defaults = {
    "project_path": None,
    "project_info": None,
    "readme_info": None,
    "source_files": None,
    "project_temp_dir": None,
}

for key, value in defaults.items():
    if key not in st.session_state:
        st.session_state[key] = value


# -------------------------------
# PROJECT UPLOAD
# -------------------------------

st.header("1. Upload Your Project")

uploaded_file = st.file_uploader(
    "Choose a project ZIP file",
    type=["zip"],
)

if uploaded_file is not None:

    if st.button("Analyze Project", type="primary"):

        temp_dir = tempfile.mkdtemp(prefix="onboardiq_")
        temp_path = Path(temp_dir)
        zip_path = temp_path / "uploaded_project.zip"

        try:
            with open(zip_path, "wb") as file:
                file.write(uploaded_file.getvalue())

            with st.spinner("Extracting and analyzing project..."):

                # Extract ZIP.
                with patch(
                    "codebase.zip_handler.UPLOAD_DIR",
                    temp_path / "uploads",
                ):
                    project_path = extract_project_zip(
                        zip_path,
                        "uploaded_project",
                    )

                # Analyze project structure.
                project_info = analyze_project(project_path)

                # Analyze README if available.
                try:
                    readme_info = analyze_readme(project_path)
                except FileNotFoundError:
                    readme_info = None

                # Read source files.
                source_files = read_project_source_files(
                    project_path
                )

            # Remove previous temporary project after new success.
            old_temp_dir = st.session_state.project_temp_dir

            if old_temp_dir:
                shutil.rmtree(old_temp_dir, ignore_errors=True)

            # Save new results.
            st.session_state.project_path = str(project_path)
            st.session_state.project_info = project_info
            st.session_state.readme_info = readme_info
            st.session_state.source_files = source_files
            st.session_state.project_temp_dir = temp_dir

            st.success("Project uploaded and analyzed successfully!")

        except Exception as error:
            shutil.rmtree(temp_dir, ignore_errors=True)
            st.error(f"Project analysis failed: {error}")


# -------------------------------
# DISPLAY PROJECT
# -------------------------------

if st.session_state.project_path:

    project_info = st.session_state.project_info
    readme_info = st.session_state.readme_info
    source_files = st.session_state.source_files

    st.divider()
    st.header("2. Project Overview")

    col1, col2, col3 = st.columns(3)

    col1.metric("Project Files", project_info["total_files"])
    col2.metric("Directories", project_info["total_directories"])
    col3.metric("Source Files Read", len(source_files))

    st.subheader("Detected Languages")

    languages = project_info.get("languages", {})

    if languages:
        st.write(", ".join(
            f"{language}: {count}"
            for language, count in languages.items()
        ))
    else:
        st.info("No programming languages detected.")

    st.subheader("Project Structure")
    st.code(project_info["tree"], language="text")

    # -------------------------------
    # README
    # -------------------------------

    st.divider()
    st.header("3. README Documentation")

    if readme_info:

        st.write(
            readme_info["project_description"]
            or "No project description found."
        )

        if readme_info["headings"]:
            st.write("**Documentation headings:**")

            for heading in readme_info["headings"]:
                st.write(f"- {heading}")

        with st.expander("Installation Instructions"):
            st.markdown(
                readme_info["installation_instructions"]
                or "No installation instructions found."
            )

        with st.expander("Usage Instructions"):
            st.markdown(
                readme_info["usage_instructions"]
                or "No usage instructions found."
            )

        with st.expander("View Complete README"):
            st.markdown(readme_info["content"])

    else:
        st.info("No README file was found in this project.")

    # -------------------------------
    # SOURCE CODE EXPLORER
    # -------------------------------

    st.divider()
    st.header("4. Source Code Explorer")

    if source_files:

        file_options = [
            item.get("relative_path", item["file_name"])
            for item in source_files
        ]

        selected_file = st.selectbox(
            "Select a source file",
            file_options,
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

    # -------------------------------
    # CODEBASE QUESTIONS
    # -------------------------------

    st.divider()
    st.header("5. Ask Questions About Your Code")

    question = st.text_area(
        "Enter your question",
        placeholder="Example: Explain how main.py works.",
    )

    if st.button("Ask ONBOARDIQ", type="primary"):

        if not question.strip():
            st.warning("Please enter a question.")

        else:
            try:
                with st.spinner("ONBOARDIQ is analyzing your code..."):

                    result = ask_codebase_question(
                        st.session_state.project_path,
                        question,
                    )

                st.subheader("AI Answer")
                st.markdown(result["answer"])

                if result["context_truncated"]:
                    st.warning(
                        "The project context was shortened "
                        "to fit the configured context limit."
                    )

            except Exception as error:
                st.error(f"Unable to answer your question: {error}")


st.divider()

st.caption(
    "ONBOARDIQ | Smart Campus-to-Corporate Onboarding & Policy Copilot"
)
