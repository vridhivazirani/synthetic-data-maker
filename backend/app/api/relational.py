"""Relational Multi-Table Generation API Router."""
from __future__ import annotations

from typing import Any, Dict, Optional
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from backend.app.generators.relational_generator import MultiTableRelationalGenerator

router = APIRouter(prefix="/api/v1/relational", tags=["Relational Multi-Table Generator"])


class RelationalGenerateRequest(BaseModel):
    domain: str = Field(default="ecommerce", description="Domain template: ecommerce, healthcare, space")
    base_size: int = Field(default=50, ge=10, le=5000, description="Base entity count")
    seed: Optional[int] = Field(default=42, description="Random seed")


@router.get("/domains")
def get_available_relational_domains():
    """Return available relational domain networks and their ERD schemas."""
    return {
        "domains": [
            {
                "id": "ecommerce",
                "name": "E-Commerce Transaction Ecosystem",
                "tables_count": 5,
                "tables": ["customers", "products", "orders", "order_items", "payments"],
                "description": "Multi-tier commercial order flow with customers, inventory items, line items, and financial transactions.",
            },
            {
                "id": "healthcare",
                "name": "Clinical Healthcare Network",
                "tables_count": 3,
                "tables": ["patients", "clinical_encounters", "lab_results"],
                "description": "Patient medical histories, hospital admission encounters, and clinical diagnostic laboratory results.",
            },
            {
                "id": "space",
                "name": "Space Mission & Telemetry Network",
                "tables_count": 3,
                "tables": ["space_missions", "spacecraft_inventory", "telemetry_downlinks"],
                "description": "Orbital space exploration missions, satellite hardware fleet, and time-synchronized orbital telemetry.",
            },
        ]
    }


@router.post("/generate")
def generate_relational_network(req: RelationalGenerateRequest):
    """Generate complete interconnected multi-table relational dataset with ERD graph."""
    try:
        gen = MultiTableRelationalGenerator(seed=req.seed)
        result = gen.generate_relational_dataset(domain_type=req.domain, base_size=req.base_size)
        return {
            "status": "success",
            "domain": req.domain,
            "ecosystem": result.get("system_name", req.domain),
            "total_tables": len(result["tables"]),
            "tables": result["tables"],
            "table_names": result.get("table_names", list(result["tables"].keys())),
            "erd": result["erd"],
            "referential_integrity": result.get("referential_integrity", {"orphan_orders": 0, "orphan_encounters": 0, "score": 100.0}),
            "referential_integrity_score": result.get("referential_integrity_score", 100.0),
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
