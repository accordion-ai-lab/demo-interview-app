"""Turn the loosely formatted values found on recipe pages into stored values.

Both extractors (Claude and the offline heuristic one) hand back text as it
appears on the page; everything here is deterministic and runs on either's output.
"""

import re
from decimal import Decimal, InvalidOperation
from urllib.parse import urljoin, urlsplit

UNICODE_FRACTIONS = {"½": "1/2", "⅓": "1/3", "⅔": "2/3", "¼": "1/4", "¾": "3/4", "⅛": "1/8"}

UNIT_ALIASES = {
    "t": "tsp", "tsp": "tsp", "teaspoon": "tsp", "teaspoons": "tsp",
    "T": "tbsp", "tbsp": "tbsp", "tbs": "tbsp", "tablespoon": "tbsp", "tablespoons": "tbsp",
    "c": "cup", "cup": "cup", "cups": "cup",
    "ml": "ml", "milliliter": "ml", "milliliters": "ml",
    "l": "l", "liter": "l", "liters": "l", "litre": "l", "litres": "l",
    "g": "g", "gram": "g", "grams": "g",
    "kg": "kg", "kilogram": "kg", "kilograms": "kg",
    "oz": "oz", "ounce": "oz", "ounces": "oz",
    "lb": "lb", "lbs": "lb", "pound": "lb", "pounds": "lb",
    "clove": "clove", "cloves": "clove",
    "can": "can", "cans": "can",
    "slice": "slice", "slices": "slice",
    "pinch": "pinch",
}  # fmt: skip

_RANGE = re.compile(r"\s*(?:-|–|\bto\b)\s*")
_QUANTITY = re.compile(
    r"^\s*("
    r"(?:\d+/\d+|\d+(?:\.\d+)?|[½⅓⅔¼¾⅛])"  # 1/2, 2, 0.5, ½
    r"(?:\s*(?:\d+/\d+|[½⅓⅔¼¾⅛]))?"  # the fraction of a mixed number: 1 1/2, 1½
    r"(?:\s*(?:-|–|to)\s*\d+(?:\.\d+)?)?"  # a range: 2-3, 2 to 3
    r")"
)
_ISO_DURATION = re.compile(r"^PT?(?:(\d+)H)?(?:(\d+)M)?$", re.IGNORECASE)
_HOURS = re.compile(r"(\d+)\s*(?:hours?|hrs?|h)\b", re.IGNORECASE)
_MINUTES = re.compile(r"(\d+)\s*(?:minutes?|mins?|m)\b", re.IGNORECASE)


def parse_quantity(text: str | None) -> Decimal | None:
    """A quantity as written on a page: "2", "0.5", "1/2", "1 1/2", "1½", or a range.

    A range ("2-3") takes its lower bound. Anything unparseable is ``None``.
    """
    if text is None:
        return None
    cleaned = str(text).strip()
    for char, fraction in UNICODE_FRACTIONS.items():
        cleaned = cleaned.replace(char, f" {fraction}")
    cleaned = _RANGE.split(cleaned, maxsplit=1)[0]

    total = Decimal(0)
    parts = cleaned.split()
    if not parts:
        return None
    for part in parts:
        try:
            if "/" in part:
                numerator, denominator = part.split("/", 1)
                total = Decimal(numerator) / Decimal(denominator)
            else:
                total += Decimal(part)
        except (InvalidOperation, ZeroDivisionError):
            return None
    return total


def normalize_unit(unit: str | None) -> str | None:
    """The canonical short form of a unit ("Tablespoons" -> "tbsp"); unknown units pass through."""
    if not unit or not unit.strip():
        return None
    key = unit.strip().rstrip(".").lower()
    return UNIT_ALIASES.get(key, key)


def is_unit(word: str) -> bool:
    word = word.rstrip(".")
    return word in UNIT_ALIASES or word.lower() in UNIT_ALIASES


def parse_ingredient_line(line: str) -> tuple[str | None, str | None, str, str | None]:
    """Split "1 1/2 cups flour, sifted" into (quantity, unit, name, note), all as written."""
    rest = " ".join(line.split())
    quantity = None
    match = _QUANTITY.match(rest)
    if match:
        quantity = match.group(1).strip()
        rest = rest[match.end():].strip()

    unit = None
    words = rest.split(" ", 1)
    if quantity is not None and len(words) == 2 and is_unit(words[0]):
        unit, rest = words[0].rstrip("."), words[1]
        if rest.lower().startswith("of "):
            rest = rest[3:]

    name, _, note = rest.partition(",")
    return quantity, unit, name.strip(), note.strip() or None


def parse_duration(text: str | None) -> int | None:
    """Minutes from an ISO 8601 duration ("PT1H30M") or free text ("1 hr 30 min", "45 minutes")."""
    if not text:
        return None
    cleaned = str(text).strip()
    if cleaned.isdigit():
        return int(cleaned)

    match = _ISO_DURATION.match(cleaned)
    if match:
        hours, minutes = match.groups()
        if minutes:
            return int(minutes)
        if hours:
            return int(hours) * 60
        return None

    hours, minutes = _HOURS.search(cleaned), _MINUTES.search(cleaned)
    if not hours and not minutes:
        return None
    return (int(hours.group(1)) * 60 if hours else 0) + (int(minutes.group(1)) if minutes else 0)


def parse_servings(text: str | int | None) -> int | None:
    """The first whole number in a yield such as "4 servings" or "Makes 24 cookies"."""
    if text is None:
        return None
    match = re.search(r"\d+", str(text))
    return int(match.group()) if match else None


def clean_tags(tags: list[str]) -> list[str]:
    """Tags are stored trimmed, lowercased and without duplicates, in first-seen order."""
    cleaned: list[str] = []
    for tag in tags:
        tag = tag.strip().lower()
        if tag and tag not in cleaned:
            cleaned.append(tag)
    return cleaned


def resolve_image_url(src: str, page_url: str) -> str:
    """The absolute URL of an image referenced from ``page_url``."""
    if src.startswith(("http://", "https://")):
        return src
    page = urlsplit(page_url)
    if src.startswith("//"):
        return f"{page.scheme}:{src}"
    return urljoin(f"{page.scheme}://{page.netloc}/", src)
