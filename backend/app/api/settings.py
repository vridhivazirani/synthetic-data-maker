"""API routes for platform settings, audit logs, and configuration."""
from __future__ import annotations

import json
from typing import Any, Dict, List
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from backend.app.database.models import AuditLogModel, ProjectSettingModel
from backend.app.database.session import get_db

router = APIRouter(prefix="/api/settings", tags=["settings"])


@router.get("")
def get_settings(db: Session = Depends(get_db)):
    """Retrieve current platform settings and recent audit logs."""
    settings_records = db.query(ProjectSettingModel).all()
    settings_dict = {s.key: s.value for s in settings_records}

    # Recent audit logs
    logs = (
        db.query(AuditLogModel)
        .order_by(AuditLogModel.timestamp.desc())
        .limit(25)
        .all()
    )
    audit_logs = [
        {
            "id": l.id,
            "timestamp": l.timestamp.isoformat() if l.timestamp else "",
            "action": l.action,
            "domain": l.domain,
            "dataset_id": l.dataset_id,
            "details": l.details,
            "status": l.status,
        }
        for l in logs
    ]

    return {
        "engine_mode": settings_dict.get("engine_mode", "hybrid_local"),
        "default_export_format": settings_dict.get("default_export_format", "parquet"),
        "max_repair_retries": int(settings_dict.get("max_repair_retries", "3")),
        "default_row_count": int(settings_dict.get("default_row_count", "100")),
        "has_gemini_key": bool(settings_dict.get("gemini_api_key")),
        "has_openai_key": bool(settings_dict.get("openai_api_key")),
        "audit_logs": audit_logs,
    }


@router.post("")
def update_settings(payload: Dict[str, Any], db: Session = Depends(get_db)):
    """Update platform configurations."""
    for key, value in payload.items():
        if value is None:
            continue
        record = db.query(ProjectSettingModel).filter(ProjectSettingModel.key == key).first()
        if record:
            record.value = str(value)
        else:
            db.add(ProjectSettingModel(key=key, value=str(value)))

    audit = AuditLogModel(
        action="UPDATE_SETTINGS",
        domain="System",
        details=f"Updated settings keys: {', '.join(payload.keys())}",
        status="SUCCESS",
    )
    db.add(audit)
    db.commit()
    return {"status": "success", "message": "Settings updated"}
