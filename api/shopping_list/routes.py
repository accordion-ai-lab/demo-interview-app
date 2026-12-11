from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from core.orm import get_db
from core.schemas import ApiModel
from recipes.models import Recipe
from shopping_list.service import build_shopping_list

router = APIRouter(prefix="/shopping-list", tags=["shopping-list"])


class ShoppingListRequest(ApiModel):
    recipe_ids: list[int]


class ShoppingItemOut(ApiModel):
    name: str
    quantity: float | None
    unit: str | None
    recipes: list[str]


class ShoppingListResponse(ApiModel):
    items: list[ShoppingItemOut]


@router.post("")
async def create_shopping_list(
    payload: ShoppingListRequest, db: AsyncSession = Depends(get_db)
) -> ShoppingListResponse:
    """The combined ingredient list for the given recipes."""
    rows = await db.scalars(select(Recipe).where(Recipe.id.in_(payload.recipe_ids)).order_by(Recipe.id))
    items = build_shopping_list(list(rows))
    return ShoppingListResponse(
        items=[
            ShoppingItemOut(
                name=item.name,
                quantity=round(float(item.quantity), 3) if item.quantity is not None else None,
                unit=item.unit,
                recipes=item.recipes,
            )
            for item in items
        ]
    )
