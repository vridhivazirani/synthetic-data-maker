"""API routes for dataset catalog, retrieval, modification, and multi-format exports."""
from __future__ import annotations

import json
from typing import Any, Dict, List, Optional
import uuid
from datetime import datetime, timezone
from fastapi import APIRouter, Depends, File, Form, HTTPException, Query, Response, UploadFile
from fastapi.responses import Response
from sqlalchemy.orm import Session

from app.evaluation.report_builder import ReportBuilder
from app.exporter import DataExporter
from backend.app.database.models import AuditLogModel, DatasetModel, ValidationRunModel
from backend.app.database.session import get_db
from backend.app.ingestion.file_ingestion import DataIngestionEngine
from backend.app.profiler.dataset_profiler import DatasetProfiler

router = APIRouter(prefix="/api/datasets", tags=["datasets"])


@router.get("")
def list_datasets(
    domain: Optional[str] = None,
    limit: int = 50,
    offset: int = 0,
    db: Session = Depends(get_db),
):
    """List stored datasets with pagination and domain filtering."""
    query = db.query(DatasetModel)
    if domain:
        query = query.filter(DatasetModel.domain.ilike(f"%{domain}%"))

    total = query.count()
    items = query.order_by(DatasetModel.created_at.desc()).offset(offset).limit(limit).all()

    result = []
    for d in items:
        # Get latest validation score
        latest_val = (
            db.query(ValidationRunModel)
            .filter(ValidationRunModel.dataset_id == d.id)
            .order_by(ValidationRunModel.run_timestamp.desc())
            .first()
        )
        quality_score = latest_val.overall_health if latest_val else 100.0

        result.append({
            "id": d.id,
            "name": d.name,
            "domain": d.domain,
            "subdomain": d.subdomain,
            "description": d.description,
            "record_count": d.record_count,
            "column_count": d.column_count,
            "created_at": d.created_at.isoformat() if d.created_at else "",
            "generation_mode": d.generation_mode,
            "seed": d.seed,
            "quality_score": quality_score,
        })

    return {"total": total, "items": result}


@router.get("/{dataset_id}")
def get_dataset(dataset_id: str, db: Session = Depends(get_db)):
    """Retrieve full dataset details, schema, and all generated records."""
    d = db.query(DatasetModel).filter(DatasetModel.id == dataset_id).first()
    if not d:
        raise HTTPException(status_code=404, detail="Dataset not found")

    latest_val = (
        db.query(ValidationRunModel)
        .filter(ValidationRunModel.dataset_id == d.id)
        .order_by(ValidationRunModel.run_timestamp.desc())
        .first()
    )

    schema_data = json.loads(d.schema_json)
    records_data = json.loads(d.records_json)
    val_report = json.loads(latest_val.report_json) if (latest_val and latest_val.report_json) else None

    return {
        "id": d.id,
        "name": d.name,
        "domain": d.domain,
        "subdomain": d.subdomain,
        "description": d.description,
        "record_count": d.record_count,
        "column_count": d.column_count,
        "created_at": d.created_at.isoformat() if d.created_at else "",
        "generation_mode": d.generation_mode,
        "seed": d.seed,
        "schema_spec": schema_data,
        "records": records_data,
        "latest_validation_report": val_report,
    }


@router.delete("/{dataset_id}")
def delete_dataset(dataset_id: str, db: Session = Depends(get_db)):
    """Delete a dataset and its validation history."""
    d = db.query(DatasetModel).filter(DatasetModel.id == dataset_id).first()
    if not d:
        raise HTTPException(status_code=404, detail="Dataset not found")

    db.delete(d)
    audit = AuditLogModel(
        action="DELETE_DATASET",
        domain=d.domain,
        dataset_id=dataset_id,
        details=f"Deleted dataset '{d.name}'",
        status="SUCCESS",
    )
    db.add(audit)
    db.commit()
    return {"status": "success", "message": f"Dataset {dataset_id} deleted."}


@router.patch("/{dataset_id}")
def update_dataset(
    dataset_id: str,
    payload: Dict[str, Any],
    db: Session = Depends(get_db),
):
    """Rename dataset or update description."""
    d = db.query(DatasetModel).filter(DatasetModel.id == dataset_id).first()
    if not d:
        raise HTTPException(status_code=404, detail="Dataset not found")

    if "name" in payload and payload["name"]:
        d.name = payload["name"]
    if "description" in payload:
        d.description = payload["description"]

    db.commit()
    return {"status": "success", "id": d.id, "name": d.name}


@router.get("/{dataset_id}/export")
def export_dataset(
    dataset_id: str,
    format: str = Query("csv", pattern="^(csv|json|parquet|xlsx|sql)$"),
    db: Session = Depends(get_db),
):
    """Export dataset in Parquet, CSV, JSON, Excel, or SQL."""
    d = db.query(DatasetModel).filter(DatasetModel.id == dataset_id).first()
    if not d:
        raise HTTPException(status_code=404, detail="Dataset not found")

    records = json.loads(d.records_json)
    filename = f"{d.name.lower().replace(' ', '_')}"

    if format == "json":
        content = DataExporter.to_json(records)
        return Response(content=content, media_type="application/json", headers={"Content-Disposition": f"attachment; filename={filename}.json"})

    elif format == "parquet":
        b = DataExporter.to_parquet_bytes(records)
        return Response(content=b, media_type="application/octet-stream", headers={"Content-Disposition": f"attachment; filename={filename}.parquet"})

    elif format == "xlsx":
        b = DataExporter.to_excel_bytes(records)
        return Response(content=b, media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet", headers={"Content-Disposition": f"attachment; filename={filename}.xlsx"})

    elif format == "sql":
        content = DataExporter.to_sql(d.name, records)
        return Response(content=content, media_type="text/plain", headers={"Content-Disposition": f"attachment; filename={filename}.sql"})

    else:  # csv default
        content = DataExporter.to_csv(records)
        return Response(content=content, media_type="text/csv", headers={"Content-Disposition": f"attachment; filename={filename}.csv"})


@router.get("/{dataset_id}/report")
def get_validation_report(dataset_id: str, format: str = "markdown", db: Session = Depends(get_db)):
    """Retrieve full validation report in Markdown or JSON."""
    val = (
        db.query(ValidationRunModel)
        .filter(ValidationRunModel.dataset_id == dataset_id)
        .order_by(ValidationRunModel.run_timestamp.desc())
        .first()
    )
    if not val or not val.report_json:
        raise HTTPException(status_code=404, detail="Validation report not found")

    report_dict = json.loads(val.report_json)
    if format == "json":
        return report_dict

    # Return markdown string
    from app.core.types import ResearchValidationReport
    report_obj = ResearchValidationReport(**report_dict)
    md = ReportBuilder.to_markdown(report_obj)
    return {"markdown": md, "quality_scores": report_dict.get("quality_scores", {})}


@router.post("/upload")
async def upload_dataset(
    file: UploadFile = File(...),
    dataset_name: Optional[str] = Form(None),
    domain: Optional[str] = Form(None),
    description: Optional[str] = Form(None),
    db: Session = Depends(get_db),
):
    """Safely ingest reference dataset in CSV, XLSX, JSON, or Parquet format with non-destructive parsing."""
    try:
        content = await file.read()
        filename = file.filename or "uploaded_data.csv"
        df, ingestion_meta = DataIngestionEngine.ingest_bytes(content, filename)

        dataset_id = str(uuid.uuid4())
        name = dataset_name or filename.rsplit(".", 1)[0].replace("_", " ").title()
        dom = domain or "Uploaded Reference"
        format_name = ingestion_meta.get("format", "csv")
        desc = description or f"Ingested reference file '{filename}' ({format_name.upper()})"

        records = df.to_dict(orient="records")
        schema_spec = {
            "dataset_name": name,
            "domain": dom,
            "subdomain": "ground_truth",
            "target_row_count": len(df),
            "columns": [
                {
                    "name": col,
                    "data_type": str(df[col].dtype),
                    "is_nullable": bool(df[col].isnull().any()),
                    "is_unique": bool(df[col].nunique() == len(df)),
                }
                for col in df.columns
            ],
        }

        db_dataset = DatasetModel(
            id=dataset_id,
            name=name,
            domain=dom,
            subdomain="ground_truth",
            description=desc,
            record_count=len(df),
            column_count=len(df.columns),
            generation_mode="uploaded",
            seed=0,
            schema_json=json.dumps(schema_spec),
            records_json=json.dumps(records),
            created_at=datetime.now(timezone.utc),
        )
        db.add(db_dataset)

        db.add(AuditLogModel(
            action="UPLOAD_DATASET",
            domain=dom,
            dataset_id=dataset_id,
            details=f"Uploaded '{filename}' ({len(df)} rows, {len(df.columns)} columns) via DataIngestionEngine",
            status="SUCCESS",
        ))
        db.commit()

        return {
            "status": "success",
            "dataset_id": dataset_id,
            "name": name,
            "domain": dom,
            "record_count": len(df),
            "column_count": len(df.columns),
            "schema_spec": schema_spec,
            "ingestion_metadata": ingestion_meta,
            "preview_records": records[:10],
        }
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Ingestion failed: {str(e)}")


@router.get("/{dataset_id}/profile")
def profile_dataset_endpoint(dataset_id: str, db: Session = Depends(get_db)):
    """Run autonomous mathematical dataset profiling on stored dataset."""
    import pandas as pd
    d = db.query(DatasetModel).filter(DatasetModel.id == dataset_id).first()
    if not d:
        raise HTTPException(status_code=404, detail="Dataset not found")

    records = json.loads(d.records_json)
    if not records:
        raise HTTPException(status_code=400, detail="Dataset contains no records to profile.")

    df = pd.DataFrame(records)
    profile = DatasetProfiler.profile_dataset(df, dataset_name=d.name)
    return {
        "dataset_id": d.id,
        "dataset_name": d.name,
        "domain": d.domain,
        "profile": profile,
    }
