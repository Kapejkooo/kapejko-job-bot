"""Settings live in %APPDATA%\\KapejkoJobBot\\settings.json. Passwords and API keys go to the
Windows credential store (keyring) – never into the JSON file."""
import json
import os
from pathlib import Path

APP = "KapejkoJobBot"
DIR = Path(os.environ.get("APPDATA") or Path.home() / ".config") / APP
DIR.mkdir(parents=True, exist_ok=True)
SETTINGS = DIR / "settings.json"
SEEN = DIR / "seen.json"

DEFAULTS = {
    "lang": "de",
    "cv_path": "", "name": "", "wishes": "Softwareentwickler, Python Entwickler",
    "where": "Hamburg", "radius": 25, "days": 7, "homeoffice": False,
    "must": "", "exclude": "Praktikum, Werkstudent, Senior", "min_score": 30, "max_results": 30,
    "use_ba": True, "use_mail": False,
    "mail_user": "", "imap_host": "", "smtp_host": "", "smtp_port": 465, "send_mail": False, "mail_to": "",
    "auto_hours": 0,
    "provider": "builtin", "model_openai": "gpt-5.4-mini", "model_gemini": "gemini-3.5-flash-lite",
    "model_claude": "claude-haiku-5-5", "tone": "formal", "length": "medium",
}


def load():
    s = dict(DEFAULTS)
    try:
        s.update(json.loads(SETTINGS.read_text(encoding="utf-8")))
    except Exception:
        pass
    return s


def save(s):
    SETTINGS.write_text(json.dumps(s, indent=2, ensure_ascii=False), encoding="utf-8")


def get_secret(name):
    try:
        import keyring
        return keyring.get_password(APP, name) or ""
    except Exception:
        return ""


def set_secret(name, value):
    try:
        import keyring
        if value:
            keyring.set_password(APP, name, value)
        else:
            try:
                keyring.delete_password(APP, name)
            except Exception:
                pass
        return True
    except Exception:
        return False


def load_seen():
    try:
        return set(json.loads(SEEN.read_text(encoding="utf-8")))
    except Exception:
        return set()


def save_seen(keys):
    SEEN.write_text(json.dumps(sorted(keys)[-5000:]), encoding="utf-8")
