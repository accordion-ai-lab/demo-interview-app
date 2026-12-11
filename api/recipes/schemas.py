from datetime import datetime

from core.schemas import ApiModel


class IngredientOut(ApiModel):
    id: int
    position: int
    quantity: float | None
    unit: str | None
    name: str
    note: str | None


class StepOut(ApiModel):
    id: int
    position: int
    text: str


class ImageOut(ApiModel):
    id: int
    url: str
    alt: str | None


class RecipeSummary(ApiModel):
    id: int
    title: str
    description: str | None
    image_url: str | None
    tags: list[str]
    favorite: bool
    servings: int | None
    total_minutes: int | None
    created_at: datetime


class RecipeDetail(RecipeSummary):
    source_url: str | None
    prep_minutes: int | None
    cook_minutes: int | None
    notes: str | None
    updated_at: datetime
    ingredients: list[IngredientOut]
    steps: list[StepOut]
    images: list[ImageOut]


class RecipeListResponse(ApiModel):
    items: list[RecipeSummary]
    total: int
    page: int
    page_size: int


class RecipeUpdate(ApiModel):
    """Partial update: only the fields present in the request body change."""

    title: str | None = None
    description: str | None = None
    servings: int | None = None
    prep_minutes: int | None = None
    cook_minutes: int | None = None
    tags: list[str] | None = None
    notes: str | None = None
    favorite: bool | None = None


class FavoriteUpdate(ApiModel):
    favorite: bool
