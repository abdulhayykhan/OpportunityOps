"""Utilities for safely extracting JSON payloads from LLM responses."""

import json
import re
from typing import Any, TypeVar
from pydantic import BaseModel

T = TypeVar("T", bound=BaseModel)


def extract_json(raw_text: str) -> Any:
    """Extract and parse the first JSON object or array from an LLM response."""
    if not raw_text:
        raise ValueError("Empty response from model")

    cleaned = raw_text.strip()
    fence_match = re.search(r"```(?:json)?\s*([\s\S]*?)\s*```", cleaned, re.IGNORECASE)
    if fence_match:
        cleaned = fence_match.group(1).strip()

    try:
        return json.loads(cleaned)
    except json.JSONDecodeError:
        pass

    obj_match = re.search(r"(\{[\s\S]*\}|\[[\s\S]*\])", cleaned)
    if obj_match:
        return json.loads(obj_match.group(1))

    raise ValueError(f"Could not locate valid JSON in response: {cleaned[:200]}")


def parse_model(raw_text: str, model_cls: type[T]) -> T:
    """Parse raw model text into a Pydantic model instance."""
    data = extract_json(raw_text)
    return model_cls.model_validate(data)
