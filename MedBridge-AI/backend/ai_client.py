"""OpenAI connection for MedBridge AI.

Reads credentials from the existing local .streamlit/secrets.toml file,
or from an OPENAI_API_KEY environment variable. Never prints the key.
"""

import os
from pathlib import Path
import tomllib

from openai import OpenAI

MODEL = "gpt-5-mini"
PROJECT_ROOT = Path(__file__).resolve().parents[1]


class APISetupError(Exception):
    """A friendly setup issue, safe to show to the user."""


def get_api_key() -> str:
    # Support a deployment environment variable later on.
    key = os.environ.get("OPENAI_API_KEY", "").strip()
    if key:
        return key

    # Read the file that the user has already created. This also works
    # for the one-off command-line connection test.
    secrets_path = PROJECT_ROOT / ".streamlit" / "secrets.toml"
    if secrets_path.is_file():
        try:
            with secrets_path.open("rb") as file:
                settings = tomllib.load(file)
        except (OSError, tomllib.TOMLDecodeError) as exc:
            raise APISetupError(
                "Your .streamlit/secrets.toml file could not be read. "
                "Check its TOML formatting and quotation marks."
            ) from exc

        key = settings.get("OPENAI_API_KEY", "")
        if isinstance(key, str) and key.strip():
            if "PASTE_YOUR" in key.upper():
                raise APISetupError(
                    "Replace the placeholder text in .streamlit/secrets.toml "
                    "with your own API key."
                )
            return key.strip()

    # On Streamlit hosting, secrets may be configured without a local file.
    try:
        import streamlit as st
        key = st.secrets.get("OPENAI_API_KEY", "")
        if isinstance(key, str) and key.strip():
            return key.strip()
    except (FileNotFoundError, KeyError):
        pass

    raise APISetupError(
        "OPENAI_API_KEY was not found. Confirm that you saved it in "
        "MedBridge-AI/.streamlit/secrets.toml."
    )


def create_client() -> OpenAI:
    # Give the app bounded waiting time and avoid many surprise retries.
    return OpenAI(api_key=get_api_key(), timeout=30.0, max_retries=0)
