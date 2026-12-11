from decimal import Decimal

from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from sqlalchemy import delete, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from core.orm import get_db
from recipes.models import Recipe
from recipes.schemas import FavoriteUpdate, RecipeDetail, RecipeListResponse, RecipeSummary, RecipeUpdate

router = APIRouter(prefix="/recipes", tags=["recipes"])


async def get_recipe_or_404(db: AsyncSession, recipe_id: int) -> Recipe:
    recipe = await db.get(Recipe, recipe_id)
    if recipe is None:
        raise HTTPException(status_code=404, detail="Recipe not found")
    return recipe


@router.get("")
async def list_recipes(
    search: str | None = Query(None, description="Part of the recipe title, any case"),
    tag: str | None = Query(None, description="Only recipes carrying this tag"),
    favorite: bool = Query(False, description="Only favorites"),
    page: int = Query(1, ge=1),
    page_size: int = Query(12, ge=1),
    db: AsyncSession = Depends(get_db),
) -> RecipeListResponse:
    """A page of recipes, newest first, with the total number of matches."""
    conditions = []
    if search and search.strip():
        conditions.append(Recipe.title.contains(search.strip()))
    if tag:
        conditions.append(Recipe.tags.contains([tag]))
    if favorite:
        conditions.append(Recipe.favorite.is_(True))

    rows = await db.scalars(
        select(Recipe)
        .where(*conditions)
        .order_by(Recipe.created_at.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
    )
    total = await db.scalar(select(func.count()).select_from(Recipe))
    return RecipeListResponse(
        items=[RecipeSummary.model_validate(recipe) for recipe in rows],
        total=total or 0,
        page=page,
        page_size=page_size,
    )


@router.get("/tags")
async def list_tags(db: AsyncSession = Depends(get_db)) -> list[str]:
    """Every tag in use, alphabetically."""
    rows = await db.scalars(select(func.unnest(Recipe.tags)).distinct())
    return sorted(rows)


@router.get("/{recipe_id}")
async def get_recipe(
    recipe_id: int,
    servings: int | None = Query(None, description="Scale ingredient quantities to this many servings"),
    db: AsyncSession = Depends(get_db),
) -> RecipeDetail:
    recipe = await get_recipe_or_404(db, recipe_id)
    detail = RecipeDetail.model_validate(recipe)
    if servings and recipe.servings is not None:
        factor = Decimal(servings) / Decimal(recipe.servings)
        for ingredient in detail.ingredients:
            if ingredient.quantity is not None and ingredient.unit:
                ingredient.quantity = round(float(Decimal(str(ingredient.quantity)) * factor), 3)
        detail.servings = servings
    return detail


@router.patch("/{recipe_id}")
async def update_recipe(
    recipe_id: int, payload: RecipeUpdate, db: AsyncSession = Depends(get_db)
) -> RecipeDetail:
    recipe = await get_recipe_or_404(db, recipe_id)
    for field, value in payload.model_dump().items():
        setattr(recipe, field, value)
    await db.commit()
    return RecipeDetail.model_validate(recipe)


@router.post("/{recipe_id}/favorite")
async def set_favorite(
    recipe_id: int, payload: FavoriteUpdate, db: AsyncSession = Depends(get_db)
) -> RecipeDetail:
    recipe = await get_recipe_or_404(db, recipe_id)
    recipe.favorite = payload.favorite
    await db.commit()
    return RecipeDetail.model_validate(recipe)


@router.delete("/{recipe_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_recipe(recipe_id: int, db: AsyncSession = Depends(get_db)) -> Response:
    await db.execute(delete(Recipe).where(Recipe.id == recipe_id))
    await db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)
