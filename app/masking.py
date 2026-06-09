from typing import Any

from app.config import settings

_REDACTED = "**REDACTED**"


def mask_sensitive(data: Any, _depth: int = 0) -> Any:
    """
    Recursively walk a dict/list and replace values whose keys match
    the configured sensitive-keys set with a redaction marker.

    Depth cap at 20 prevents infinite recursion on pathological input.
    """
    if _depth > 20:
        return data

    if isinstance(data, dict):
        return {
            k: _REDACTED if k.lower() in settings.sensitive_keys_set
            else mask_sensitive(v, _depth + 1)
            for k, v in data.items()
        }

    if isinstance(data, list):
        return [mask_sensitive(item, _depth + 1) for item in data]

    return data
