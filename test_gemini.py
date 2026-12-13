
from assistant.gemini_service import test_gemini_connection


if __name__ == "__main__":

    print("\n================================")
    print(" AI DOCUMENT ASSISTANT")
    print(" GEMINI CONNECTION TEST")
    print("================================\n")

    try:
        answer = test_gemini_connection()

        print("Gemini connection successful!\n")
        print("Gemini Response:")
        print("----------------")
        print(answer)

    except Exception as error:
        print("\nGemini connection failed.")
        print("Error:", error)
