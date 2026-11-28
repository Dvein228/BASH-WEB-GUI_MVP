import os
from pathlib import Path

from dotenv import load_dotenv
from openai import OpenAI

ENV_PATH = Path(__file__).resolve().parent / ".env"
load_dotenv(dotenv_path=ENV_PATH, override=False)


def _setting(name, default=None):
    value = os.getenv(name)
    if value:
        return value
    try:
        import streamlit as st
        return st.secrets.get(name, default)
    except Exception:
        return default


def analyze_output(result):
    key = _setting("OPENROUTER_API_KEY")
    if not key:
        return "Не знайдено OPENROUTER_API_KEY. Додайте його до .env або Streamlit Secrets."

    try:
        client = OpenAI(base_url="https://openrouter.ai/api/v1", api_key=key)
        response = client.chat.completions.create(
            model=_setting("OPENROUTER_MODEL", "openrouter/free"),
            messages=[
                {
                    "role": "system",
                    "content": (
                        "Ти помічник для початківців Linux. "
                        "Українською просто пояснюй команду, результат і помилки. "
                        "Пропонуй лише безпечні дії."
                    ),
                },
                {
                    "role": "user",
                    "content": (
                        f"Команда: {result['command']}\n"
                        f"Код: {result['returncode']}\n"
                        f"Вивід: {result['stdout']}\n"
                        f"Помилки: {result['stderr']}"
                    ),
                },
            ],
        )
        return response.choices[0].message.content
    except Exception as error:
        return f"Не вдалося отримати відповідь від AI: {error}"
