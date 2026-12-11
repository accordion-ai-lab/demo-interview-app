import logging
from contextlib import asynccontextmanager
from pathlib import Path

import uvicorn
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError

from config import settings
from core.orm import SessionLocal, engine
from ingestion.agent import active_extractor_name
from ingestion.routes import router as ingestion_router
import recipes
from seed import seed_if_empty
import shopping_list

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
logger = logging.getLogger(__name__)

API_PREFIX = "/api/v1"


@asynccontextmanager
async def lifespan(app: FastAPI):
    async with SessionLocal() as db:
        await seed_if_empty(db)
    logger.info("Recipe extractor: %s", active_extractor_name())
    yield
    await engine.dispose()


app = FastAPI(title="Recipe Box API", version="0.1.0", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_methods=["*"],
    allow_headers=["*"],
)

# The import route is registered first so /recipes/import is never read as /recipes/{recipe_id}.
app.include_router(ingestion_router, prefix=API_PREFIX)
app.include_router(recipes.router, prefix=API_PREFIX)
app.include_router(shopping_list.router, prefix=API_PREFIX)

# A small recipe website served from this process, so imports can be tried (and
# tested) without the public internet. See sample_site/index.html.
app.mount(
    "/sample-site",
    StaticFiles(directory=Path(__file__).parent / "sample_site", html=True),
    name="sample-site",
)


@app.get("/health")
async def health() -> dict[str, str]:
    """Liveness and dependency check."""
    report = {"status": "ok", "extractor": active_extractor_name()}
    try:
        async with engine.connect() as conn:
            await conn.execute(text("SELECT 1"))
        report["postgres"] = "ok"
    except (SQLAlchemyError, OSError) as exc:
        report["postgres"] = f"error: {exc.__class__.__name__}"
    return report


if __name__ == "__main__":
    uvicorn.run("app:app", host="0.0.0.0", port=settings.api_port, reload=True)
