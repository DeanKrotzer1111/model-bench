from __future__ import annotations

import uuid

from fastapi import APIRouter, File, HTTPException, Query, UploadFile

from src.api.deps import DbSession
from src.datasets import service
from src.datasets.schemas import (
    DataPointCreate,
    DataPointOut,
    DatasetCreate,
    DatasetOut,
    DatasetUpdate,
    DatasetVersionCreate,
    DatasetVersionOut,
)

router = APIRouter(prefix="/datasets", tags=["datasets"])


# ---------------------------------------------------------------------------
# Dataset CRUD
# ---------------------------------------------------------------------------

@router.get("", response_model=list[DatasetOut])
async def list_datasets(session: DbSession):
    datasets = await service.list_datasets(session)
    result = []
    for ds in datasets:
        out = DatasetOut.model_validate(ds)
        out.version_count = len(ds.versions)
        result.append(out)
    return result


@router.post("", response_model=DatasetOut, status_code=201)
async def create_dataset(data: DatasetCreate, session: DbSession):
    ds = await service.create_dataset(session, data)
    out = DatasetOut.model_validate(ds)
    out.version_count = 1
    return out


@router.get("/{dataset_id}", response_model=DatasetOut)
async def get_dataset(dataset_id: uuid.UUID, session: DbSession):
    ds = await service.get_dataset(session, dataset_id)
    if ds is None:
        raise HTTPException(status_code=404, detail="Dataset not found")
    out = DatasetOut.model_validate(ds)
    out.version_count = len(ds.versions)
    return out


@router.patch("/{dataset_id}", response_model=DatasetOut)
async def update_dataset(
    dataset_id: uuid.UUID, data: DatasetUpdate, session: DbSession
):
    ds = await service.update_dataset(session, dataset_id, data)
    if ds is None:
        raise HTTPException(status_code=404, detail="Dataset not found")
    return DatasetOut.model_validate(ds)


@router.delete("/{dataset_id}", status_code=204)
async def delete_dataset(dataset_id: uuid.UUID, session: DbSession):
    deleted = await service.delete_dataset(session, dataset_id)
    if not deleted:
        raise HTTPException(status_code=404, detail="Dataset not found")


# ---------------------------------------------------------------------------
# Versions
# ---------------------------------------------------------------------------

@router.post("/{dataset_id}/versions", response_model=DatasetVersionOut, status_code=201)
async def create_version(
    dataset_id: uuid.UUID,
    session: DbSession,
    data: DatasetVersionCreate | None = None,
):
    ds = await service.get_dataset(session, dataset_id)
    if ds is None:
        raise HTTPException(status_code=404, detail="Dataset not found")
    ver = await service.create_version(session, dataset_id, data)
    out = DatasetVersionOut.model_validate(ver)
    out.datapoint_count = 0
    return out


@router.get("/{dataset_id}/versions/{version}", response_model=DatasetVersionOut)
async def get_version(
    dataset_id: uuid.UUID, version: int, session: DbSession
):
    ver = await service.get_version(session, dataset_id, version)
    if ver is None:
        raise HTTPException(status_code=404, detail="Version not found")
    out = DatasetVersionOut.model_validate(ver)
    out.datapoint_count = len(ver.datapoints)
    return out


# ---------------------------------------------------------------------------
# Datapoints
# ---------------------------------------------------------------------------

@router.post(
    "/{dataset_id}/versions/{version}/datapoints",
    response_model=list[DataPointOut],
    status_code=201,
)
async def add_datapoints(
    dataset_id: uuid.UUID,
    version: int,
    datapoints: list[DataPointCreate],
    session: DbSession,
):
    ver = await service.get_version(session, dataset_id, version)
    if ver is None:
        raise HTTPException(status_code=404, detail="Version not found")
    dps = await service.add_datapoints(session, ver.id, datapoints)
    return [DataPointOut.model_validate(dp) for dp in dps]


@router.get(
    "/{dataset_id}/versions/{version}/datapoints",
    response_model=list[DataPointOut],
)
async def list_datapoints(
    dataset_id: uuid.UUID, version: int, session: DbSession
):
    ver = await service.get_version(session, dataset_id, version)
    if ver is None:
        raise HTTPException(status_code=404, detail="Version not found")
    return [DataPointOut.model_validate(dp) for dp in ver.datapoints]


@router.post(
    "/{dataset_id}/versions/{version}/upload",
    response_model=dict,
    status_code=201,
)
async def upload_file(
    dataset_id: uuid.UUID,
    version: int,
    session: DbSession,
    file: UploadFile = File(...),
    input_col: str = Query("input"),
    output_col: str = Query("expected_output"),
):
    ver = await service.get_version(session, dataset_id, version)
    if ver is None:
        raise HTTPException(status_code=404, detail="Version not found")

    filename = file.filename or ""
    if filename.endswith(".csv"):
        dps = await service.upload_csv(session, ver.id, file.file, input_col, output_col)
    elif filename.endswith(".jsonl"):
        dps = await service.upload_jsonl(session, ver.id, file.file, input_col, output_col)
    else:
        raise HTTPException(status_code=400, detail="Unsupported file format. Use .csv or .jsonl")

    return {"uploaded": len(dps)}


@router.post("/{dataset_id}/versions/{version}/split", response_model=dict)
async def split_dataset(
    dataset_id: uuid.UUID,
    version: int,
    session: DbSession,
    train_ratio: float = Query(0.8, ge=0.0, le=1.0),
    seed: int = Query(42),
):
    ver = await service.get_version(session, dataset_id, version)
    if ver is None:
        raise HTTPException(status_code=404, detail="Version not found")
    await service.assign_splits(session, ver.id, train_ratio, seed)
    return {"status": "ok", "train_ratio": train_ratio}
