"""The Claude-backed ingestion agent.

A small tool loop: the model reads the page in chunks, looks at the image
candidates, then either saves a structured recipe or reports that the page has
none. The loop and its tools run in this process.
"""

import json
import logging

import anthropic
from pydantic import ValidationError

from ingestion.agent.base import ExtractionError, NoRecipeFoundError, RecipeDraft
from ingestion.scraper import PageContext

logger = logging.getLogger(__name__)

MAX_TURNS = 8
PAGE_CHUNK_CHARS = 12_000

SYSTEM_PROMPT = """You import recipes from web pages into a recipe manager.

Use read_page to read the page (call it again with a larger offset if the text was cut off) and \
list_images to see the images found on it. Then call save_recipe exactly once with everything you found, \
or report_no_recipe if the page does not contain a recipe.

Copy values as they are written on the page; the application normalizes them afterwards:
- quantity is the amount as text ("1 1/2", "½", "2-3"), unit is the unit as written ("cups", "T"), \
name is the ingredient without amount or preparation, and note holds preparation or qualifiers \
("sifted", "to taste"). Use null where the page gives none.
- prep_time and cook_time are the durations as written ("PT1H30M", "45 minutes").
- steps are the instructions in order, one entry per step, without step numbers.
- images are only pictures of the dish or its preparation, most representative first, using the \
src values list_images returned. Leave out logos, avatars and adverts.
- tags are short lowercase labels the page itself uses (category, cuisine, keywords).

Do not invent anything the page does not say."""

_NULLABLE_STRING = {"type": ["string", "null"]}

TOOLS = [
    {
        "name": "read_page",
        "description": "Read the page's visible text and any structured data, starting at a character offset.",
        "strict": True,
        "input_schema": {
            "type": "object",
            "properties": {"offset": {"type": "integer", "description": "Character offset to start at; 0 first."}},
            "required": ["offset"],
            "additionalProperties": False,
        },
    },
    {
        "name": "list_images",
        "description": "List the candidate images found on the page, with their src and alt text.",
        "strict": True,
        "input_schema": {"type": "object", "properties": {}, "required": [], "additionalProperties": False},
    },
    {
        "name": "save_recipe",
        "description": "Save the recipe found on the page. Call once, when you have read everything you need.",
        "strict": True,
        "input_schema": {
            "type": "object",
            "properties": {
                "title": {"type": "string"},
                "description": _NULLABLE_STRING,
                "servings": {"type": ["integer", "null"]},
                "prep_time": _NULLABLE_STRING,
                "cook_time": _NULLABLE_STRING,
                "ingredients": {
                    "type": "array",
                    "items": {
                        "type": "object",
                        "properties": {
                            "quantity": _NULLABLE_STRING,
                            "unit": _NULLABLE_STRING,
                            "name": {"type": "string"},
                            "note": _NULLABLE_STRING,
                        },
                        "required": ["quantity", "unit", "name", "note"],
                        "additionalProperties": False,
                    },
                },
                "steps": {"type": "array", "items": {"type": "string"}},
                "images": {
                    "type": "array",
                    "items": {
                        "type": "object",
                        "properties": {"url": {"type": "string"}, "alt": _NULLABLE_STRING},
                        "required": ["url", "alt"],
                        "additionalProperties": False,
                    },
                },
                "tags": {"type": "array", "items": {"type": "string"}},
            },
            "required": [
                "title", "description", "servings", "prep_time", "cook_time",
                "ingredients", "steps", "images", "tags",
            ],
            "additionalProperties": False,
        },
    },
    {
        "name": "report_no_recipe",
        "description": "Report that the page does not contain a recipe.",
        "strict": True,
        "input_schema": {
            "type": "object",
            "properties": {"reason": {"type": "string"}},
            "required": ["reason"],
            "additionalProperties": False,
        },
    },
]  # fmt: skip


class ClaudeRecipeAgent:
    name = "claude"

    def __init__(self, api_key: str, model: str) -> None:
        if not api_key:
            raise ExtractionError("LLM_PROVIDER is anthropic but ANTHROPIC_API_KEY is not set")
        self._client = anthropic.AsyncAnthropic(api_key=api_key)
        self._model = model

    async def extract(self, page: PageContext) -> RecipeDraft:
        messages: list[dict] = [
            {"role": "user", "content": f"Import the recipe from {page.url} (page title: {page.title!r})."}
        ]
        for _ in range(MAX_TURNS):
            response = await self._complete(messages)
            if response.stop_reason == "refusal":
                raise ExtractionError("The model declined to process this page")
            if response.stop_reason == "max_tokens":
                raise ExtractionError("The model's response was cut off")
            if response.stop_reason != "tool_use":
                raise NoRecipeFoundError("The agent finished without saving a recipe")

            messages.append({"role": "assistant", "content": response.content})
            results = []
            for block in response.content:
                if block.type != "tool_use":
                    continue
                outcome = self._run_tool(block.name, block.input, page)
                if isinstance(outcome, RecipeDraft):
                    return outcome
                content, is_error = outcome
                results.append(
                    {"type": "tool_result", "tool_use_id": block.id, "content": content, "is_error": is_error}
                )
            messages.append({"role": "user", "content": results})
        raise ExtractionError(f"The agent did not finish within {MAX_TURNS} turns")

    async def _complete(self, messages: list[dict]):
        try:
            # A request the model's safety classifiers decline is retried server-side on
            # the fallback model Anthropic recommends, rather than failing the import.
            return await self._client.beta.messages.create(
                model=self._model,
                max_tokens=16000,
                system=SYSTEM_PROMPT,
                tools=TOOLS,
                messages=messages,
                betas=["server-side-fallback-2026-07-01"],
                fallbacks="default",
            )
        except anthropic.AuthenticationError as exc:
            raise ExtractionError("The Anthropic API key was rejected") from exc
        except anthropic.RateLimitError as exc:
            raise ExtractionError("The Anthropic API rate limit was reached; try again shortly") from exc
        except anthropic.APIStatusError as exc:
            raise ExtractionError(f"The Anthropic API returned an error ({exc.status_code})") from exc
        except anthropic.APIConnectionError as exc:
            raise ExtractionError("Could not reach the Anthropic API") from exc

    def _run_tool(self, name: str, tool_input: dict, page: PageContext) -> RecipeDraft | tuple[str, bool]:
        """Run one tool call. Returns the finished draft, or (tool result text, is_error)."""
        if name == "read_page":
            return _read_page(page, int(tool_input.get("offset") or 0)), False
        if name == "list_images":
            return json.dumps([{"src": image.src, "alt": image.alt} for image in page.images]), False
        if name == "report_no_recipe":
            raise NoRecipeFoundError(tool_input.get("reason") or "The page does not contain a recipe")
        if name == "save_recipe":
            try:
                return RecipeDraft.model_validate(tool_input)
            except ValidationError as exc:
                logger.warning("save_recipe input failed validation: %s", exc)
                return f"Invalid recipe: {exc}", True
        return f"Unknown tool: {name}", True


def _read_page(page: PageContext, offset: int) -> str:
    document = page.text
    if page.json_ld:
        document += "\n\n--- structured data (JSON-LD) ---\n" + json.dumps(page.json_ld, ensure_ascii=False)
    chunk = document[offset : offset + PAGE_CHUNK_CHARS]
    remaining = len(document) - (offset + len(chunk))
    if remaining > 0:
        chunk += f"\n\n[{remaining} more characters; call read_page with offset {offset + len(chunk)}]"
    return chunk or "[end of page]"
