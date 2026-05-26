"""Claude model selection by complexity to minimize token cost."""
from __future__ import annotations

from src.config import settings

# Approximate cost per 1M input tokens (USD) — for routing decisions only
MODEL_COSTS = {
    "haiku": 0.25,
    "sonnet": 3.0,
    "opus": 15.0,
}


def select_model(complexity: str = "simple") -> str:
    """
    complexity: simple | medium | complex
    - simple: classification, short structured extraction → Haiku
    - medium: form analysis, default reasoning → Sonnet
    - complex: creative writing, nuanced reasoning → Opus
    """
    mapping = {
        "simple": settings.claude_model_haiku,
        "medium": settings.claude_model_sonnet,
        "complex": settings.claude_model_opus,
    }
    return mapping.get(complexity, settings.claude_model_sonnet)


def estimate_complexity(prompt: str, expected_output_kind: str = "text") -> str:
    """Cheap heuristic — no LLM call required."""
    length = len(prompt)
    if expected_output_kind in {"json", "label", "boolean"} and length < 500:
        return "simple"
    if expected_output_kind == "creative" or length > 4000:
        return "complex"
    return "medium"
