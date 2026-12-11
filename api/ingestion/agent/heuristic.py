"""The offline extractor: no LLM, no network, deterministic.

Used when no Anthropic key is configured (and as the natural seam for tests).
It reads schema.org Recipe structured data when the page has it and falls back
to looking for "Ingredients" / "Instructions" sections in the HTML.
"""

import re

from bs4 import BeautifulSoup

from ingestion.agent.base import ImageDraft, IngredientDraft, RecipeDraft
from ingestion.normalize import parse_ingredient_line, parse_servings
from ingestion.scraper import PageContext

_INGREDIENT_HEADINGS = ("ingredient",)
_STEP_HEADINGS = ("instruction", "direction", "method", "preparation", "steps")
_SERVINGS = re.compile(r"(?:serves|servings|makes|yields?)\s*:?\s*(\d+)", re.IGNORECASE)
_PREP = re.compile(r"prep(?:\s*time)?\s*:\s*([^\n|;]+)", re.IGNORECASE)
_COOK = re.compile(r"(?:cook|bake)(?:\s*time)?\s*:\s*([^\n|;]+)", re.IGNORECASE)


class HeuristicExtractor:
    name = "heuristic"

    async def extract(self, page: PageContext) -> RecipeDraft:
        node = _find_recipe_node(page.json_ld)
        draft = _from_json_ld(node) if node else _from_html(page)
        if not draft.images:
            draft.images = [ImageDraft(url=image.src, alt=image.alt) for image in page.images]
        return draft


def _ingredient(line: str) -> IngredientDraft:
    quantity, unit, name, note = parse_ingredient_line(line)
    return IngredientDraft(quantity=quantity, unit=unit, name=name, note=note)


# --- schema.org structured data -------------------------------------------------


def _find_recipe_node(blocks: list) -> dict | None:
    queue = list(blocks)
    while queue:
        node = queue.pop(0)
        if isinstance(node, list):
            queue.extend(node)
        elif isinstance(node, dict):
            types = node.get("@type")
            if types == "Recipe" or (isinstance(types, list) and "Recipe" in types):
                return node
            queue.extend(node.get("@graph", []))
    return None


def _as_list(value) -> list:
    if value is None:
        return []
    return value if isinstance(value, list) else [value]


def _instructions(value) -> list[str]:
    steps: list[str] = []
    for item in _as_list(value):
        if isinstance(item, str):
            steps.extend(line.strip() for line in item.splitlines() if line.strip())
        elif isinstance(item, dict):
            if item.get("@type") == "HowToSection":
                steps.extend(_instructions(item.get("itemListElement")))
            elif item.get("text"):
                steps.append(str(item["text"]).strip())
    return steps


def _images(value) -> list[ImageDraft]:
    images = []
    for item in _as_list(value):
        url = item.get("url") if isinstance(item, dict) else item
        if url:
            images.append(ImageDraft(url=str(url)))
    return images


def _tags(node: dict) -> list[str]:
    tags: list[str] = []
    for key in ("recipeCategory", "recipeCuisine", "keywords"):
        for item in _as_list(node.get(key)):
            tags.extend(part for part in str(item).split(","))
    return tags


def _from_json_ld(node: dict) -> RecipeDraft:
    return RecipeDraft(
        title=str(node.get("name") or "").strip(),
        description=node.get("description"),
        servings=parse_servings(_as_list(node.get("recipeYield"))[0] if node.get("recipeYield") else None),
        prep_time=node.get("prepTime"),
        cook_time=node.get("cookTime"),
        ingredients=[_ingredient(str(line)) for line in _as_list(node.get("recipeIngredient"))],
        steps=_instructions(node.get("recipeInstructions")),
        images=_images(node.get("image")),
        tags=_tags(node),
    )


# --- plain HTML ------------------------------------------------------------------


def _section_items(soup: BeautifulSoup, keywords: tuple[str, ...]) -> list[str]:
    """The list items under the first heading whose text contains one of ``keywords``."""
    for heading in soup.find_all(["h2", "h3", "h4"]):
        if any(keyword in heading.get_text().lower() for keyword in keywords):
            listing = heading.find_next(["ul", "ol"])
            if listing:
                return [" ".join(item.get_text(" ").split()) for item in listing.find_all("li")]
    return []


def _from_html(page: PageContext) -> RecipeDraft:
    soup = BeautifulSoup(page.html, "html.parser")
    heading = soup.find("h1")
    title = heading.get_text(strip=True) if heading else page.title
    description = soup.find("meta", attrs={"name": "description"})
    servings = _SERVINGS.search(page.text)
    prep, cook = _PREP.search(page.text), _COOK.search(page.text)
    keywords = soup.find("meta", attrs={"name": "keywords"})
    return RecipeDraft(
        title=title,
        description=description.get("content") if description else None,
        servings=int(servings.group(1)) if servings else None,
        prep_time=prep.group(1).strip() if prep else None,
        cook_time=cook.group(1).strip() if cook else None,
        ingredients=[_ingredient(line) for line in _section_items(soup, _INGREDIENT_HEADINGS)],
        steps=_section_items(soup, _STEP_HEADINGS),
        tags=keywords.get("content", "").split(",") if keywords else [],
    )
