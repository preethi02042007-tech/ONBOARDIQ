
import os

from dotenv import load_dotenv
from google import genai
from google.genai import types

# Load environment variables from the project .env file.
load_dotenv()

# Gemini configuration
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")

GEMINI_MODEL = os.getenv(
    "GEMINI_MODEL",
    "gemini-3.5-flash-lite"
)

if not GEMINI_API_KEY:
    raise ValueError(
        "GEMINI_API_KEY is missing. Check your .env file."
    )

# Shared Gemini client
client = genai.Client(
    api_key=GEMINI_API_KEY,
    http_options=types.HttpOptions(timeout=30000)
)

# Backward-compatible constant names
API_KEY = GEMINI_API_KEY
MODEL_NAME = GEMINI_MODEL


def ask_ai(question: str) -> str:
    """
    Generate an AI response for the RAG pipeline.
    """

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
    """
    Generate a response for the Codebase Explainer.

    Args:
        prompt: Text prompt sent to Gemini.
        temperature: Controls response randomness.

    Returns:
        Generated response as a string.
    """

    if not isinstance(prompt, str) or not prompt.strip():
        raise ValueError("Prompt must not be empty.")

    if not isinstance(temperature, (int, float)):
        raise ValueError("Temperature must be a number.")

    if not 0 <= temperature <= 2:
        raise ValueError(
            "Temperature must be between 0 and 2."
        )

    try:
        response = client.models.generate_content(
            model=GEMINI_MODEL,
            contents=prompt.strip(),
            config={
                "temperature": temperature
            }
        )

        if not response.text:
            raise RuntimeError(
                "Gemini returned an empty response."
            )

        return response.text.strip()

    except Exception as error:
        raise RuntimeError(
            f"Gemini API request failed: {error}"
        ) from error


if __name__ == "__main__":

    print("=" * 50)
    print("ONBOARDIQ GEMINI CONNECTION TEST")
    print("=" * 50)

    print("Model:", GEMINI_MODEL)

    try:
        answer = generate_response(
            "Introduce ONBOARDIQ as an intelligent "
            "corporate onboarding assistant in two sentences."
        )

        print("\nGEMINI RESPONSE:")
        print("-" * 50)
        print(answer)
        print("-" * 50)
        print("\nGEMINI CONNECTION SUCCESSFUL!")

    except Exception as error:
        print("\nGEMINI CONNECTION FAILED:")
        print(error)
