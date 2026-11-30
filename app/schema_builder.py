"""Build dynamic Pydantic v2 models at runtime from DatasetSchema definitions."""
from __future__ import annotations

import re
from datetime import date, datetime
from typing import Any, Dict, List, Optional, Type
from uuid import UUID

from pydantic import (
    BaseModel,
    Field,
    create_model,
    model_validator,
)

from app.models import CrossFieldRule, DatasetSchema, FieldDefinition, FieldType


class BaseValidatedModel(BaseModel):
    """Base class for all dynamically generated models with field & cross-field validators."""

    @model_validator(mode="after")
    def validate_all_custom_rules(self) -> "BaseValidatedModel":
        field_specs: Dict[str, FieldDefinition] = getattr(self.__class__, "__field_specs__", {})
        for fname, fdef in field_specs.items():
            val = getattr(self, fname, None)
            if val is None:
                continue

            # Choice validation
            if fdef.type == FieldType.CHOICE and fdef.constraints.choices:
                if str(val) not in fdef.constraints.choices:
                    allowed = ", ".join(f"'{c}'" for c in fdef.constraints.choices)
                    raise ValueError(f"Field '{fname}' value '{val}' must be one of: [{allowed}]")

            # Email validation
            if fdef.type == FieldType.EMAIL:
                email_regex = r"^[^@\s]+@[^@\s]+\.[^@\s]+$"
                if not re.match(email_regex, str(val)):
                    raise ValueError(f"Field '{fname}' value '{val}' is not a valid email address.")

            # UUID validation
            if fdef.type == FieldType.UUID:
                try:
                    UUID(str(val))
                except Exception:
                    raise ValueError(f"Field '{fname}' value '{val}' is not a valid UUID.")

            # Date format validation
            if fdef.type == FieldType.DATE:
                try:
                    date.fromisoformat(str(val))
                except Exception:
                    raise ValueError(f"Field '{fname}' value '{val}' must be a valid ISO date YYYY-MM-DD.")

        # Cross-field rules validation
        cross_rules: List[CrossFieldRule] = getattr(self.__class__, "__cross_rules__", [])
        for rule in cross_rules:
            val_a = getattr(self, rule.primary_field, None)
            val_b = getattr(self, rule.secondary_field, None)

            if val_a is not None and val_b is not None:
                passed = _evaluate_cross_rule(val_a, val_b, rule.operator)
                if not passed:
                    raise ValueError(
                        f"Cross-field rule '{rule.name}' failed: {rule.error_message} "
                        f"({rule.primary_field}={val_a} {rule.operator} {rule.secondary_field}={val_b})"
                    )

        return self


def _python_type_for_field(field_def: FieldDefinition) -> Type[Any]:
    """Map FieldType to corresponding Python type."""
    mapping = {
        FieldType.STRING: str,
        FieldType.TEXT: str,
        FieldType.NAME: str,
        FieldType.ADDRESS: str,
        FieldType.PHONE: str,
        FieldType.URL: str,
        FieldType.INTEGER: int,
        FieldType.FLOAT: float,
        FieldType.BOOLEAN: bool,
        FieldType.DATE: str,
        FieldType.DATETIME: str,
        FieldType.EMAIL: str,
        FieldType.UUID: str,
        FieldType.CHOICE: str,
    }
    return mapping.get(field_def.type, str)


def build_dynamic_model(schema: DatasetSchema) -> Type[BaseModel]:
    """
    Construct a Pydantic v2 model dynamically from a DatasetSchema.
    Includes type hints, Field constraints, regex checks, and cross-field validators.
    """
    field_definitions: Dict[str, Any] = {}

    for f in schema.fields:
        py_type = _python_type_for_field(f)
        field_kwargs: Dict[str, Any] = {"description": f.description}

        if f.constraints.min_value is not None:
            field_kwargs["ge"] = f.constraints.min_value
        if f.constraints.max_value is not None:
            field_kwargs["le"] = f.constraints.max_value
        if f.constraints.min_length is not None:
            field_kwargs["min_length"] = f.constraints.min_length
        if f.constraints.max_length is not None:
            field_kwargs["max_length"] = f.constraints.max_length
        if f.constraints.regex_pattern:
            field_kwargs["pattern"] = f.constraints.regex_pattern

        default_val = ... if f.is_required else None
        if not f.is_required:
            py_type = Optional[py_type]

        field_definitions[f.name] = (py_type, Field(default_val, **field_kwargs))

    model_name = "".join(x.title() for x in schema.dataset_name.replace("-", "_").split("_")) or "GeneratedDataModel"
    DynamicModel = create_model(model_name, __base__=BaseValidatedModel, **field_definitions)
    DynamicModel.__field_specs__ = {f.name: f for f in schema.fields}
    DynamicModel.__cross_rules__ = list(schema.cross_field_rules)

    return DynamicModel


def _evaluate_cross_rule(val_a: Any, val_b: Any, operator: str) -> bool:
    """Helper to evaluate cross field comparisons safely."""
    try:
        if isinstance(val_a, str) and isinstance(val_b, str):
            try:
                dt_a = datetime.fromisoformat(val_a)
                dt_b = datetime.fromisoformat(val_b)
                val_a, val_b = dt_a, dt_b
            except ValueError:
                pass

        if operator == ">=":
            return val_a >= val_b
        elif operator == "<=":
            return val_a <= val_b
        elif operator == ">":
            return val_a > val_b
        elif operator == "<":
            return val_a < val_b
        elif operator == "==":
            return val_a == val_b
        elif operator == "!=":
            return val_a != val_b
    except Exception:
        return False
    return True
