"""Pydantic data models for schema definitions and validation results."""
from __future__ import annotations

from enum import Enum
from typing import Any, Dict, List, Optional, Union
from pydantic import BaseModel, Field


class FieldType(str, Enum):
    STRING = "string"
    INTEGER = "integer"
    FLOAT = "float"
    BOOLEAN = "boolean"
    DATE = "date"
    DATETIME = "datetime"
    EMAIL = "email"
    UUID = "uuid"
    CHOICE = "choice"
    PHONE = "phone"
    ADDRESS = "address"
    NAME = "name"
    URL = "url"
    TEXT = "text"


class FieldConstraint(BaseModel):
    min_value: Optional[Union[int, float]] = None
    max_value: Optional[Union[int, float]] = None
    min_length: Optional[int] = None
    max_length: Optional[int] = None
    regex_pattern: Optional[str] = None
    choices: Optional[List[str]] = None
    faker_provider: Optional[str] = None
    date_format: Optional[str] = "%Y-%m-%d"
    decimal_places: Optional[int] = 2


class FieldDefinition(BaseModel):
    name: str
    type: FieldType = FieldType.STRING
    description: str = ""
    is_required: bool = True
    constraints: FieldConstraint = Field(default_factory=FieldConstraint)


class CrossFieldRule(BaseModel):
    name: str
    description: str
    rule_type: str = "custom"  # e.g., "date_order", "sum_comparison", "custom_lambda"
    primary_field: str
    secondary_field: str
    operator: str = ">="  # '>=', '<=', '==', '>', '<', '!='
    error_message: str


class DatasetSchema(BaseModel):
    dataset_name: str = "synthetic_dataset"
    description: str = ""
    target_row_count: int = 50
    fields: List[FieldDefinition] = Field(default_factory=list)
    cross_field_rules: List[CrossFieldRule] = Field(default_factory=list)


class RowValidationResult(BaseModel):
    row_index: int
    is_valid: bool
    data: Dict[str, Any]
    errors: List[str] = Field(default_factory=list)
    was_repaired: bool = False
    repair_attempts: int = 0


class ValidationSummary(BaseModel):
    total_rows: int
    valid_rows: int
    invalid_rows: int
    repaired_rows: int
    pass_rate: float
    field_error_counts: Dict[str, int] = Field(default_factory=dict)
    rule_error_counts: Dict[str, int] = Field(default_factory=dict)
    sample_errors: List[Dict[str, Any]] = Field(default_factory=list)

