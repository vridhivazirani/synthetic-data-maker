"""Data Quality Doctor API Router: Automated health inspections and self-healing data repairs."""
from __future__ import annotations

from typing import Any, Dict, List, Optional
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.orm import Session

from backend.app.database.session import get_db
from backend.app.database.models import DatasetModel
from backend.app.validators.doctor import DataQualityDoctor

router = APIRouter(prefix="/api/v1/doctor", tags=["Data Quality Doctor"])


class DiagnoseRequest(BaseModel):
    dataset_id: Optional[str] = None
    records: Optional[List[Dict[str, Any]]] = None
    schema_def: Optional[List[Dict[str, Any]]] = None


class RepairRequest(BaseModel):
    dataset_id: Optional[str] = None
    records: Optional[List[Dict[str, Any]]] = None
    schema_def: Optional[List[Dict[str, Any]]] = None
    strategy: str = "auto"


@router.post("/diagnose")
def diagnose_dataset(req: DiagnoseRequest, db: Session = Depends(get_db)):
    """Inspect dataset for nulls, extreme outliers, non-negativity breaches, and domain issues."""
    records_to_use = req.records
    schema_to_use = req.schema_def

    if not records_to_use and req.dataset_id:
        ds = db.query(DatasetModel).filter(DatasetModel.id == req.dataset_id).first()
        if not ds:
            raise HTTPException(status_code=404, detail="Dataset not found")
        records_to_use = ds.records
        schema_to_use = ds.schema_def

    if not records_to_use:
        raise HTTPException(status_code=400, detail="No records or dataset_id provided")

    doctor = DataQualityDoctor()
    diagnosis = doctor.diagnose(records_to_use, schema_to_use)
    return diagnosis


@router.post("/repair")
def repair_dataset(req: RepairRequest, db: Session = Depends(get_db)):
    """Apply self-healing repairs to fix diagnosed issues and return repaired records and health gain."""
    records_to_use = req.records
    schema_to_use = req.schema_def

    if not records_to_use and req.dataset_id:
        ds = db.query(DatasetModel).filter(DatasetModel.id == req.dataset_id).first()
        if not ds:
            raise HTTPException(status_code=404, detail="Dataset not found")
        records_to_use = ds.records
        schema_to_use = ds.schema_def

    if not records_to_use:
        raise HTTPException(status_code=400, detail="No records or dataset_id provided")

    doctor = DataQualityDoctor()
    repair_result = doctor.repair_dataset(records_to_use, schema_to_use, strategy=req.strategy)
    return repair_result
