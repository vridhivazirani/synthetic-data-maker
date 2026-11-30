"""API routes for reference-based synthetic generation, 6-layer research validation, and feedback loop."""
from __future__ import annotations

import json
import uuid
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from backend.app.database.models import AuditLogModel, DatasetModel, ValidationRunModel
from backend.app.database.session import get_db
from backend.app.feedback.improvement_loop import GenerationImprovementLoop
from backend.app.generators.reference_generator import ReferenceBasedGenerator
from backend.app.validators.independent_validator import IndependentValidator

router = APIRouter(tags=["independent_validation"])


# Request Schemas
class ReferenceGenerateRequest(BaseModel):
    reference_dataset_id: str = Field(..., description="ID of source ground truth dataset")
    target_rows: int = Field(1000, ge=1, le=100000, description="Desired row count")
    method: str = Field("gaussian_copula", description="Generation method: gaussian_copula or bootstrap")
    enforce_physics: bool = Field(True, description="Strictly enforce physical and celestial mechanics invariants")
    dataset_name: Optional[str] = Field(None, description="Custom name for generated dataset")
    domain: Optional[str] = Field(None, description="Target domain, e.g. orbital_debris")
    target_col: Optional[str] = Field(None, description="Optional target variable for ML utility benchmark")


class IndependentValidateRequest(BaseModel):
    synthetic_dataset_id: str = Field(..., description="ID of synthetic dataset to validate")
    reference_dataset_id: Optional[str] = Field(None, description="ID of reference dataset for comparative evaluation")
    domain: Optional[str] = Field(None, description="Domain identifier, e.g. orbital_debris")
    target_col: Optional[str] = Field(None, description="Target column for ML utility evaluation")


class FeedbackImproveRequest(BaseModel):
    reference_dataset_id: str = Field(..., description="ID of source ground truth dataset")
    target_rows: int = Field(1000, ge=1, le=50000, description="Desired row count")
    domain: Optional[str] = Field("orbital_debris", description="Target domain")
    target_col: Optional[str] = Field(None, description="Target variable")
    max_iterations: int = Field(3, ge=1, le=5, description="Maximum improvement feedback iterations")
    dataset_name: Optional[str] = Field(None, description="Custom name for optimized dataset")


@router.post("/api/generation/reference-generate")
def reference_generate(req: ReferenceGenerateRequest, db: Session = Depends(get_db)):
    """Generate synthetic dataset conditioned on empirical ground truth and validate across 6 research layers."""
    ref_model = db.query(DatasetModel).filter(DatasetModel.id == req.reference_dataset_id).first()
    if not ref_model:
        raise HTTPException(status_code=404, detail=f"Reference dataset '{req.reference_dataset_id}' not found.")

    import pandas as pd
    ref_records = json.loads(ref_model.records_json)
    if not ref_records:
        raise HTTPException(status_code=400, detail="Reference dataset has no records.")

    ref_df = pd.DataFrame(ref_records)
    domain = req.domain or ref_model.domain or "General"

    # 1. Synthesize Data
    generator = ReferenceBasedGenerator(seed=42)
    synth_df = generator.generate_from_reference(
        reference_df=ref_df,
        target_rows=req.target_rows,
        method=req.method,
        enforce_physics=req.enforce_physics,
    )

    # 2. Run Independent 6-Layer Validation
    validator = IndependentValidator(random_state=42)
    val_report = validator.validate(
        synthetic_df=synth_df,
        reference_df=ref_df,
        domain=domain,
        target_col=req.target_col,
    )

    # 3. Persist Synthetic Dataset
    new_id = str(uuid.uuid4())
    synth_name = req.dataset_name or f"Synthetic {ref_model.name} ({req.target_rows} rows)"
    synth_records = synth_df.to_dict(orient="records")

    # Generate synthetic schema spec
    schema_spec = {
        "dataset_name": synth_name,
        "domain": domain,
        "subdomain": ref_model.subdomain or "reference_copula",
        "target_row_count": len(synth_df),
        "columns": [{"name": c, "data_type": str(synth_df[c].dtype)} for c in synth_df.columns],
    }

    db_synth = DatasetModel(
        id=new_id,
        name=synth_name,
        domain=domain,
        subdomain=ref_model.subdomain,
        description=f"Empirically fitted synthetic dataset ({req.method}) with 6-layer research grade validation.",
        record_count=len(synth_df),
        column_count=len(synth_df.columns),
        generation_mode="reference_copula",
        seed=42,
        schema_json=json.dumps(schema_spec),
        records_json=json.dumps(synth_records),
        created_at=datetime.now(timezone.utc),
    )
    db.add(db_synth)

    # 4. Store Validation Record
    val_id = str(uuid.uuid4())
    db_val = ValidationRunModel(
        id=val_id,
        dataset_id=new_id,
        run_timestamp=datetime.now(timezone.utc),
        overall_health=val_report["overall_score"],
        structural_score=val_report["layer1_structural"]["score"],
        statistical_score=val_report["layer2_statistical"]["score"],
        relational_score=val_report["layer3_relationships"]["score"],
        domain_score=val_report["layer4_domain_physics"]["score"],
        privacy_score=val_report["layer5_privacy"]["score"],
        utility_score=val_report["layer6_ml_utility"]["score"],
        passed=val_report["status"] == "PASSED",
        report_json=json.dumps(val_report),
    )
    db.add(db_val)

    # 5. Audit Log
    db.add(AuditLogModel(
        action="REFERENCE_GENERATE",
        domain=domain,
        dataset_id=new_id,
        details=f"Generated {len(synth_df)} rows via {req.method} with score {val_report['overall_score']} ({val_report['grade']})",
        status="SUCCESS",
    ))
    db.commit()

    return {
        "status": "success",
        "dataset_id": new_id,
        "name": synth_name,
        "record_count": len(synth_df),
        "column_count": len(synth_df.columns),
        "validation_report": val_report,
        "preview_records": synth_records[:10],
    }


@router.post("/api/validation/independent-validate")
def independent_validate(req: IndependentValidateRequest, db: Session = Depends(get_db)):
    """Execute 6-layer independent research validation on any stored synthetic dataset."""
    synth_model = db.query(DatasetModel).filter(DatasetModel.id == req.synthetic_dataset_id).first()
    if not synth_model:
        raise HTTPException(status_code=404, detail="Synthetic dataset not found.")

    import pandas as pd
    synth_df = pd.DataFrame(json.loads(synth_model.records_json))

    ref_df = None
    if req.reference_dataset_id:
        ref_model = db.query(DatasetModel).filter(DatasetModel.id == req.reference_dataset_id).first()
        if ref_model:
            ref_df = pd.DataFrame(json.loads(ref_model.records_json))

    domain = req.domain or synth_model.domain
    validator = IndependentValidator(random_state=42)
    val_report = validator.validate(
        synthetic_df=synth_df,
        reference_df=ref_df,
        domain=domain,
        target_col=req.target_col,
    )

    return {
        "dataset_id": req.synthetic_dataset_id,
        "dataset_name": synth_model.name,
        "validation_report": val_report,
    }


@router.post("/api/feedback/improve")
def feedback_improve(req: FeedbackImproveRequest, db: Session = Depends(get_db)):
    """Run autonomous generation-validation feedback improvement loop."""
    ref_model = db.query(DatasetModel).filter(DatasetModel.id == req.reference_dataset_id).first()
    if not ref_model:
        raise HTTPException(status_code=404, detail="Reference dataset not found.")

    import pandas as pd
    ref_records = json.loads(ref_model.records_json)
    ref_df = pd.DataFrame(ref_records)

    loop = GenerationImprovementLoop(random_state=42)
    result = loop.run_optimization_loop(
        reference_df=ref_df,
        target_rows=req.target_rows,
        domain=req.domain or ref_model.domain,
        target_col=req.target_col,
        max_iterations=req.max_iterations,
    )

    best_df = result["best_dataframe"]
    best_val = result["best_validation"]

    # Persist the optimized synthetic dataset
    new_id = str(uuid.uuid4())
    name = req.dataset_name or f"Optimized {ref_model.name} (Loop {result['total_iterations']} iters)"
    synth_records = best_df.to_dict(orient="records")

    schema_spec = {
        "dataset_name": name,
        "domain": req.domain or ref_model.domain,
        "target_row_count": len(best_df),
        "columns": [{"name": c, "data_type": str(best_df[c].dtype)} for c in best_df.columns],
    }

    db_synth = DatasetModel(
        id=new_id,
        name=name,
        domain=req.domain or ref_model.domain,
        subdomain="feedback_optimized",
        description=f"Self-healed & feedback-optimized synthetic dataset ({result['total_iterations']} iterations, quality gain +{result['quality_gain']}).",
        record_count=len(best_df),
        column_count=len(best_df.columns),
        generation_mode="feedback_optimized",
        seed=42,
        schema_json=json.dumps(schema_spec),
        records_json=json.dumps(synth_records),
        created_at=datetime.now(timezone.utc),
    )
    db.add(db_synth)

    # Store validation run
    db_val = ValidationRunModel(
        id=str(uuid.uuid4()),
        dataset_id=new_id,
        run_timestamp=datetime.now(timezone.utc),
        overall_health=best_val["overall_score"],
        structural_score=best_val["layer1_structural"]["score"],
        statistical_score=best_val["layer2_statistical"]["score"],
        relational_score=best_val["layer3_relationships"]["score"],
        domain_score=best_val["layer4_domain_physics"]["score"],
        privacy_score=best_val["layer5_privacy"]["score"],
        utility_score=best_val["layer6_ml_utility"]["score"],
        passed=best_val["status"] == "PASSED",
        report_json=json.dumps(best_val),
    )
    db.add(db_val)

    db.add(AuditLogModel(
        action="FEEDBACK_IMPROVEMENT_LOOP",
        domain=req.domain or ref_model.domain,
        dataset_id=new_id,
        details=f"Completed {result['total_iterations']} iterations. Score: {result['initial_score']} -> {result['best_score']} ({result['convergence_status']})",
        status="SUCCESS",
    ))
    db.commit()

    return {
        "status": "success",
        "dataset_id": new_id,
        "name": name,
        "convergence_status": result["convergence_status"],
        "total_iterations": result["total_iterations"],
        "initial_score": result["initial_score"],
        "best_score": result["best_score"],
        "quality_gain": result["quality_gain"],
        "final_grade": result["final_grade"],
        "iteration_history": result["iteration_history"],
        "best_validation": best_val,
        "preview_records": synth_records[:10],
    }
