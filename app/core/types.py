"""Universal core types and schema specifications for the Universal Synthetic Data Platform."""
from __future__ import annotations

from enum import Enum
from typing import Any, Dict, List, Optional, Union
from pydantic import BaseModel, Field


class DataType(str, Enum):
    STRING = "string"
    INTEGER = "integer"
    FLOAT = "float"
    BOOLEAN = "boolean"
    DATE = "date"
    DATETIME = "datetime"
    UUID = "uuid"
    CATEGORICAL = "categorical"
    IDENTIFIER = "identifier"


class DistributionType(str, Enum):
    UNIFORM = "uniform"
    NORMAL = "normal"
    LOGNORMAL = "lognormal"
    EXPONENTIAL = "exponential"
    BETA = "beta"
    CATEGORICAL = "categorical"
    DETERMINISTIC = "deterministic"  # Computed via mathematical formula


class GenerationMode(str, Enum):
    AUTOMATIC = "automatic"
    GUIDED = "guided"


class ColumnSpec(BaseModel):
    name: str
    data_type: DataType = DataType.FLOAT
    description: str = ""
    unit: Optional[str] = None
    min_value: Optional[float] = None
    max_value: Optional[float] = None
    mean: Optional[float] = None
    std_dev: Optional[float] = None
    categories: Optional[List[str]] = None
    category_weights: Optional[List[float]] = None
    distribution: DistributionType = DistributionType.UNIFORM
    is_nullable: bool = False
    null_ratio: float = 0.0
    is_unique: bool = False
    formula: Optional[str] = None  # e.g. "semi_major_axis_km = altitude_km + 6371.0"
    faker_provider: Optional[str] = None
    regex_pattern: Optional[str] = None


class DomainConstraint(BaseModel):
    name: str
    description: str
    formula: str  # Python expression evaluated over row dictionary, e.g. "total >= subtotal"
    primary_column: str
    dependent_columns: List[str] = Field(default_factory=list)
    tolerance: float = 0.05
    physical_law: str = ""


class DatasetCategory(BaseModel):
    id: str
    name: str
    description: str
    target_entity: str
    suggested_columns: List[str] = Field(default_factory=list)


class DomainIntelligence(BaseModel):
    domain: str
    subdomains: List[str] = Field(default_factory=list)
    detected_intent: str = ""
    entities: List[str] = Field(default_factory=list)
    suggested_categories: List[DatasetCategory] = Field(default_factory=list)
    confidence_score: float = 0.95
    assumptions: List[str] = Field(default_factory=list)


class UniversalSchema(BaseModel):
    schema_id: str = "univ_schema_001"
    domain: str
    subdomain: str
    dataset_name: str
    description: str
    target_row_count: int = 50
    columns: List[ColumnSpec] = Field(default_factory=list)
    constraints: List[DomainConstraint] = Field(default_factory=list)
    generation_mode: GenerationMode = GenerationMode.AUTOMATIC
    seed: Optional[int] = 42


class LayerValidationResult(BaseModel):
    layer_name: str
    passed: bool
    score: float  # 0.0 to 100.0
    total_checks: int
    passed_checks: int
    failures: List[str] = Field(default_factory=list)
    diagnostics: Dict[str, Any] = Field(default_factory=dict)


class QualityScores(BaseModel):
    structural_score: float = 100.0
    statistical_score: float = 100.0
    relational_score: float = 100.0
    domain_score: float = 100.0
    privacy_score: float = 100.0
    utility_score: float = 100.0
    overall_health: float = 100.0


class ResearchValidationReport(BaseModel):
    dataset_name: str
    domain: str
    subdomain: str
    generation_timestamp: str
    record_count: int
    seed: Optional[int] = None
    generation_mode: str
    validation_type: str = "Intrinsic Validation (No reference dataset provided)"
    quality_scores: QualityScores
    layers: List[LayerValidationResult] = Field(default_factory=list)
    audit_summary: Dict[str, Any] = Field(default_factory=dict)
    statistical_moments: Dict[str, Dict[str, float]] = Field(default_factory=dict)
    reproducibility_fingerprint: str = ""

