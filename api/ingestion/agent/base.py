from typing import Protocol

from pydantic import BaseModel, Field

from ingestion.scraper import PageContext


class IngredientDraft(BaseModel):
    """One ingredient line. Values are text as written on the page; normalization happens later."""

    quantity: str | None = None
    unit: str | None = None
    name: str
    note: str | None = None


class ImageDraft(BaseModel):
    url: str
    alt: str | None = None


class RecipeDraft(BaseModel):
    """What an extractor returns: the recipe as found on the page, before normalization."""

    title: str
    description: str | None = None
    servings: int | None = None
    prep_time: str | None = None
    cook_time: str | None = None
    ingredients: list[IngredientDraft] = Field(default_factory=list)
    steps: list[str] = Field(default_factory=list)
    images: list[ImageDraft] = Field(default_factory=list)
    tags: list[str] = Field(default_factory=list)


class NoRecipeFoundError(Exception):
    """The page does not contain a recipe."""


class ExtractionError(Exception):
    """The extractor failed for a reason other than the page's content (LLM outage, refusal, ...)."""


class RecipeExtractor(Protocol):
    name: str

    async def extract(self, page: PageContext) -> RecipeDraft: ...
