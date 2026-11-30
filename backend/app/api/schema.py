"""API routes for dynamic schema planning and constraint synthesis."""
from __future__ import annotations

from fastapi import APIRouter, HTTPException
from app.core.types import DatasetCategory, DomainIntelligence, UniversalSchema
from app.intelligence.domain_detector import UniversalDomainDetector
from app.intelligence.schema_planner import UniversalSchemaPlanner
from backend.app.schemas import PlanSchemaRequest

router = APIRouter(prefix="/api/schema", tags=["schema"])


@router.post("/plan", response_model=UniversalSchema)
def plan_schema(req: PlanSchemaRequest) -> UniversalSchema:
    """Dynamically plan columns, units, distributions, and domain constraints."""
    prompt = req.prompt or req.domain
    intel = UniversalDomainDetector.detect_domain(prompt, api_key=req.api_key)

    chosen_cat = None
    if req.category_id:
        for cat in intel.suggested_categories:
            if cat.id == req.category_id:
                chosen_cat = cat
                break

    if not chosen_cat and intel.suggested_categories:
        chosen_cat = intel.suggested_categories[0]

    schema = UniversalSchemaPlanner.plan_schema(
        intelligence=intel,
        category=chosen_cat,
        target_rows=req.target_rows,
        mode=req.generation_mode,
        seed=req.seed,
    )
    return schema
