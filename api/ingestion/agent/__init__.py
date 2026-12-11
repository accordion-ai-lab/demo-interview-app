"""Recipe extraction agents.

``get_extractor`` picks the backend from the ``LLM_PROVIDER`` setting. Nothing
outside this package calls a provider SDK directly.
"""

from config import settings
from ingestion.agent.base import (
    ExtractionError,
    ImageDraft,
    IngredientDraft,
    NoRecipeFoundError,
    RecipeDraft,
    RecipeExtractor,
)

__all__ = [
    "ExtractionError",
    "ImageDraft",
    "IngredientDraft",
    "NoRecipeFoundError",
    "RecipeDraft",
    "RecipeExtractor",
    "active_extractor_name",
    "get_extractor",
]

_PLACEHOLDER_KEYS = {"", "dev-placeholder", "changeme"}


def _use_claude() -> bool:
    provider = settings.llm_provider.lower()
    if provider == "anthropic":
        return True
    if provider == "fake":
        return False
    return settings.anthropic_api_key.strip() not in _PLACEHOLDER_KEYS


def active_extractor_name() -> str:
    return "claude" if _use_claude() else "heuristic"


def get_extractor() -> RecipeExtractor:
    if _use_claude():
        from ingestion.agent.claude import ClaudeRecipeAgent

        return ClaudeRecipeAgent(api_key=settings.anthropic_api_key, model=settings.resolved_llm_model)

    from ingestion.agent.heuristic import HeuristicExtractor

    return HeuristicExtractor()
