# Recipe Box

A small recipe manager. Paste the address of a recipe page and Recipe Box scrapes it, has an
AI agent pull out the ingredients (with quantities), the steps and the pictures, and stores the
result in Postgres. Saved recipes can be searched, tagged, scaled to a different number of
servings, edited, and combined into a shopping list.

There is no authentication: it is a single-user demo app.

## Your task

This codebase was built quickly and **has never been tested**: there are no tests, no linting,
no CI, and it is known to contain defects.

Treat it as a project you have just inherited as its first QA/QE engineer:

1. Integrate the testing harnesses you think it needs (unit, API/integration, end-to-end, or
   anything else you can justify) and wire them into a feedback workflow a team could rely on,
   such as one command to run everything, CI, reports, and pre-merge checks.
2. Use them to find defects. Write up what you find: what is wrong, how you found it, how
   severe it is, and which test now covers it.
3. Fix what you have time for, and be ready to explain how you prioritized.

The [Product behaviour](#product-behaviour) section is the specification. Where the app and
that section disagree, the app is wrong. You may add tools, dependencies, services and files
freely, and restructure code where it makes the system more testable.

## Prerequisites

To run the app you need only:

- **Docker Desktop**, or any Docker Engine with the Compose v2 plugin (`docker compose version`
  should work). Postgres, the API and the UI all run in containers, so you do not need Python,
  Node, uv, bun or Postgres installed.
- **Git**, to clone the repository.

Also check that:

- Ports **3100**, **8100** and **5433** are free.
- You have an internet connection for the first run, which pulls base images and installs
  dependencies. After that the app works offline.
- On Windows, you run `./dev.sh` from WSL2 or Git Bash. Alternatively, skip the script and run
  `docker compose up -d --build`, which does the same thing on any platform.

No API key is needed (see [The AI agent and running offline](#the-ai-agent-and-running-offline)).

Not required, but you may want them for the exercise: a local Python 3.12 with
[uv](https://docs.astral.sh/uv/) and Node 22 with [bun](https://bun.sh) if you prefer running
tools on your machine rather than through `docker compose exec`, and whatever your chosen test
tools need (for example, browser binaries for end-to-end tests).

## Running it

```bash
./dev.sh
```

| What | Where |
|---|---|
| UI | http://localhost:3100 |
| API | http://localhost:8100 (interactive docs at `/docs`, health at `/health`) |
| Sample recipe site | http://localhost:8100/sample-site/ |
| Postgres | `localhost:5433`, user `postgres`, password `postgres`, database `recipebox` |

`./dev.sh --verbose` follows the logs, and `./dev.sh --reset` wipes the database first. The API
and UI source directories are bind-mounted, so both hot-reload when you edit files. Nine starter
recipes are inserted the first time the database is empty.

### The AI agent and running offline

Recipe extraction has two interchangeable backends, chosen by `LLM_PROVIDER` (see
[.env.example](.env.example)):

- **Claude** (`ingestion/agent/claude.py`): a tool-using agent that reads the page, looks at its
  images, and saves a structured recipe. Used when `ANTHROPIC_API_KEY` is set.
- **Heuristic** (`ingestion/agent/heuristic.py`): a deterministic, offline extractor that reads
  schema.org structured data or `Ingredients` / `Instructions` sections. Used when no key is
  set, so **you do not need an API key** for this exercise.

Either way the extractor returns values as they are written on the page, and the same
deterministic code (`ingestion/normalize.py`) turns them into stored quantities, units, times
and image URLs.

The API also serves a small fixed recipe website at `/sample-site/` so imports can be exercised
without the public internet.

## Layout

```
docker-compose.yml   postgres, api, ui
dev.sh               start / reset the stack
api/                 Python 3.12, FastAPI, async SQLAlchemy, Alembic, uv
  app.py             app wiring, /health, sample-site mount
  config.py          settings from the environment
  core/              database session, shared schema base
  recipes/           models, schemas and routes for recipes
  ingestion/         scraper, extraction agents, normalization, import service and routes
  shopping_list/     combine ingredients across recipes
  alembic/           migrations (applied on container start)
  sample_site/       the bundled recipe website
  seed.py            starter recipes
ui/                  React 19, TypeScript, Vite, TanStack Query, bun
  src/pages/         RecipeList, RecipeDetail, RecipeEdit, ImportRecipe, ShoppingList
  src/services/api/  API client and endpoint functions
  src/utils/         display formatting
```

Useful commands:

```bash
docker compose exec api uv add --dev <package>     # add a Python dependency
docker compose exec ui bun add -d <package>        # add a JS dependency
docker compose exec api uv run alembic revision --autogenerate -m "message"
```

## API

All routes are under `/api/v1`. JSON bodies use camelCase.

| Method | Path | Purpose |
|---|---|---|
| GET | `/recipes` | List. Query: `search`, `tag`, `favorite`, `page`, `page_size` |
| GET | `/recipes/tags` | All tags in use |
| GET | `/recipes/{id}` | One recipe. Query: `servings` to scale |
| PATCH | `/recipes/{id}` | Partial update |
| POST | `/recipes/{id}/favorite` | Body `{"favorite": true}` |
| DELETE | `/recipes/{id}` | Delete |
| POST | `/recipes/import` | Body `{"url": "..."}`: import a recipe from a web page |
| GET | `/imports` | The 20 most recent import attempts |
| POST | `/shopping-list` | Body `{"recipeIds": [1, 2]}` |
| GET | `/health` | Liveness and dependency check (not under `/api/v1`) |

## Product behaviour

### Importing

- Importing a URL fetches the page, extracts the recipe and returns it with `201`.
- Importing a URL that is already saved returns the existing recipe with `200` and does not
  create a copy. The same page is the same recipe regardless of a trailing slash or a
  `#fragment`.
- A page with no recipe on it (no ingredients and no steps) is rejected with `422`; nothing is
  saved.
- A URL that is malformed, unreachable, or answers with an error status is rejected with a
  `4xx`/`502` response and a readable message, never a `500`.
- Every attempt is recorded as an import job that ends as `done` or `failed` (with the reason).
  No job is left `running`.
- In the UI an import can only be submitted once at a time.

### Ingredients, times and images

- Quantities are stored as numbers: `1/2` is 0.5, `1 1/2` and `1½` are 1.5, `2¼` is 2.25.
  A range such as `2-3` stores its lower bound. An ingredient without an amount ("salt, to
  taste") has no quantity.
- Units are stored in a short canonical form: `tsp`, `tbsp`, `cup`, `ml`, `l`, `g`, `kg`, `oz`,
  `lb`, and so on. By cooking convention a lowercase `t` is a teaspoon and an uppercase `T` is a
  tablespoon.
- Preparation notes after a comma ("butter, melted") are stored as the ingredient's note, not as
  part of its name.
- Prep and cook times are stored in minutes, from ISO 8601 durations (`PT1H30M` is 90) or free
  text (`1 hr 30 min` is 90).
- Pictures of the dish are stored as absolute URLs that load in a browser, each picture once.
  Icons, logos and tracking pixels are not stored. The first picture is the recipe's hero image.
- Steps keep the order they have on the page.

### Browsing

- The list shows recipes newest first, in pages. `total` is the number of recipes matching the
  current filters, and the pager reflects it.
- Search matches any part of the title, ignoring case. Changing the search or any filter
  returns to the first page.
- Tags are lowercase, trimmed and unique per recipe however they are entered.
- Durations display as `45m`, `1h` or `1h 30m`.
- Quantities display cook-style: 0.5 as `½`, 1.5 as `1½`, 0.75 as `¾`, 2 as `2`.

### Scaling

- Asking for a recipe with `servings=N` multiplies **every** ingredient quantity by
  `N / recipe servings` and reports `N` as the servings. Ingredients without a quantity are
  unchanged.
- `N` must be a whole number of at least 1; anything else is a `422`. The UI does not let the
  serving count go below 1.
- A recipe with no serving count is returned unscaled.

### Editing and deleting

- `PATCH` changes only the fields present in the request body; everything else is left as it
  was. `updatedAt` moves forward on every successful change.
- A recipe's title cannot be blank and its servings, when given, must be at least 1.
- Deleting a recipe removes it and its ingredients, steps and images, and returns `204`.
  Deleting or requesting a recipe that does not exist returns `404`.
- After a delete, or after a favorite is toggled, the list reflects it without a page reload.

### Shopping list

- The list has one line per ingredient across the chosen recipes. Ingredients with the same
  name are combined, ignoring case and surrounding whitespace.
- Quantities in compatible units are converted and summed (1 cup + 8 tbsp of butter is 1.5 cup).
  Quantities that cannot be converted into each other (cups and grams, or a count and a volume)
  are kept as separate lines rather than added together.
- Each line names the recipes it comes from. Asking for a recipe that does not exist is a `404`.
- In the UI, the recipes ticked for the shopping list are the ones included, whatever page,
  search or filter is showing when the list is opened.

### Operations and accessibility

- `/health` returns `200` only when the database is reachable, and `503` otherwise.
- The UI is usable with a keyboard and a screen reader: images have text alternatives, form
  fields have labels, and buttons have accessible names.
- Destructive actions ask for confirmation.
