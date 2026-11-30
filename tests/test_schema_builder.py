"""Tests for dynamic Pydantic model builder and validators."""
import pytest
from pydantic import ValidationError

from app.models import (
    CrossFieldRule,
    DatasetSchema,
    FieldConstraint,
    FieldDefinition,
    FieldType,
)
from app.schema_builder import build_dynamic_model


def test_build_dynamic_model_basic():
    schema = DatasetSchema(
        dataset_name="user_test",
        fields=[
            FieldDefinition(name="user_id", type=FieldType.UUID, is_required=True),
            FieldDefinition(
                name="age",
                type=FieldType.INTEGER,
                constraints=FieldConstraint(min_value=18, max_value=65),
            ),
            FieldDefinition(name="email", type=FieldType.EMAIL),
        ],
    )
    Model = build_dynamic_model(schema)

    # Valid instance
    valid_data = {
        "user_id": "12345678-1234-5678-1234-567812345678",
        "age": 25,
        "email": "test@example.com",
    }
    instance = Model(**valid_data)
    assert instance.age == 25

    # Invalid age (below min_value)
    with pytest.raises(ValidationError):
        Model(**{**valid_data, "age": 15})

    # Invalid email
    with pytest.raises(ValidationError):
        Model(**{**valid_data, "email": "invalid-email-string"})


def test_cross_field_rule_validation():
    schema = DatasetSchema(
        dataset_name="order_test",
        fields=[
            FieldDefinition(name="subtotal", type=FieldType.FLOAT),
            FieldDefinition(name="total", type=FieldType.FLOAT),
        ],
        cross_field_rules=[
            CrossFieldRule(
                name="total_gte_subtotal",
                description="Total must be >= subtotal",
                primary_field="total",
                secondary_field="subtotal",
                operator=">=",
                error_message="Total cannot be less than subtotal",
            )
        ],
    )
    Model = build_dynamic_model(schema)

    # Valid (total >= subtotal)
    instance = Model(subtotal=100.0, total=110.0)
    assert instance.total >= instance.subtotal

    # Invalid (total < subtotal)
    with pytest.raises(ValidationError):
        Model(subtotal=100.0, total=80.0)

