"""Fetch a web page and reduce it to what the extraction agent needs."""

import json
from dataclasses import dataclass, field

import httpx
from bs4 import BeautifulSoup

MAX_IMAGES = 6
MIN_IMAGE_DIMENSION = 80


@dataclass
class ImageCandidate:
    src: str
    alt: str | None = None


@dataclass
class PageContext:
    url: str
    html: str
    title: str
    text: str
    json_ld: list = field(default_factory=list)
    images: list[ImageCandidate] = field(default_factory=list)


async def fetch_page(url: str) -> PageContext:
    async with httpx.AsyncClient(
        follow_redirects=True, timeout=15, headers={"User-Agent": "RecipeBox/0.1"}
    ) as client:
        response = await client.get(url)
        response.raise_for_status()
    return build_page_context(url, response.text)


def build_page_context(url: str, html: str) -> PageContext:
    soup = BeautifulSoup(html, "html.parser")
    title = soup.title.get_text(strip=True) if soup.title else ""
    json_ld = _json_ld_blocks(soup)
    images = _image_candidates(soup)

    for tag in soup(["script", "style", "noscript", "nav", "footer"]):
        tag.decompose()
    lines = (line.strip() for line in soup.get_text("\n").splitlines())
    text = "\n".join(line for line in lines if line)
    return PageContext(url=url, html=html, title=title, text=text, json_ld=json_ld, images=images)


def _json_ld_blocks(soup: BeautifulSoup) -> list:
    blocks = []
    for script in soup.find_all("script", type="application/ld+json"):
        try:
            blocks.append(json.loads(script.string or ""))
        except json.JSONDecodeError:
            continue
    return blocks


def _dimension(value: str | None) -> int | None:
    try:
        return int(str(value).removesuffix("px"))
    except (TypeError, ValueError):
        return None


def _image_candidates(soup: BeautifulSoup) -> list[ImageCandidate]:
    """The page's social-preview image first, then content images. Icons and tracking pixels are skipped."""
    candidates: list[ImageCandidate] = []
    seen: set[str] = set()

    def add(src: str | None, alt: str | None = None) -> None:
        if not src or src.startswith("data:") or src in seen:
            return
        seen.add(src)
        candidates.append(ImageCandidate(src=src, alt=alt or None))

    og_image = soup.find("meta", property="og:image")
    if og_image:
        add(og_image.get("content"))
    for img in soup.find_all("img"):
        width, height = _dimension(img.get("width")), _dimension(img.get("height"))
        if (width is not None and width < MIN_IMAGE_DIMENSION) or (
            height is not None and height < MIN_IMAGE_DIMENSION
        ):
            continue
        add(img.get("src"), img.get("alt"))
    return candidates[:MAX_IMAGES]
