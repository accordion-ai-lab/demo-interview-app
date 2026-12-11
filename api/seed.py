"""Starter recipes, inserted once when the recipes table is empty."""

import logging
from decimal import Decimal

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from config import settings
from recipes.models import Ingredient, Recipe, RecipeImage, Step

logger = logging.getLogger(__name__)

# (title, description, image, servings, prep, cook, tags, favorite, ingredients, steps)
# An ingredient is (quantity, unit, name, note).
SEED_RECIPES = [
    (
        "Tomato Basil Soup", "A smooth weeknight soup from pantry tomatoes.", "soup", 4, 10, 30,
        ["soup", "vegetarian"], True,
        [("2", "tbsp", "olive oil", None), ("1", None, "onion", "chopped"), ("2", "clove", "garlic", "minced"),
         ("800", "g", "canned tomatoes", None), ("2", "cup", "vegetable stock", None), (None, None, "salt", "to taste")],
        ["Soften the onion and garlic in the oil.", "Add tomatoes and stock; simmer 25 minutes.", "Blend until smooth and season."],
    ),
    (
        "Weeknight Chicken Curry", "Mild, creamy and ready in under an hour.", "curry", 4, 15, 35,
        ["dinner", "curry"], False,
        [("500", "g", "chicken thighs", "diced"), ("1", "tbsp", "olive oil", None), ("1", None, "onion", "sliced"),
         ("3", "clove", "garlic", "crushed"), ("2", "tbsp", "curry powder", None), ("400", "ml", "coconut milk", None)],
        ["Brown the chicken in the oil.", "Add onion, garlic and curry powder; cook 5 minutes.", "Pour in coconut milk and simmer 25 minutes."],
    ),
    (
        "Spaghetti Aglio e Olio", "Garlic, oil, chilli and not much else.", "pasta", 2, 5, 15,
        ["pasta", "vegetarian", "quick"], True,
        [("200", "g", "spaghetti", None), ("4", "tbsp", "olive oil", None), ("4", "clove", "garlic", "thinly sliced"),
         ("0.5", "tsp", "chilli flakes", None), (None, None, "salt", "to taste")],
        ["Cook the spaghetti in salted water.", "Gently fry garlic and chilli in the oil.", "Toss the pasta through the oil with a splash of cooking water."],
    ),
    (
        "Greek Salad", "Crisp, salty and bright.", "salad", 2, 15, None,
        ["salad", "vegetarian", "quick"], False,
        [("2", None, "tomatoes", "cut in wedges"), ("1", None, "cucumber", "sliced"), ("100", "g", "feta", "cubed"),
         ("2", "tbsp", "olive oil", None), ("1", "tsp", "dried oregano", None)],
        ["Combine the vegetables and feta.", "Dress with oil and oregano."],
    ),
    (
        "Banana Bread", "Uses up the bananas nobody ate.", "bread", 8, 15, 60,
        ["baking", "dessert"], False,
        [("3", None, "ripe bananas", "mashed"), ("0.5", "cup", "butter", "melted"), ("0.75", "cup", "sugar", None),
         ("2", None, "eggs", None), ("1.5", "cup", "flour", None), ("1", "tsp", "baking soda", None)],
        ["Heat the oven to 175C and grease a loaf tin.", "Mix wet ingredients, then fold in the dry.", "Bake 60 minutes until a skewer comes out clean."],
    ),
    (
        "Oatmeal Raisin Cookies", "Chewy in the middle, crisp at the edge.", "cookies", 24, 15, 12,
        ["baking", "dessert"], False,
        [("1", "cup", "butter", "softened"), ("1", "cup", "sugar", None), ("2", None, "eggs", None),
         ("1.5", "cup", "flour", None), ("3", "cup", "rolled oats", None), ("1", "cup", "raisins", None)],
        ["Cream the butter and sugar, then beat in the eggs.", "Stir in flour, oats and raisins.", "Bake spoonfuls at 180C for 12 minutes."],
    ),
    (
        "Buttermilk Waffles", "Weekend breakfast.", "pancakes", 4, 10, 20,
        ["breakfast"], False,
        [("250", "g", "flour", None), ("2", "tbsp", "sugar", None), ("2", "cup", "buttermilk", None),
         ("2", None, "eggs", None), ("4", "tbsp", "butter", "melted")],
        ["Whisk the dry ingredients.", "Whisk in buttermilk, eggs and butter until just combined.", "Cook in a hot waffle iron until golden."],
    ),
    (
        "Black Bean Chili", "A meatless chili that still feels like dinner.", "chili", 6, 15, 45,
        ["dinner", "vegetarian"], False,
        [("1", "tbsp", "olive oil", None), ("1", None, "onion", "chopped"), ("2", "can", "black beans", "drained"),
         ("400", "g", "canned tomatoes", None), ("1", "tbsp", "chili powder", None), ("1", "tsp", "ground cumin", None)],
        ["Soften the onion in the oil.", "Add everything else and simmer 40 minutes.", "Season and serve."],
    ),
    (
        "Lemon Garlic Roast Chicken", "Sunday roast with very little work.", "curry", 4, 20, 80,
        ["dinner"], False,
        [("1.5", "kg", "whole chicken", None), ("1", None, "lemon", "halved"), ("6", "clove", "garlic", None),
         ("2", "tbsp", "butter", "softened"), (None, None, "salt", "to taste")],
        ["Heat the oven to 200C.", "Rub the chicken with butter and salt; put lemon and garlic inside.", "Roast 80 minutes, then rest 15 before carving."],
    ),
]  # fmt: skip


async def seed_if_empty(db: AsyncSession) -> None:
    if await db.scalar(select(func.count()).select_from(Recipe)):
        return
    images = f"{settings.public_base_url}/sample-site/images"
    for title, description, image, servings, prep, cook, tags, favorite, ingredients, steps in SEED_RECIPES:
        db.add(
            Recipe(
                title=title,
                description=description,
                servings=servings,
                prep_minutes=prep,
                cook_minutes=cook,
                tags=tags,
                favorite=favorite,
                ingredients=[
                    Ingredient(
                        position=index,
                        quantity=Decimal(quantity) if quantity else None,
                        unit=unit,
                        name=name,
                        note=note,
                    )
                    for index, (quantity, unit, name, note) in enumerate(ingredients, start=1)
                ],
                steps=[Step(position=index, text=text) for index, text in enumerate(steps, start=1)],
                images=[RecipeImage(position=1, url=f"{images}/{image}.svg", alt=title)],
            )
        )
    await db.commit()
    logger.info("Seeded %d starter recipes", len(SEED_RECIPES))
