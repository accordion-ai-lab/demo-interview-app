from dataclasses import dataclass, field
from decimal import Decimal

from recipes.models import Recipe

# Conversion factors to a base unit per measurement family.
VOLUME_ML = {"tsp": Decimal("5"), "tbsp": Decimal("15"), "cup": Decimal("240"), "ml": Decimal("1"), "l": Decimal("1000")}
WEIGHT_G = {"g": Decimal("1"), "kg": Decimal("1000"), "oz": Decimal("28.35"), "lb": Decimal("453.6")}


@dataclass
class ShoppingItem:
    name: str
    unit: str | None
    quantity: Decimal | None = None
    recipes: list[str] = field(default_factory=list)


def convert(quantity: Decimal, from_unit: str | None, to_unit: str | None) -> Decimal:
    """Express ``quantity`` of ``from_unit`` in ``to_unit``."""
    if from_unit == to_unit:
        return quantity
    for table in (VOLUME_ML, WEIGHT_G):
        if from_unit in table and to_unit in table:
            return quantity * table[from_unit] / table[to_unit]
    return quantity


def build_shopping_list(recipes: list[Recipe]) -> list[ShoppingItem]:
    """Combine the ingredients of ``recipes`` into one list, one line per ingredient.

    A line takes the unit of the first recipe that mentions the ingredient; later
    quantities are converted into it.
    """
    items: dict[str, ShoppingItem] = {}
    for recipe in recipes:
        for ingredient in recipe.ingredients:
            item = items.get(ingredient.name)
            if item is None:
                item = items[ingredient.name] = ShoppingItem(name=ingredient.name, unit=ingredient.unit)
            if recipe.title not in item.recipes:
                item.recipes.append(recipe.title)
            if ingredient.quantity is None:
                continue
            amount = convert(ingredient.quantity, ingredient.unit, item.unit)
            item.quantity = amount if item.quantity is None else item.quantity + amount
    return sorted(items.values(), key=lambda item: item.name.lower())
