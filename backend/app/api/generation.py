"""API routes for generating synthetic datasets and executing 6-layer research validation."""
from __future__ import annotations

import json
import uuid
from datetime import datetime
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.generators.universal_generator import UniversalDataGenerator
from app.validators.six_layer_validator import SixLayerValidator
from backend.app.database.models import AuditLogModel, DatasetModel, ValidationRunModel
from backend.app.database.session import get_db
from backend.app.schemas import GenerateRequest

router = APIRouter(prefix="/api/generate", tags=["generation"])


@router.post("")
def generate_and_validate(req: GenerateRequest, db: Session = Depends(get_db)):
    """Generate records according to schema, run 6-layer research validation, and persist to DB."""
    schema = req.schema_spec
    if req.target_rows:
        schema.target_row_count = req.target_rows
    if req.seed is not None:
        schema.seed = req.seed

    try:
        # 1. Synthesize Data
        generator = UniversalDataGenerator(seed=schema.seed)
        df = generator.generate(schema)

        # 2. Run 6-Layer Research Validation
        validator = SixLayerValidator(schema)
        report, validated_df = validator.validate(df)

        # 3. Store Dataset in Database
        dataset_id = str(uuid.uuid4())
        records = validated_df.to_dict(orient="records")

        db_dataset = DatasetModel(
            id=dataset_id,
            name=schema.dataset_name,
            domain=schema.domain,
            subdomain=schema.subdomain,
            description=schema.description,
            record_count=len(validated_df),
            column_count=len(schema.columns),
            generation_mode=req.generation_mode or "guided",
            seed=schema.seed,
            schema_json=schema.model_dump_json(),
            records_json=json.dumps(records),
            created_at=datetime.utcnow(),
        )
        db.add(db_dataset)

        # 4. Store Validation Run
        val_id = str(uuid.uuid4())
        qs = report.quality_scores
        db_val = ValidationRunModel(
            id=val_id,
            dataset_id=dataset_id,
            run_timestamp=datetime.utcnow(),
            overall_health=qs.overall_health,
            structural_score=qs.structural_score,
            statistical_score=qs.statistical_score,
            relational_score=qs.relational_score,
            domain_score=qs.domain_score,
            privacy_score=qs.privacy_score,
            utility_score=qs.utility_score,
            passed=(qs.overall_health >= 90.0),
            report_markdown=json.dumps(report.model_dump()),
            report_json=report.model_dump_json(),
            audit_summary_json=json.dumps(report.audit_summary),
        )
        db.add(db_val)

        # 5. Add Audit Log
        audit = AuditLogModel(
            action="GENERATE_DATASET",
            domain=schema.domain,
            dataset_id=dataset_id,
            details=f"Generated {len(validated_df)} records across {len(schema.columns)} columns. Overall health: {qs.overall_health}%",
            status="SUCCESS",
        )
        db.add(audit)
        db.commit()

        return {
            "status": "success",
            "dataset_id": dataset_id,
            "validation_id": val_id,
            "dataset_name": schema.dataset_name,
            "record_count": len(validated_df),
            "column_count": len(schema.columns),
            "records": records[:100],  # Return preview
            "validation_report": report.model_dump(),
        }
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=f"Generation failed: {str(e)}")
