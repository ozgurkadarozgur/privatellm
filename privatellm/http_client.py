from __future__ import annotations

from typing import Any

import requests


def post_json(
    url: str,
    *,
    headers: dict[str, str],
    payload: dict[str, Any],
    timeout_s: float,
) -> dict[str, Any]:
    """POST JSON and return decoded JSON as dict.

    Raises RuntimeError with useful context on HTTP / network errors.
    """

    try:
        r = requests.post(url, headers=headers, json=payload, timeout=timeout_s)
        r.raise_for_status()
        data = r.json()
        if not isinstance(data, dict):
            raise RuntimeError("Unexpected JSON response shape")
        return data
    except requests.HTTPError as exc:
        body = ""
        try:
            body = exc.response.text if exc.response is not None else ""
        except Exception:
            body = ""
        raise RuntimeError(f"OpenAI HTTP error: {exc}. Body: {body}") from exc
    except requests.RequestException as exc:
        raise RuntimeError(f"Network error calling OpenAI: {exc}") from exc
