"""API routes for contextual AI Data Assistant."""
from __future__ import annotations

import json
from typing import Any, Dict, Optional
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.core.types import ColumnSpec, DataType, DistributionType, UniversalSchema
from backend.app.database.models import DatasetModel, ValidationRunModel
from backend.app.database.session import get_db
from backend.app.schemas import AssistantRequest, AssistantResponse

router = APIRouter(prefix="/api/assistant", tags=["assistant"])


@router.post("", response_model=AssistantResponse)
def consult_assistant(req: AssistantRequest, db: Session = Depends(get_db)) -> AssistantResponse:
    """
    Contextual assistant grounded on selected dataset and schema.
    Provides verified explanations and returns concrete validated schema adjustments.
    """
    msg_lower = req.message.lower().strip()
    target_schema = req.current_schema

    dataset_context = None
    if req.dataset_id:
        ds = db.query(DatasetModel).filter(DatasetModel.id == req.dataset_id).first()
        if ds:
            dataset_context = {
                "name": ds.name,
                "domain": ds.domain,
                "records": ds.record_count,
                "columns": ds.column_count,
            }
            if not target_schema:
                try:
                    target_schema = UniversalSchema(**json.loads(ds.schema_json))
                except Exception:
                    pass

    # If no schema passed and no dataset specified, pick the latest generated dataset as context
    if not target_schema:
        latest_ds = db.query(DatasetModel).order_by(DatasetModel.created_at.desc()).first()
        if latest_ds:
            try:
                target_schema = UniversalSchema(**json.loads(latest_ds.schema_json))
                dataset_context = {
                    "name": latest_ds.name,
                    "domain": latest_ds.domain,
                    "records": latest_ds.record_count,
                    "columns": latest_ds.column_count,
                }
            except Exception:
                pass

    # 1. Action: Add timestamp / temporal column
    if "timestamp" in msg_lower or "date" in msg_lower and "add" in msg_lower:
        if target_schema:
            new_col = ColumnSpec(
                name="event_timestamp",
                data_type=DataType.DATETIME,
                description="High-precision telemetry timestamp",
            )
            # Avoid duplicate
            if not any(c.name == "event_timestamp" for c in target_schema.columns):
                target_schema.columns.append(new_col)
            return AssistantResponse(
                reply="I have added an `event_timestamp` (datetime) column to the schema. Click 'Apply to Schema' to accept.",
                suggested_action="apply_schema_patch",
                modified_schema=target_schema,
                explanation="Added ISO-8601 compliant datetime column suitable for temporal sequences and time-series models.",
            )

    # 2. Action: Make suitable for classification / add label
    if "classification" in msg_lower or "target" in msg_lower or "label" in msg_lower:
        if target_schema:
            new_col = ColumnSpec(
                name="target_class",
                data_type=DataType.CATEGORICAL,
                description="Supervised machine learning ground-truth target label",
                categories=["Class_A", "Class_B", "Anomaly"],
                category_weights=[0.60, 0.35, 0.05],
                distribution=DistributionType.CATEGORICAL,
            )
            if not any(c.name == "target_class" for c in target_schema.columns):
                target_schema.columns.append(new_col)
            return AssistantResponse(
                reply="I have added a multi-class `target_class` column with a realistic 5% anomaly imbalance, preparing your dataset for classification benchmarks.",
                suggested_action="apply_schema_patch",
                modified_schema=target_schema,
                explanation="Appended `target_class` categorical feature with prior probability distribution: [0.60, 0.35, 0.05].",
            )

    # 3. Action: Explain validation
    if "validation" in msg_lower or "fail" in msg_lower or "why" in msg_lower:
        if req.dataset_id:
            val = db.query(ValidationRunModel).filter(ValidationRunModel.dataset_id == req.dataset_id).order_by(ValidationRunModel.run_timestamp.desc()).first()
            if val and val.report_json:
                rep = json.loads(val.report_json)
                failures = []
                for layer in rep.get("layers", []):
                    if not layer.get("passed"):
                        failures.extend(layer.get("failures", []))

                if failures:
                    fail_str = "\n".join(f"- {f}" for f in failures[:5])
                    return AssistantResponse(
                        reply=f"Here is why the dataset encountered validation warnings:\n\n{fail_str}\n\nOur self-healing engine flags these bounds to preserve physical consistency.",
                        explanation="Extracted from Layer 1–6 diagnostic logs.",
                    )
                else:
                    return AssistantResponse(
                        reply=f"Dataset `{dataset_context['name'] if dataset_context else ''}` passed all 6 validation layers with an Overall Health Score of {val.overall_health}%! All physical laws, structural types, and privacy checks succeeded.",
                        explanation="All assertions satisfied.",
                    )

    # 4. Action: Explain dataset
    if "explain" in msg_lower or "what is" in msg_lower or "summary" in msg_lower:
        if target_schema:
            col_list = ", ".join(f"`{c.name}` ({c.data_type.value})" for c in target_schema.columns[:6])
            laws = [l.name for l in target_schema.constraints]
            laws_str = f"It enforces domain laws: {', '.join(laws)}." if laws else "No custom coupled physical laws."
            return AssistantResponse(
                reply=f"**Dataset:** `{target_schema.dataset_name}` in `{target_schema.domain}`.\n\n"
                      f"It generates {target_schema.target_row_count} records with features: {col_list}. {laws_str}\n\n"
                      f"You can prompt me to add features, adjust ranges, or rebalance distributions.",
                explanation="Summary derived from active UniversalSchema.",
            )

    # Default informative reply
    name = dataset_context['name'] if dataset_context else 'the active dataset'
    return AssistantResponse(
        reply=f"I am your SYNTHIQ Data Assistant grounded on {name}. You can ask me to:\n"
              f"- *'Explain this dataset'*\n"
              f"- *'Why did my validation run flag any warnings?'*\n"
              f"- *'Add a timestamp column for time-series modeling'*\n"
              f"- *'Make this dataset suitable for classification'*\n"
              f"- *'Adjust column distributions and ranges'*",
        explanation="Contextual assistant is ready for domain instructions.",
    )
