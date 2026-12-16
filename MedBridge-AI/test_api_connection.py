"""Run from the MedBridge-AI project folder to check API access."""

from openai import (
    APIConnectionError,
    APIStatusError,
    AuthenticationError,
    OpenAIError,
    RateLimitError,
)
from backend.ai_client import APISetupError, MODEL, create_client


def main() -> None:
    print("Testing the MedBridge AI connection (your key will not be printed)...")
    try:
        client = create_client()
        response = client.responses.create(
            model=MODEL,
            instructions="Reply with only the English word CONNECTED.",
            input="Connection test; no patient information.",
            max_output_tokens=400,
            store=False,
        )
        if (response.output_text or "").strip():
            print("SUCCESS: MedBridge-AI connected to the OpenAI API.")
            print(f"Model: {MODEL}")
        else:
            print("The API responded, but returned no text. Check the model and try again.")
    except APISetupError as exc:
        print(f"SETUP ISSUE: {exc}")
    except AuthenticationError:
        print("AUTHENTICATION ERROR: Check your secret API key.")
    except RateLimitError:
        print("BILLING/RATE LIMIT: Check available API credits, project quota and limits.")
    except APIConnectionError:
        print("CONNECTION ERROR: Check your internet connection and network settings.")
    except APIStatusError as exc:
        print(f"API ERROR: HTTP {exc.status_code}.")
        if exc.status_code == 404:
            print("The requested model may not be available to your API project.")
    except OpenAIError:
        print("API ERROR: The request failed. Please check your API account and retry.")


if __name__ == "__main__":
    main()
