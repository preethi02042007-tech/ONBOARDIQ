
import os

from dotenv import load_dotenv
from google import genai


# Load environment variables from the project .env file.
load_dotenv()

GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")

# Use the recommended Gemini model.
GEMINI_MODEL = os.getenv(
    "GEMINI_MODEL",
    "gemini-3.5-flash-lite",
)


def generate_response(prompt, temperature=0.2):
    """
    Generate text using the Gemini API.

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
        raise ValueError("Temperature must be between 0 and 2.")

    if not GEMINI_API_KEY:
        raise RuntimeError(
            "GEMINI_API_KEY is missing. "
            "Please configure it in your .env file."
        )

    try:
        client = genai.Client(
            api_key=GEMINI_API_KEY
        )

        response = client.models.generate_content(
            model=GEMINI_MODEL,
            contents=prompt,
            config={
                "temperature": temperature,
            },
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
            "Explain what a software project README "
            "file is in two simple sentences."
        )

        print("\nGEMINI RESPONSE:")
        print("-" * 50)
        print(answer)

        print("\nGEMINI CONNECTION SUCCESSFUL!")

    except Exception as error:
        print("\nGEMINI CONNECTION FAILED:")
        print(error)
