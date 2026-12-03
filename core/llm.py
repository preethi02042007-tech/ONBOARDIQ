
import os

from dotenv import load_dotenv
from google import genai
from google.genai import types

# Load environment variables
load_dotenv()

# Read Gemini API key
API_KEY = os.getenv("GEMINI_API_KEY")

if not API_KEY:
    raise ValueError(
        "GEMINI_API_KEY is missing. Check your .env file."
    )

# Initialize Gemini client
client = genai.Client(
    api_key=API_KEY,
    http_options=types.HttpOptions(timeout=30000)
)

# Working Gemini model
MODEL_NAME = "gemini-3.5-flash-lite"


def ask_ai(question: str) -> str:
    """Generate an AI response for ONBOARDIQ."""

    if not question or not question.strip():
        return "Please enter a question."

    try:
        response = client.models.generate_content(
            model=MODEL_NAME,
            contents=question.strip()
        )

        if response.text:
            return response.text

        return "Gemini returned an empty response."

    except Exception as error:
        return f"AI service error: {error}"


if __name__ == "__main__":

    print("=" * 45)
    print("       ONBOARDIQ AI CONNECTION TEST")
    print("=" * 45)

    print("\nSending request to Gemini...\n")

    answer = ask_ai(
        "Introduce ONBOARDIQ as an intelligent corporate "
        "onboarding assistant in two sentences."
    )

    print("AI RESPONSE:")
    print("-" * 45)
    print(answer)
    print("-" * 45)
