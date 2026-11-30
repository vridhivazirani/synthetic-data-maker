"""Scenario Simulation and What-If Stress Testing API Router."""
from __future__ import annotations

from typing import Any, Dict, List, Optional
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from backend.app.database.session import get_db
from backend.app.database.models import DatasetModel
from backend.app.scenarios.simulator import ScenarioSimulator

router = APIRouter(prefix="/api/v1/scenarios", tags=["Scenario Simulator"])


class ScenarioRule(BaseModel):
    column: str
    operation: str = Field(default="multiply", description="multiply, add, replace")
    value: float
    min_val: Optional[float] = None
    max_val: Optional[float] = None


class SimulateRequest(BaseModel):
    dataset_id: Optional[str] = None
    records: Optional[List[Dict[str, Any]]] = None
    scenario_name: str = "Stress Scenario"
    scenario_description: str = "Counterfactual perturbation test"
    rules: List[ScenarioRule]


@router.get("/presets")
def get_scenario_presets():
    """Get domain-specific counterfactual stress test presets."""
    return {"presets": ScenarioSimulator.get_available_presets()}


@router.post("/simulate")
def run_simulation(req: SimulateRequest, db: Session = Depends(get_db)):
    """Run counterfactual what-if perturbation and compute delta statistics."""
    records_to_use = req.records

    if not records_to_use and req.dataset_id:
        ds = db.query(DatasetModel).filter(DatasetModel.id == req.dataset_id).first()
        if not ds:
            raise HTTPException(status_code=404, detail="Dataset not found")
        records_to_use = ds.records

    if not records_to_use:
        raise HTTPException(status_code=400, detail="No records or valid dataset_id provided for simulation")

    rules_dicts = [r.dict() for r in req.rules]
    sim = ScenarioSimulator()
    result = sim.simulate(
        records=records_to_use,
        scenario_rules=rules_dicts,
        scenario_name=req.scenario_name,
        scenario_description=req.scenario_description,
    )
    return result
