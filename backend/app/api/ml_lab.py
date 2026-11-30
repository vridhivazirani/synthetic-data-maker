"""Machine Learning Readiness & Fidelity Evaluation Lab API Router."""
from __future__ import annotations

from typing import Any, Dict, List, Optional
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from backend.app.database.session import get_db
from backend.app.database.models import DatasetModel
from backend.app.ml_lab.evaluation_lab import FidelityEvaluationLab
from backend.app.ml_lab.ml_readiness import MLReadinessLab

router = APIRouter(prefix="/api/v1/ml-lab", tags=["Machine Learning Lab"])


class TrainModelRequest(BaseModel):
    dataset_id: Optional[str] = None
    records: Optional[List[Dict[str, Any]]] = None
    target_column: str
    model_name: str = Field(default="random_forest", description="random_forest, gradient_boosting, logistic_regression, ridge")
    task_type: str = Field(default="auto", description="auto, classification, regression")


class EvaluateFidelityRequest(BaseModel):
    synthetic_dataset_id: Optional[str] = None
    real_records: List[Dict[str, Any]]
    synthetic_records: Optional[List[Dict[str, Any]]] = None


@router.post("/train")
def train_model(req: TrainModelRequest, db: Session = Depends(get_db)):
    """Train real Scikit-Learn model on synthetic dataset and calculate accuracy, confusion matrix, and feature importance."""
    records_to_use = req.records

    if not records_to_use and req.dataset_id:
        ds = db.query(DatasetModel).filter(DatasetModel.id == req.dataset_id).first()
        if not ds:
            raise HTTPException(status_code=404, detail="Dataset not found")
        records_to_use = ds.records

    if not records_to_use:
        latest_ds = db.query(DatasetModel).order_by(DatasetModel.created_at.desc()).first()
        if latest_ds and latest_ds.records:
            records_to_use = latest_ds.records

    if not records_to_use:
        raise HTTPException(status_code=400, detail="No datasets or records available for model training")

    lab = MLReadinessLab()
    try:
        results = lab.train_and_evaluate(
            records=records_to_use,
            target_column=req.target_column,
            model_name=req.model_name,
            task_type=req.task_type,
        )
        return results
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.post("/evaluate-fidelity")
def evaluate_fidelity(req: EvaluateFidelityRequest, db: Session = Depends(get_db)):
    """Compare real reference dataset against synthetic dataset to evaluate statistical distance (KS test, Wasserstein)."""
    synth_records = req.synthetic_records

    if not synth_records and req.synthetic_dataset_id:
        ds = db.query(DatasetModel).filter(DatasetModel.id == req.synthetic_dataset_id).first()
        if not ds:
            raise HTTPException(status_code=404, detail="Synthetic dataset not found")
        synth_records = ds.records

    if not synth_records or not req.real_records:
        raise HTTPException(status_code=400, detail="Both real_records and synthetic dataset must be provided")

    eval_lab = FidelityEvaluationLab()
    result = eval_lab.evaluate(real_records=req.real_records, synthetic_records=synth_records)
    return result
