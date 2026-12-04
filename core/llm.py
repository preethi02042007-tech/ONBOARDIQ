
import os

import streamlit as st
from dotenv import load_dotenv
from google import genai
from google.genai import types


# Load local .env when running on your computer
load_dotenv()


def get_config_value(name, default=None):
    """Read configuration from environment variables or Streamlit Secrets."""

    value = os.getenv(name)

    if value:
        return value

    try:
        return st.secrets.get(name, default)
    except Exception:
        return default


# Gemini configuration
GEMINI_API_KEY = get_config_value("GEMINI_API_KEY")

GEMINI_MODEL = get_config_value(
    "GEMINI_MODEL",
    "gemini-3.5-flash-lite"
)

if not GEMINI_API_KEY:
    raise ValueError(
        "GEMINI_API_KEY is missing. "
        "Configure it in your local .env or Streamlit Cloud Secrets."
    )


# Shared Gemini client
client = genai.Client(
    api_key=GEMINI_API_KEY,
    http_options=types.HttpOptions(timeout=30000)
)


# Backward-compatible names
API_KEY = GEMINI_API_KEY
MODEL_NAME = GEMINI_MODEL


def ask_ai(question: str) -> str:
    """Generate a response for the RAG pipeline."""

    if not isinstance(question, str) or not question.strip():
        return "Please enter a question."

    try:
        response = client.models.generate_content(
            model=GEMINI_MODEL,
            contents=question.strip()
        )

        if response.text:
            return response.text.strip()

        return "Gemini returned an empty response."

    except Exception as error:
        return f"AI service error: {error}"


def generate_response(prompt, temperature=0.2):
    """Generate a response for the Codebase Explainer."""

    if not isinstance(prompt, str) or not prompt.strip():
        raise ValueError("Prompt must not be empty.")

    if not isinstance(temperature, (int, float)):
        raise ValueError("Temperature must be a number.")

    if not 0 <= temperature <= 2:
        raise ValueError("Temperature must be between 0 and 2.")

    try:
        response = client.models.generate_content(
            model=GEMINI_MODEL,
            contents=prompt.strip(),
            config={"temperature": temperature}
        )

        if not response.text:
            raise RuntimeError("Gemini returned an empty response.")

        return response.text.strip()

    except Exception as error:
        raise RuntimeError(
            f"Gemini API request failed: {error}"
        ) from error
