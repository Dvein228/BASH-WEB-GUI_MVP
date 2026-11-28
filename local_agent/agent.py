"""Restricted Local Agent for BASH WEB GUI."""
import hmac
import secrets
import subprocess
from pathlib import Path
from typing import Literal

import uvicorn
from fastapi import FastAPI, Header, HTTPException
from pydantic import BaseModel, Field

CONFIG = Path.home() / ".config" / "bash-web-gui"
TOKEN_FILE = CONFIG / "agent_token"
HOME = Path.home().resolve()
MAX_OUTPUT = 200_000
MAX_FILE_SIZE = 2_000_000
FLAGS = {"ls": {"-l", "-a", "-h"}, "cat": {"-n", "-b"}, "grep": {"-n", "-i", "-w"}}
app = FastAPI(title="BASH WEB GUI Local Agent", docs_url=None, redoc_url=None)


def get_token():
    CONFIG.mkdir(parents=True, exist_ok=True)
    if TOKEN_FILE.exists():
        value = TOKEN_FILE.read_text(encoding="utf-8").strip()
        if len(value) >= 32:
            return value
    value = secrets.token_urlsafe(32)
    TOKEN_FILE.write_text(value, encoding="utf-8")
    TOKEN_FILE.chmod(0o600)
    return value


TOKEN = get_token()


def auth(authorization: str | None):
    if not authorization or not hmac.compare_digest(authorization, "Bearer " + TOKEN):
        raise HTTPException(status_code=401, detail="Invalid Agent token")


def checked_path(raw: str, cwd: str):
    path = Path(raw).expanduser()
    if not path.is_absolute():
        path = Path(cwd) / path
    try:
        resolved = path.resolve(strict=True)
        resolved.relative_to(HOME)
        return resolved
    except (OSError, ValueError):
        raise HTTPException(status_code=400, detail="Path must exist inside your home directory")


class DirInput(BaseModel):
    path: str = Field(min_length=1, max_length=1024)
    cwd: str = Field(min_length=1, max_length=1024)


class CommandInput(BaseModel):
    command: Literal["ls", "cat", "grep"]
    flags: list[str] = Field(default_factory=list, max_length=5)
    arguments: list[str] = Field(default_factory=list, max_length=2)
    cwd: str = Field(min_length=1, max_length=1024)


@app.get("/health")
def health(authorization: str | None = Header(default=None)):
    auth(authorization)
    return {"status": "ok", "home": str(HOME), "allowed_commands": sorted(FLAGS)}


@app.post("/resolve-dir")
def resolve_dir(data: DirInput, authorization: str | None = Header(default=None)):
    auth(authorization)
    path = checked_path(data.path, data.cwd)
    if not path.is_dir():
        raise HTTPException(status_code=400, detail="Not a directory")
    return {"path": str(path)}


@app.post("/execute")
def execute(data: CommandInput, authorization: str | None = Header(default=None)):
    auth(authorization)
    if any(flag not in FLAGS[data.command] for flag in data.flags):
        raise HTTPException(status_code=400, detail="Unsupported flag")
    cwd = checked_path(data.cwd, str(HOME))
    if not cwd.is_dir():
        raise HTTPException(status_code=400, detail="Working directory is not a directory")

    if data.command == "ls":
        if len(data.arguments) > 1:
            raise HTTPException(status_code=400, detail="ls accepts at most one path")
        target = checked_path(data.arguments[0], str(cwd)) if data.arguments else cwd
        if not target.is_dir():
            raise HTTPException(status_code=400, detail="Target is not a directory")
        argv = ["ls", *data.flags, "--", str(target)]
    elif data.command == "cat":
        if len(data.arguments) != 1:
            raise HTTPException(status_code=400, detail="cat requires one file")
        target = checked_path(data.arguments[0], str(cwd))
        if not target.is_file() or target.stat().st_size > MAX_FILE_SIZE:
            raise HTTPException(status_code=400, detail="File must be regular and no larger than 2 MB")
        argv = ["cat", *data.flags, "--", str(target)]
    else:
        if len(data.arguments) != 2:
            raise HTTPException(status_code=400, detail="grep requires a pattern and one file")
        pattern, filename = data.arguments
        if not pattern or len(pattern) > 256:
            raise HTTPException(status_code=400, detail="Pattern must contain 1-256 characters")
        target = checked_path(filename, str(cwd))
        if not target.is_file() or target.stat().st_size > MAX_FILE_SIZE:
            raise HTTPException(status_code=400, detail="File must be regular and no larger than 2 MB")
        argv = ["grep", *data.flags, "--", pattern, str(target)]

    try:
        result = subprocess.run(argv, cwd=str(cwd), capture_output=True, text=True, timeout=10, check=False)
    except subprocess.TimeoutExpired:
        raise HTTPException(status_code=408, detail="Command timed out after 10 seconds")
    stdout = result.stdout[:MAX_OUTPUT]
    stderr = result.stderr[:MAX_OUTPUT]
    if len(result.stdout) > MAX_OUTPUT:
        stdout += "\n[Output truncated]"
    if len(result.stderr) > MAX_OUTPUT:
        stderr += "\n[Error output truncated]"
    return {"command": " ".join(argv), "stdout": stdout, "stderr": stderr, "returncode": result.returncode}


if __name__ == "__main__":
    print("BASH WEB GUI Local Agent")
    print(f"Home: {HOME}")
    print(f"Agent token: {TOKEN}")
    print("Keep the token private. Run Cloudflare Tunnel in another terminal.")
    uvicorn.run(app, host="127.0.0.1", port=8765, log_level="warning")
