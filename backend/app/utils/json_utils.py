import json
from typing import Any


def safe_json_loads(value: str | None, fallback: Any = None) -> Any:
    if fallback is None:
        fallback = []

    if not value:
        return fallback

    try:
        return json.loads(value)
    except Exception:
        return fallback