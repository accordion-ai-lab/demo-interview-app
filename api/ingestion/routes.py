from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException, Response, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from core.orm import get_db
from core.schemas import ApiModel
from ingestion.agent import ExtractionError, NoRecipeFoundError
from ingestion.models import ImportJob
from ingestion.service import import_recipe
from recipes.schemas import RecipeDetail

router = APIRouter(tags=["ingestion"])


class ImportRequest(ApiModel):
    url: str


class ImportJobOut(ApiModel):
    id: int
    url: str
    status: str
    extractor: str | None
    error: str | None
    recipe_id: int | None
    created_at: datetime
    finished_at: datetime | None


@router.post("/recipes/import", status_code=status.HTTP_201_CREATED)
async def import_from_url(
    payload: ImportRequest, response: Response, db: AsyncSession = Depends(get_db)
) -> RecipeDetail:
    """Import the recipe at a URL. 201 for a new recipe, 200 when the URL was already imported."""
    try:
        recipe, created = await import_recipe(db, payload.url.strip())
    except NoRecipeFoundError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    except ExtractionError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc
    if not created:
        response.status_code = status.HTTP_200_OK
    return RecipeDetail.model_validate(recipe)


@router.get("/imports")
async def list_imports(db: AsyncSession = Depends(get_db)) -> list[ImportJobOut]:
    """The 20 most recent import attempts, newest first."""
    rows = await db.scalars(select(ImportJob).order_by(ImportJob.id.desc()).limit(20))
    return [ImportJobOut.model_validate(job) for job in rows]
