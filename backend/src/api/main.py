from __future__ import annotations

import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from src.api.routes import datasets, evals, health, results
from src.db.database import close_db, init_db

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)-8s %(name)s - %(message)s",
)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("Starting ModelBench API …")
    await init_db()
    logger.info("Database tables ready")
    yield
    logger.info("Shutting down …")
    await close_db()


app = FastAPI(
    title="ModelBench",
    description="LLM Evaluation & Observability Platform",
    version="0.1.0",
    lifespan=lifespan,
)

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://127.0.0.1:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Routes
app.include_router(health.router)
app.include_router(datasets.router, prefix="/api")
app.include_router(evals.router, prefix="/api")
app.include_router(results.router, prefix="/api")
