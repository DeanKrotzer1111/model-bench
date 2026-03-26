"""
Lightweight migration helper.

For production use, wire up Alembic properly. This module provides
a quick ``python -m src.db.migrations`` entrypoint that creates all
tables from the current SQLAlchemy metadata.
"""
from __future__ import annotations

import asyncio

from src.db.database import init_db

# Ensure all models are imported so metadata is populated.
import src.datasets.models  # noqa: F401
import src.runner.schemas  # noqa: F401


async def run_migrations() -> None:
    print("Creating / updating database tables …")
    await init_db()
    print("Done.")


if __name__ == "__main__":
    asyncio.run(run_migrations())
