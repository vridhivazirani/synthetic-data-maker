"""API routes for domain understanding and intent classification."""
from __future__ import annotations

from fastapi import APIRouter, HTTPException
from app.core.types import DomainIntelligence
from app.intelligence.domain_detector import UniversalDomainDetector
from backend.app.schemas import UnderstandRequest

router = APIRouter(prefix="/api/understand", tags=["intelligence"])


@router.post("", response_model=DomainIntelligence)
def understand_domain(req: UnderstandRequest) -> DomainIntelligence:
    """Analyze user prompt, classify domain, extract entities, and suggest categories."""
    if not req.prompt or not req.prompt.strip():
        raise HTTPException(status_code=400, detail="Prompt cannot be empty.")
    try:
        intel = UniversalDomainDetector.detect_domain(req.prompt, api_key=req.api_key)
        return intel
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Domain detection failed: {str(e)}")
