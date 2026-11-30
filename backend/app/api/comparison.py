"""API routes for comparative dataset analytics (schema diffs, distribution drifts, quality deltas)."""
from __future__ import annotations

import json
from typing import Any, Dict, List
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from backend.app.database.models import DatasetModel, ValidationRunModel
from backend.app.database.session import get_db
from backend.app.schemas import CompareRequest

router = APIRouter(prefix="/api/compare", tags=["comparison"])


@router.post("")
def compare_datasets(req: CompareRequest, db: Session = Depends(get_db)):
    """Compare two datasets: record counts, schema diffs, numerical statistics, and quality deltas."""
    ds_a = db.query(DatasetModel).filter(DatasetModel.id == req.dataset_id_a).first()
    ds_b = db.query(DatasetModel).filter(DatasetModel.id == req.dataset_id_b).first()

    if not ds_a or not ds_b:
        raise HTTPException(status_code=404, detail="One or both datasets not found for comparison")

    schema_a = json.loads(ds_a.schema_json)
    schema_b = json.loads(ds_b.schema_json)

    cols_a = {c["name"]: c for c in schema_a.get("columns", [])}
    cols_b = {c["name"]: c for c in schema_b.get("columns", [])}

    shared_cols = list(set(cols_a.keys()) & set(cols_b.keys()))
    unique_a = list(set(cols_a.keys()) - set(cols_b.keys()))
    unique_b = list(set(cols_b.keys()) - set(cols_a.keys()))

    # Get validation scores
    val_a = db.query(ValidationRunModel).filter(ValidationRunModel.dataset_id == ds_a.id).order_by(ValidationRunModel.run_timestamp.desc()).first()
    val_b = db.query(ValidationRunModel).filter(ValidationRunModel.dataset_id == ds_b.id).order_by(ValidationRunModel.run_timestamp.desc()).first()

    scores_a = {
        "overall_health": val_a.overall_health if val_a else 100.0,
        "structural": val_a.structural_score if val_a else 100.0,
        "statistical": val_a.statistical_score if val_a else 100.0,
        "relational": val_a.relational_score if val_a else 100.0,
        "domain": val_a.domain_score if val_a else 100.0,
        "privacy": val_a.privacy_score if val_a else 100.0,
    }
    scores_b = {
        "overall_health": val_b.overall_health if val_b else 100.0,
        "structural": val_b.structural_score if val_b else 100.0,
        "statistical": val_b.statistical_score if val_b else 100.0,
        "relational": val_b.relational_score if val_b else 100.0,
        "domain": val_b.domain_score if val_b else 100.0,
        "privacy": val_b.privacy_score if val_b else 100.0,
    }

    # Column comparison rows
    comparison_table = []
    all_col_names = sorted(list(set(cols_a.keys()) | set(cols_b.keys())))
    for col_name in all_col_names:
        in_a = col_name in cols_a
        in_b = col_name in cols_b
        spec_a = cols_a.get(col_name, {})
        spec_b = cols_b.get(col_name, {})

        comparison_table.append({
            "column_name": col_name,
            "in_dataset_a": in_a,
            "in_dataset_b": in_b,
            "type_a": spec_a.get("data_type", "-"),
            "type_b": spec_b.get("data_type", "-"),
            "unit_a": spec_a.get("unit", "-"),
            "unit_b": spec_b.get("unit", "-"),
            "distribution_a": spec_a.get("distribution", "-"),
            "distribution_b": spec_b.get("distribution", "-"),
        })

    return {
        "dataset_a": {
            "id": ds_a.id,
            "name": ds_a.name,
            "domain": ds_a.domain,
            "record_count": ds_a.record_count,
            "column_count": ds_a.column_count,
            "scores": scores_a,
        },
        "dataset_b": {
            "id": ds_b.id,
            "name": ds_b.name,
            "domain": ds_b.domain,
            "record_count": ds_b.record_count,
            "column_count": ds_b.column_count,
            "scores": scores_b,
        },
        "shared_columns_count": len(shared_cols),
        "unique_to_a_count": len(unique_a),
        "unique_to_b_count": len(unique_b),
        "column_diff": comparison_table,
    }
