import json
from pathlib import Path
from urllib.parse import urlparse

import httpx

HISTORY_FILE = Path(__file__).resolve().parent / "data" / "history.json"


def _url(value):
    parsed = urlparse((value or "").strip().rstrip("/"))
    host = (parsed.hostname or "").lower()
    if (
        parsed.scheme != "https"
        or not host.endswith(".trycloudflare.com")
        or parsed.username
        or parsed.password
        or parsed.port not in (None, 443)
        or parsed.path not in ("", "/")
        or parsed.query
        or parsed.fragment
    ):
        raise ValueError("Для тестового режиму потрібна HTTPS-адреса *.trycloudflare.com")
    return (value or "").strip().rstrip("/")


def _headers(token):
    if not token or len(token) < 32:
        raise ValueError("Agent token is missing or invalid")
    return {"Authorization": f"Bearer {token}"}


def get_agent_info(url, token):
    response = httpx.get(_url(url) + "/health", headers=_headers(token), timeout=15)
    response.raise_for_status()
    return response.json()


def resolve_directory(url, token, path, cwd):
    response = httpx.post(
        _url(url) + "/resolve-dir", headers=_headers(token),
        json={"path": path, "cwd": cwd}, timeout=15,
    )
    response.raise_for_status()
    return response.json()["path"]


def execute_command(url, token, command, flags, arguments, cwd):
    response = httpx.post(
        _url(url) + "/execute", headers=_headers(token),
        json={"command": command, "flags": flags, "arguments": arguments, "cwd": cwd},
        timeout=18,
    )
    response.raise_for_status()
    return response.json()


def load_history():
    if not HISTORY_FILE.exists():
        return []
    try:
        return json.loads(HISTORY_FILE.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, OSError):
        return []


def save_history(item):
    HISTORY_FILE.parent.mkdir(parents=True, exist_ok=True)
    history = load_history()
    history.append(item)
    HISTORY_FILE.write_text(
        json.dumps(history[-100:], ensure_ascii=False, indent=2), encoding="utf-8"
    )
