"""Local preferences; credentials live exclusively in the OS keychain."""
import json
import os
from pathlib import Path
import keyring
from keyring.errors import PasswordDeleteError

SERVICE = "TargetDiscoveryAgent"
ACCOUNT = "model-api-key"
PATH = Path.home() / "Library/Application Support/TargetDiscoveryAgent/model.json"


def load():
    if not PATH.exists():
        return {}
    settings = json.loads(PATH.read_text())
    settings["api_key"] = keyring.get_password(SERVICE, ACCOUNT) or ""
    return settings


def save(base_url, model, timeout, api_key):
    from .model_client import ModelClient
    client = ModelClient(base_url, api_key, model, timeout)
    PATH.parent.mkdir(parents=True, exist_ok=True)
    keyring.set_password(SERVICE, ACCOUNT, client.api_key)
    data = {"base_url": client.base_url, "model": client.model, "timeout": int(timeout)}
    temp = PATH.with_suffix(".tmp")
    temp.write_text(json.dumps(data, ensure_ascii=False, indent=2))
    os.chmod(temp, 0o600)
    temp.replace(PATH)


def clear():
    try:
        keyring.delete_password(SERVICE, ACCOUNT)
    except PasswordDeleteError:
        pass
    PATH.unlink(missing_ok=True)
