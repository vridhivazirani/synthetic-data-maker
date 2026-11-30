"""Validation engine with dynamic Pydantic models, self-healing repair loop, and diagnostics."""
from __future__ import annotations

import re
from typing import Any, Dict, List, Tuple, Type
from pydantic import BaseModel, ValidationError

from app.generator import SyntheticDataGenerator
from app.models import (
    DatasetSchema,
    FieldDefinition,
    RowValidationResult,
    ValidationSummary,
)
from app.schema_builder import build_dynamic_model


class DataValidator:
    """Validates synthetic rows, repairs invalid records, and produces validation reports."""

    def __init__(self, schema: DatasetSchema):
        self.schema = schema
        self.dynamic_model: Type[BaseModel] = build_dynamic_model(schema)
        self.generator = SyntheticDataGenerator()

    def validate_and_repair(
        self,
        raw_rows: List[Dict[str, Any]],
        max_repair_attempts: int = 3,
    ) -> Tuple[List[Dict[str, Any]], List[RowValidationResult], ValidationSummary]:
        """
        Validate all rows against the dynamic Pydantic model.
        Attempt self-healing on any invalid row up to max_repair_attempts.
        """
        validated_rows: List[Dict[str, Any]] = []
        row_results: List[RowValidationResult] = []

        field_error_counts: Dict[str, int] = {}
        rule_error_counts: Dict[str, int] = {}
        sample_errors: List[Dict[str, Any]] = []

        total_rows = len(raw_rows)
        repaired_rows_count = 0
        valid_rows_count = 0

        field_map: Dict[str, FieldDefinition] = {f.name: f for f in self.schema.fields}

        for idx, row_data in enumerate(raw_rows):
            current_data = dict(row_data)
            is_valid = False
            errors: List[str] = []
            repair_attempts = 0
            was_repaired = False

            # Initial validation
            is_valid, errors = self._validate_single_row(current_data)

            # Self-healing loop if invalid
            if not is_valid:
                while repair_attempts < max_repair_attempts and not is_valid:
                    repair_attempts += 1
                    # Extract problematic fields from errors
                    failing_fields = self._identify_failing_fields(errors)
                    # Regenerate failing fields
                    for fname in failing_fields:
                        if fname in field_map:
                            current_data[fname] = self.generator.generate_single_field(
                                field_map[fname], current_data
                            )
                    # Re-harmonize cross fields
                    self.generator._harmonize_cross_fields(current_data, self.schema)
                    # Re-test
                    is_valid, errors = self._validate_single_row(current_data)
                    if is_valid:
                        was_repaired = True
                        repaired_rows_count += 1
                        break

            if is_valid:
                valid_rows_count += 1
                validated_rows.append(current_data)
            else:
                # Track field-level errors for diagnostics
                for err in errors:
                    err_lower = err.lower()
                    tracked = False
                    for fname in field_map:
                        if fname in err_lower:
                            field_error_counts[fname] = field_error_counts.get(fname, 0) + 1
                            tracked = True
                    if not tracked:
                        rule_error_counts[err] = rule_error_counts.get(err, 0) + 1

                if len(sample_errors) < 10:
                    sample_errors.append(
                        {
                            "row_index": idx,
                            "data": current_data,
                            "errors": errors,
                        }
                    )
                # Keep row in output but flagged
                validated_rows.append(current_data)

            row_results.append(
                RowValidationResult(
                    row_index=idx,
                    is_valid=is_valid,
                    data=current_data,
                    errors=errors,
                    was_repaired=was_repaired,
                    repair_attempts=repair_attempts,
                )
            )

        invalid_rows_count = total_rows - valid_rows_count
        pass_rate = (valid_rows_count / total_rows * 100.0) if total_rows > 0 else 0.0

        summary = ValidationSummary(
            total_rows=total_rows,
            valid_rows=valid_rows_count,
            invalid_rows=invalid_rows_count,
            repaired_rows=repaired_rows_count,
            pass_rate=round(pass_rate, 2),
            field_error_counts=field_error_counts,
            rule_error_counts=rule_error_counts,
            sample_errors=sample_errors,
        )

        return validated_rows, row_results, summary

    def _validate_single_row(self, data: Dict[str, Any]) -> Tuple[bool, List[str]]:
        """Validate a single row dictionary against the Pydantic model."""
        try:
            self.dynamic_model(**data)
            return True, []
        except ValidationError as e:
            error_msgs = []
            for err in e.errors():
                loc = ".".join(str(x) for x in err.get("loc", []))
                msg = err.get("msg", "Validation failed")
                if loc and loc != "__root__":
                    error_msgs.append(f"[{loc}] {msg}")
                else:
                    error_msgs.append(msg)
            return False, error_msgs

    def _identify_failing_fields(self, errors: List[str]) -> List[str]:
        """Extract field names associated with errors."""
        failing = set()
        for err in errors:
            # Match [fieldname] pattern
            match = re.search(r"\[([\w_]+)\]", err)
            if match:
                failing.add(match.group(1))
            else:
                # Check if any schema field name is directly mentioned
                for f in self.schema.fields:
                    if f.name in err:
                        failing.add(f.name)
        return list(failing)