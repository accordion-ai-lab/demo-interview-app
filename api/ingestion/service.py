"""Import a recipe from a URL: fetch the page, run the extraction agent, normalize, store."""

from datetime import UTC, datetime

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from ingestion.agent import ExtractionError, NoRecipeFoundError, RecipeDraft, get_extractor
from ingestion.models import ImportJob
from ingestion.normalize import clean_tags, normalize_unit, parse_duration, parse_quantity, resolve_image_url
from ingestion.scraper import fetch_page
from recipes.models import Ingredient, Recipe, RecipeImage, Step


def build_recipe(draft: RecipeDraft, source_url: str) -> Recipe:
    """A storable recipe from an extractor's draft."""
    image_urls: list[tuple[str, str | None]] = []
    seen: set[str] = set()
    for image in draft.images:
        if image.url not in seen:
            seen.add(image.url)
            image_urls.append((resolve_image_url(image.url, source_url), image.alt))

    return Recipe(
        title=draft.title.strip(),
        description=draft.description.strip() if draft.description else None,
        source_url=source_url,
        servings=draft.servings,
        prep_minutes=parse_duration(draft.prep_time),
        cook_minutes=parse_duration(draft.cook_time),
        tags=clean_tags(draft.tags),
        ingredients=[
            Ingredient(
                position=index,
                quantity=parse_quantity(item.quantity),
                unit=normalize_unit(item.unit),
                name=item.name.strip(),
                note=item.note.strip() if item.note else None,
            )
            for index, item in enumerate(draft.ingredients, start=1)
        ],
        steps=[
            Step(position=index, text=text.strip())
            for index, text in enumerate(draft.steps, start=1)
            if text.strip()
        ],
        images=[
            RecipeImage(position=index, url=url, alt=alt)
            for index, (url, alt) in enumerate(image_urls, start=1)
        ],
    )


async def import_recipe(db: AsyncSession, url: str) -> tuple[Recipe, bool]:
    """Import the recipe at ``url``. Returns the recipe and whether it was newly created.

    A URL that was imported before returns the existing recipe instead of a copy.
    """
    existing = await db.scalar(select(Recipe).where(Recipe.source_url == url))
    if existing is not None:
        return existing, False

    extractor = get_extractor()
    job = ImportJob(url=url, status="running", extractor=extractor.name)
    db.add(job)
    await db.commit()

    page = await fetch_page(url)
    try:
        draft = await extractor.extract(page)
        if not draft.title:
            raise NoRecipeFoundError("No recipe was found on that page")
    except (NoRecipeFoundError, ExtractionError) as exc:
        job.status = "failed"
        job.error = str(exc)
        job.finished_at = datetime.now(UTC)
        await db.commit()
        raise

    recipe = build_recipe(draft, url)
    db.add(recipe)
    await db.flush()
    job.status = "done"
    job.recipe_id = recipe.id
    job.finished_at = datetime.now(UTC)
    await db.commit()
    return recipe, True
