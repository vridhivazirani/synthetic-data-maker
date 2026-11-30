"""Data Documentation Generator API Router."""
from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from backend.app.database.session import get_db
from backend.app.database.models import DatasetModel
from backend.app.services.docs_generator import DataDocumentationGenerator

router = APIRouter(prefix="/api/v1/docs", tags=["Dataset Documentation"])


@router.get("/generate/{dataset_id}")
def generate_dataset_docs(dataset_id: str, db: Session = Depends(get_db)):
    """Compile comprehensive data dictionary, specification sheets, and Markdown documentation."""
    ds = db.query(DatasetModel).filter(DatasetModel.id == dataset_id).first()
    if not ds:
        raise HTTPException(status_code=404, detail="Dataset not found")

    meta = {
        "id": ds.id,
        "name": ds.name,
        "domain": ds.domain,
        "subdomain": ds.subdomain,
        "created_at": ds.created_at.isoformat() if ds.created_at else None,
    }

    doc = DataDocumentationGenerator.generate_documentation(
        dataset_meta=meta,
        records=ds.records or [],
        schema=ds.schema_def or [],
    )
    return doc
