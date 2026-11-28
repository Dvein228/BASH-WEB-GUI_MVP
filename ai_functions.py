
import os
from pathlib import Path
from dotenv import load_dotenv
from openai import OpenAI

# Завантаження .env з кореневої папки проєкту
ENV_PATH = Path(__file__).resolve().parent / ".env"
load_dotenv(dotenv_path=ENV_PATH, override=True)


def analyze_output(result):
    key = os.getenv("OPENROUTER_API_KEY")

    if not key:
        return "Не знайдено OPENROUTER_API_KEY. Перевір файл .env."

    try:
        client = OpenAI(
            base_url="https://openrouter.ai/api/v1",
            api_key=key
        )

        response = client.chat.completions.create(
            model=os.getenv("OPENROUTER_MODEL", "openrouter/free"),
            messages=[
                {
                    "role": "system",
                    "content": (
                        "Ти помічник для початківців Linux. "
                        "Українською просто пояснюй команду, "
                        "результат і помилки. Пропонуй лише безпечні дії."
                    )
                },
                {
                    "role": "user",
                    "content": (
                        f"Команда: {result['command']}\n"
                        f"Код: {result['returncode']}\n"
                        f"Вивід: {result['stdout']}\n"
                        f"Помилки: {result['stderr']}"
                    )
                }
            ],
        )

        return response.choices[0].message.content

    except Exception as error:
        return f"Не вдалося отримати відповідь від AI: {error}"
