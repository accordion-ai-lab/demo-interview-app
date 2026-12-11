from alembic import context
from sqlalchemy import create_engine

from config import settings
from core.orm import Base
import ingestion.models  # noqa: F401 — registers tables with the metadata
import recipes.models  # noqa: F401

target_metadata = Base.metadata


def run_migrations() -> None:
    engine = create_engine(settings.sync_postgres_url)
    with engine.connect() as connection:
        context.configure(connection=connection, target_metadata=target_metadata)
        with context.begin_transaction():
            context.run_migrations()


run_migrations()
