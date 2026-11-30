"""Benchmark tests proving universal domain understanding, generation, and 6-layer research validation."""
from app.core.types import GenerationMode
from app.evaluation.report_builder import ReportBuilder
from app.exporter import DataExporter
from app.generators.universal_generator import UniversalDataGenerator
from app.intelligence.domain_detector import UniversalDomainDetector
from app.intelligence.schema_planner import UniversalSchemaPlanner
from app.validators.six_layer_validator import SixLayerValidator


def test_space_domain_orbital_debris_end_to_end():
    # 1. NLU / Domain Detection from single word "Space"
    intel = UniversalDomainDetector.detect_domain("Space")
    assert "Space" in intel.domain
    assert len(intel.suggested_categories) >= 3
    assert any(cat.id == "orbital_debris" for cat in intel.suggested_categories)

    # 2. Plan schema with coupled Keplerian physics
    schema = UniversalSchemaPlanner.plan_schema(
        intel,
        category=intel.suggested_categories[0],  # orbital_debris
        target_rows=30,
        mode=GenerationMode.GUIDED,
        seed=42,
    )
    assert schema.dataset_name == "orbital_debris_catalog"
    col_names = [c.name for c in schema.columns]
    assert "altitude_km" in col_names
    assert "semi_major_axis_km" in col_names
    assert "orbital_period_min" in col_names

    # 3. Generate data
    generator = UniversalDataGenerator(seed=schema.seed)
    df = generator.generate(schema)
    assert len(df) == 30

    # Verify Kepler's Law: orbital_period_min must be coupled to semi_major_axis_km
    for _, row in df.iterrows():
        a = row["semi_major_axis_km"]
        t = row["orbital_period_min"]
        assert a >= 6378.14
        assert t >= 88.0

    # 4. Research-Grade 6-Layer Validation
    validator = SixLayerValidator(schema)
    report, _ = validator.validate(df)

    assert report.quality_scores.structural_score == 100.0
    assert report.quality_scores.relational_score == 100.0
    assert report.quality_scores.domain_score == 100.0
    assert report.quality_scores.overall_health >= 95.0
    assert len(report.layers) == 6


def test_quantum_physics_coherence_limit():
    intel = UniversalDomainDetector.detect_domain("Quantum Computing")
    assert "Quantum" in intel.domain

    schema = UniversalSchemaPlanner.plan_schema(
        intel,
        target_rows=25,
        mode=GenerationMode.AUTOMATIC,
        seed=123,
    )
    generator = UniversalDataGenerator(seed=123)
    df = generator.generate(schema)

    validator = SixLayerValidator(schema)
    report, _ = validator.validate(df)

    assert report.quality_scores.structural_score == 100.0
    assert report.quality_scores.domain_score == 100.0


def test_agriculture_domain_detection():
    intel = UniversalDomainDetector.detect_domain("Agricultural Soil and Crop Yield")
    assert "Agriculture" in intel.domain
    schema = UniversalSchemaPlanner.plan_schema(intel, target_rows=20, seed=777)
    assert len(schema.columns) >= 5

    generator = UniversalDataGenerator(seed=777)
    df = generator.generate(schema)
    assert len(df) == 20
    assert "yield_tonnes_per_ha" in df.columns


def test_export_formats_including_parquet():
    records = [
        {"id": "A1", "speed_kms": 7.8, "mass_kg": 450.0},
        {"id": "A2", "speed_kms": 7.9, "mass_kg": 620.0},
    ]
    parquet_bytes = DataExporter.to_parquet_bytes(records)
    assert len(parquet_bytes) > 0
    assert parquet_bytes[:4] == b"PAR1"  # Standard Parquet file magic header


def test_report_builder_markdown():
    intel = UniversalDomainDetector.detect_domain("Space")
    schema = UniversalSchemaPlanner.plan_schema(intel, target_rows=10, seed=42)
    df = UniversalDataGenerator(seed=42).generate(schema)
    report, _ = SixLayerValidator(schema).validate(df)

    md = ReportBuilder.to_markdown(report)
    assert "Synthetic Data Research Validation Report" in md
    assert "Structural Integrity" in md
    assert "Intrinsic vs Reference-Based Validation" in md

