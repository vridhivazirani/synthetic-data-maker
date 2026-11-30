"""API routes for platform overview metrics backed by real database data."""
from __future__ import annotations

from typing import Any, Dict, List
from fastapi import APIRouter, Depends
from sqlalchemy import func
from sqlalchemy.orm import Session

from backend.app.database.models import AuditLogModel, DatasetModel, ValidationRunModel
from backend.app.database.session import get_db
from backend.app.schemas import OverviewMetrics

router = APIRouter(prefix="/api/overview", tags=["overview"])


@router.get("", response_model=OverviewMetrics)
def get_overview_metrics(db: Session = Depends(get_db)) -> OverviewMetrics:
    """Compute real dashboard metrics directly from database tables."""
    total_datasets = db.query(DatasetModel).count()
    total_records = db.query(func.sum(DatasetModel.record_count)).scalar() or 0

    successful_validations = db.query(ValidationRunModel).filter(ValidationRunModel.passed == True).count()
    failed_validations = db.query(ValidationRunModel).filter(ValidationRunModel.passed == False).count()

    overall_health_avg = db.query(func.avg(ValidationRunModel.overall_health)).scalar() or 100.0

    # Domain distribution
    domains = (
        db.query(DatasetModel.domain, func.count(DatasetModel.id))
        .group_by(DatasetModel.domain)
        .all()
    )
    domain_dist = {domain: count for domain, count in domains}

    # Recent generation activity
    recent_audits = (
        db.query(AuditLogModel)
        .order_by(AuditLogModel.timestamp.desc())
        .limit(10)
        .all()
    )
    recent_activity = [
        {
            "id": a.id,
            "timestamp": a.timestamp.isoformat() if a.timestamp else "",
            "action": a.action,
            "domain": a.domain or "Universal",
            "details": a.details,
            "status": a.status,
        }
        for a in recent_audits
    ]

    # Generation history timeline (recent datasets)
    recent_ds = (
        db.query(DatasetModel)
        .order_by(DatasetModel.created_at.desc())
        .limit(8)
        .all()
    )
    history = [
        {
            "id": d.id,
            "name": d.name,
            "domain": d.domain,
            "records": d.record_count,
            "columns": d.column_count,
            "created_at": d.created_at.strftime("%b %d, %H:%M") if d.created_at else "",
        }
        for d in recent_ds
    ]

    return OverviewMetrics(
        total_datasets=total_datasets,
        total_records=int(total_records),
        successful_validations=successful_validations,
        failed_validations=failed_validations,
        overall_health_avg=round(float(overall_health_avg), 1),
        domain_distribution=domain_dist,
        recent_activity=recent_activity,
        generation_history=history,
    )
