from __future__ import annotations

import csv
import io
import json
import random
import uuid
from typing import BinaryIO

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from src.datasets.models import Dataset, DataPoint, DatasetVersion, EvalResult, EvalRun
from src.datasets.schemas import (
    DataPointCreate,
    DatasetCreate,
    DatasetUpdate,
    DatasetVersionCreate,
)


# ---------------------------------------------------------------------------
# Dataset CRUD
# ---------------------------------------------------------------------------

async def create_dataset(session: AsyncSession, data: DatasetCreate) -> Dataset:
    ds = Dataset(name=data.name, description=data.description)
    session.add(ds)
    await session.flush()
    # Create initial version
    v = DatasetVersion(dataset_id=ds.id, version=1)
    session.add(v)
    await session.flush()
    return ds


async def list_datasets(session: AsyncSession) -> list[Dataset]:
    stmt = (
        select(Dataset)
        .options(selectinload(Dataset.versions))
        .order_by(Dataset.created_at.desc())
    )
    result = await session.execute(stmt)
    return list(result.scalars().all())


async def get_dataset(session: AsyncSession, dataset_id: uuid.UUID) -> Dataset | None:
    stmt = (
        select(Dataset)
        .where(Dataset.id == dataset_id)
        .options(selectinload(Dataset.versions).selectinload(DatasetVersion.datapoints))
    )
    result = await session.execute(stmt)
    return result.scalar_one_or_none()


async def update_dataset(
    session: AsyncSession, dataset_id: uuid.UUID, data: DatasetUpdate
) -> Dataset | None:
    ds = await get_dataset(session, dataset_id)
    if ds is None:
        return None
    if data.name is not None:
        ds.name = data.name
    if data.description is not None:
        ds.description = data.description
    await session.flush()
    return ds


async def delete_dataset(session: AsyncSession, dataset_id: uuid.UUID) -> bool:
    ds = await session.get(Dataset, dataset_id)
    if ds is None:
        return False
    await session.delete(ds)
    await session.flush()
    return True


# ---------------------------------------------------------------------------
# Version management
# ---------------------------------------------------------------------------

async def create_version(
    session: AsyncSession,
    dataset_id: uuid.UUID,
    data: DatasetVersionCreate | None = None,
) -> DatasetVersion:
    # Get max version number
    stmt = select(func.max(DatasetVersion.version)).where(
        DatasetVersion.dataset_id == dataset_id
    )
    result = await session.execute(stmt)
    max_ver = result.scalar() or 0

    desc = data.description if data else None
    v = DatasetVersion(dataset_id=dataset_id, version=max_ver + 1, description=desc)
    session.add(v)
    await session.flush()
    return v


async def get_latest_version(
    session: AsyncSession, dataset_id: uuid.UUID
) -> DatasetVersion | None:
    stmt = (
        select(DatasetVersion)
        .where(DatasetVersion.dataset_id == dataset_id)
        .options(selectinload(DatasetVersion.datapoints))
        .order_by(DatasetVersion.version.desc())
        .limit(1)
    )
    result = await session.execute(stmt)
    return result.scalar_one_or_none()


async def get_version(
    session: AsyncSession, dataset_id: uuid.UUID, version: int
) -> DatasetVersion | None:
    stmt = (
        select(DatasetVersion)
        .where(
            DatasetVersion.dataset_id == dataset_id,
            DatasetVersion.version == version,
        )
        .options(selectinload(DatasetVersion.datapoints))
    )
    result = await session.execute(stmt)
    return result.scalar_one_or_none()


async def get_version_by_id(
    session: AsyncSession, version_id: uuid.UUID
) -> DatasetVersion | None:
    stmt = (
        select(DatasetVersion)
        .where(DatasetVersion.id == version_id)
        .options(selectinload(DatasetVersion.datapoints))
    )
    result = await session.execute(stmt)
    return result.scalar_one_or_none()


# ---------------------------------------------------------------------------
# Datapoint management
# ---------------------------------------------------------------------------

async def add_datapoints(
    session: AsyncSession,
    version_id: uuid.UUID,
    datapoints: list[DataPointCreate],
) -> list[DataPoint]:
    objs = [
        DataPoint(
            version_id=version_id,
            input=dp.input,
            expected_output=dp.expected_output,
            metadata_=dp.metadata_,
            split=dp.split,
        )
        for dp in datapoints
    ]
    session.add_all(objs)
    await session.flush()
    return objs


async def upload_csv(
    session: AsyncSession,
    version_id: uuid.UUID,
    file: BinaryIO,
    input_col: str = "input",
    output_col: str = "expected_output",
) -> list[DataPoint]:
    """Parse a CSV file and insert rows as datapoints."""
    content = file.read().decode("utf-8")
    reader = csv.DictReader(io.StringIO(content))
    datapoints: list[DataPointCreate] = []
    for row in reader:
        dp = DataPointCreate(
            input=row[input_col],
            expected_output=row.get(output_col),
            metadata={k: v for k, v in row.items() if k not in {input_col, output_col}},
        )
        datapoints.append(dp)
    return await add_datapoints(session, version_id, datapoints)


async def upload_jsonl(
    session: AsyncSession,
    version_id: uuid.UUID,
    file: BinaryIO,
    input_key: str = "input",
    output_key: str = "expected_output",
) -> list[DataPoint]:
    """Parse a JSONL file and insert rows as datapoints."""
    content = file.read().decode("utf-8")
    datapoints: list[DataPointCreate] = []
    for line in content.strip().splitlines():
        obj = json.loads(line)
        dp = DataPointCreate(
            input=obj[input_key],
            expected_output=obj.get(output_key),
            metadata={k: v for k, v in obj.items() if k not in {input_key, output_key}},
        )
        datapoints.append(dp)
    return await add_datapoints(session, version_id, datapoints)


async def assign_splits(
    session: AsyncSession,
    version_id: uuid.UUID,
    train_ratio: float = 0.8,
    seed: int = 42,
) -> None:
    """Randomly assign datapoints to train/test splits."""
    ver = await get_version_by_id(session, version_id)
    if ver is None:
        return
    rng = random.Random(seed)
    for dp in ver.datapoints:
        dp.split = "train" if rng.random() < train_ratio else "test"
    await session.flush()


# ---------------------------------------------------------------------------
# Eval run persistence
# ---------------------------------------------------------------------------

async def create_eval_run(session: AsyncSession, **kwargs) -> EvalRun:
    run = EvalRun(**kwargs)
    session.add(run)
    await session.flush()
    return run


async def save_eval_results(
    session: AsyncSession, results: list[EvalResult]
) -> None:
    session.add_all(results)
    await session.flush()


async def get_eval_run(session: AsyncSession, run_id: uuid.UUID) -> EvalRun | None:
    stmt = (
        select(EvalRun)
        .where(EvalRun.id == run_id)
        .options(selectinload(EvalRun.results))
    )
    result = await session.execute(stmt)
    return result.scalar_one_or_none()


async def list_eval_runs(
    session: AsyncSession,
    dataset_id: uuid.UUID | None = None,
    limit: int = 50,
    offset: int = 0,
) -> list[EvalRun]:
    stmt = select(EvalRun).order_by(EvalRun.created_at.desc()).limit(limit).offset(offset)
    if dataset_id is not None:
        # Filter runs whose version belongs to the given dataset
        stmt = stmt.join(DatasetVersion, EvalRun.dataset_version_id == DatasetVersion.id).where(
            DatasetVersion.dataset_id == dataset_id
        )
    result = await session.execute(stmt)
    return list(result.scalars().all())


async def get_runs_for_comparison(
    session: AsyncSession, run_ids: list[uuid.UUID]
) -> list[EvalRun]:
    stmt = (
        select(EvalRun)
        .where(EvalRun.id.in_(run_ids))
        .options(selectinload(EvalRun.results))
    )
    result = await session.execute(stmt)
    return list(result.scalars().all())
