
from google import genai

from config import GEMINI_API_KEY, GEMINI_MODEL


# Initialize Gemini client
client = genai.Client(api_key=GEMINI_API_KEY)


def generate_response(prompt, system_instruction=None):
    """
    Generate an AI response using the Gemini API.

    Args:
        prompt (str): User's question or prompt.
        system_instruction (str, optional): Instructions for Gemini.

    Returns:
        str: Gemini's generated response.
    """

    if not prompt or not prompt.strip():
        raise ValueError("Prompt cannot be empty.")

    try:
        response = client.models.generate_content(
            model=GEMINI_MODEL,
            contents=prompt,
            config={
                "system_instruction": system_instruction
            } if system_instruction else None
        )

        if not response.text:
            raise RuntimeError("Gemini returned an empty response.")

        return response.text.strip()

    except Exception as error:
        print(f"Gemini API Error: {error}")
        raise


def test_gemini_connection():
    """
    Test the Gemini API connection.
    """

    response = generate_response(
        "Explain what Artificial Intelligence is in three simple sentences."
    )

    return response
