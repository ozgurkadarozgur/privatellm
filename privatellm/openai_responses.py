from __future__ import annotations

import json
from typing import Any

from privatellm.config import Settings
from privatellm.http_client import post_json


OPENAI_RESPONSES_URL = "https://api.openai.com/v1/responses"


def create_response(*, settings: Settings, input_text: str) -> dict[str, Any]:
    """Call OpenAI Responses API with minimal text-only payload."""

    headers = {
        "Authorization": f"Bearer {settings.api_key}",
        "Content-Type": "application/json",
    }

    payload: dict[str, Any] = {
        "model": settings.model,
        "input": input_text,
        "temperature": settings.temperature,
        "max_output_tokens": settings.max_output_tokens,
    }

    return post_json(
        OPENAI_RESPONSES_URL,
        headers=headers,
        payload=payload,
        timeout_s=settings.timeout_s,
    )


def create_json_schema_response(
    *,
    settings: Settings,
    input_text: str,
    json_schema: dict[str, Any],
) -> dict[str, Any]:
    """Call OpenAI Responses API and request a strict JSON Schema output.

    The Responses API will still typically return JSON as text inside the normal
    `output[].content[]` items. Use `extract_output_json(...)` to parse it.
    """

    headers = {
        "Authorization": f"Bearer {settings.api_key}",
        "Content-Type": "application/json",
    }

    # `json_schema` is expected to be the “schema descriptor” object we build in
    # the service layer, i.e. it contains: {name, strict, schema}.
    # The Responses API expects those fields directly under `text.format`.
    schema_name = json_schema.get("name") if isinstance(json_schema, dict) else None
    schema_strict = json_schema.get("strict") if isinstance(json_schema, dict) else None
    schema_body = json_schema.get("schema") if isinstance(json_schema, dict) else None

    payload: dict[str, Any] = {
        "model": settings.model,
        "input": input_text,
        "temperature": settings.temperature,
        "max_output_tokens": settings.max_output_tokens,
        # Responses API (2025+): `response_format` moved under `text.format`.
        # See: https://platform.openai.com/docs/api-reference/responses/create
        "text": {
            "format": {
                "type": "json_schema",
                # Required by API:
                "name": schema_name,
                # Required by API for strict schema enforcement:
                "strict": schema_strict,
                # Actual JSON Schema document:
                "schema": schema_body,
            }
        },
    }

    return post_json(
        OPENAI_RESPONSES_URL,
        headers=headers,
        payload=payload,
        timeout_s=settings.timeout_s,
    )


def extract_output_text(response: dict[str, Any]) -> str:
    """Extract concatenated text from OpenAI Responses API raw response."""

    output_items = response.get("output", [])
    if not isinstance(output_items, list):
        raise RuntimeError("Unexpected `output` field in response")

    texts: list[str] = []
    for item in output_items:
        if not isinstance(item, dict):
            continue
        for content in item.get("content", []) or []:
            if isinstance(content, dict) and content.get("type") in ("output_text", "text"):
                text = content.get("text")
                if isinstance(text, str) and text:
                    texts.append(text)

    return "\n".join(texts).strip()


def extract_output_json(response: dict[str, Any]) -> dict[str, Any]:
    """Parse JSON from a Responses API response.

    We first extract the output text and then decode JSON.
    Includes a small recovery mechanism if the model wraps JSON in extra text.
    """

    text = extract_output_text(response)
    if not text:
        raise RuntimeError("Empty response text; expected JSON")

    try:
        data = json.loads(text)
    except json.JSONDecodeError:
        # Recovery: attempt to parse the first {...} block.
        start = text.find("{")
        end = text.rfind("}")
        if start == -1 or end == -1 or end <= start:
            raise RuntimeError(f"Could not parse JSON from response text: {text!r}")
        try:
            data = json.loads(text[start : end + 1])
        except json.JSONDecodeError as exc:
            raise RuntimeError(f"Could not parse JSON from response text: {text!r}") from exc

    if not isinstance(data, dict):
        raise RuntimeError("Expected a JSON object at top-level")
    return data
