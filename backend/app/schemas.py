"""Pydantic API request and response models for SYNTHIQ."""
from __future__ import annotations

from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field

from app.core.types import (
    ColumnSpec,
    DatasetCategory,
    DomainIntelligence,
    GenerationMode,
    QualityScores,
    UniversalSchema,
)


class UnderstandRequest(BaseModel):
    prompt: str
    api_key: Optional[str] = None


class PlanSchemaRequest(BaseModel):
    domain: str
    subdomain: Optional[str] = None
    category_id: Optional[str] = None
    prompt: Optional[str] = None
    target_rows: int = 100
    generation_mode: GenerationMode = GenerationMode.GUIDED
    seed: Optional[int] = 42
    api_key: Optional[str] = None


class GenerateRequest(BaseModel):
    schema_spec: UniversalSchema
    target_rows: Optional[int] = None
    seed: Optional[int] = None
    generation_mode: Optional[str] = "guided"


class DatasetResponse(BaseModel):
    id: str
    name: str
    domain: str
    subdomain: Optional[str]
    description: Optional[str]
    record_count: int
    column_count: int
    created_at: str
    generation_mode: str
    seed: Optional[int]
    quality_score: Optional[float] = 100.0


class DatasetDetailResponse(DatasetResponse):
    schema_spec: Dict[str, Any]
    records: List[Dict[str, Any]]
    latest_validation_report: Optional[Dict[str, Any]] = None


class CompareRequest(BaseModel):
    dataset_id_a: str
    dataset_id_b: str


class AssistantRequest(BaseModel):
    dataset_id: Optional[str] = None
    message: str
    current_schema: Optional[UniversalSchema] = None


class AssistantResponse(BaseModel):
    reply: str
    suggested_action: Optional[str] = None  # e.g., "apply_schema_patch"
    modified_schema: Optional[UniversalSchema] = None
    explanation: Optional[str] = None


class OverviewMetrics(BaseModel):
    total_datasets: int
    total_records: int
    successful_validations: int
    failed_validations: int
    overall_health_avg: float
    domain_distribution: Dict[str, int]
    recent_activity: List[Dict[str, Any]]
    generation_history: List[Dict[str, Any]]
