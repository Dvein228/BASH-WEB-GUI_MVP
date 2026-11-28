import json
import subprocess
from pathlib import Path

HISTORY_FILE = Path(__file__).resolve().parent / "data" / "history.json"

def execute_command(argv, working_directory):
    result = subprocess.run(argv, cwd=working_directory, capture_output=True,
                            text=True, timeout=15, check=False)
    return {"stdout": result.stdout, "stderr": result.stderr, "returncode": result.returncode}

def load_history():
    if not HISTORY_FILE.exists(): return []
    try: return json.loads(HISTORY_FILE.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, OSError): return []

def save_history(item):
    HISTORY_FILE.parent.mkdir(parents=True, exist_ok=True)
    history = load_history()
    history.append(item)
    HISTORY_FILE.write_text(json.dumps(history[-100:], ensure_ascii=False, indent=2), encoding="utf-8")
