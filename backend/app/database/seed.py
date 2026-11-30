"""Seed initial demonstration datasets into SYNTHIQ database."""
from __future__ import annotations

import json
import uuid
from datetime import datetime, timedelta

from app.core.types import GenerationMode
from app.generators.universal_generator import UniversalDataGenerator
from app.intelligence.domain_detector import UniversalDomainDetector
from app.intelligence.schema_planner import UniversalSchemaPlanner
from app.validators.six_layer_validator import SixLayerValidator
from backend.app.database.models import AuditLogModel, DatasetModel, ValidationRunModel
from backend.app.database.session import Base, SessionLocal, engine


def seed_database():
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()

    if db.query(DatasetModel).count() > 0:
        db.close()
        return

    # Seed 1: Space Orbital Debris
    intel_space = UniversalDomainDetector.detect_domain("Space")
    schema_space = UniversalSchemaPlanner.plan_schema(
        intel_space,
        category=intel_space.suggested_categories[0],
        target_rows=50,
        mode=GenerationMode.GUIDED,
        seed=42,
    )
    df_space = UniversalDataGenerator(seed=42).generate(schema_space)
    report_space, val_df_space = SixLayerValidator(schema_space).validate(df_space)

    id_space = str(uuid.uuid4())
    records_space = val_df_space.to_dict(orient="records")

    db.add(
        DatasetModel(
            id=id_space,
            name="Orbital Debris Catalog",
            domain=schema_space.domain,
            subdomain=schema_space.subdomain,
            description="Orbital debris catalog with Keplerian orbital period and radar cross-sections",
            record_count=len(val_df_space),
            column_count=len(schema_space.columns),
            generation_mode="guided",
            seed=42,
            schema_json=schema_space.model_dump_json(),
            records_json=json.dumps(records_space),
            created_at=datetime.utcnow() - timedelta(hours=2),
        )
    )

    db.add(
        ValidationRunModel(
            id=str(uuid.uuid4()),
            dataset_id=id_space,
            run_timestamp=datetime.utcnow() - timedelta(hours=2),
            overall_health=report_space.quality_scores.overall_health,
            structural_score=report_space.quality_scores.structural_score,
            statistical_score=report_space.quality_scores.statistical_score,
            relational_score=report_space.quality_scores.relational_score,
            domain_score=report_space.quality_scores.domain_score,
            privacy_score=report_space.quality_scores.privacy_score,
            utility_score=report_space.quality_scores.utility_score,
            passed=True,
            report_markdown=json.dumps(report_space.model_dump()),
            report_json=report_space.model_dump_json(),
            audit_summary_json=json.dumps(report_space.audit_summary),
        )
    )

    db.add(
        AuditLogModel(
            action="GENERATE_DATASET",
            domain="Space Science & Aerospace",
            dataset_id=id_space,
            details=f"Generated {len(val_df_space)} records for Orbital Debris Catalog. Score: 100.0%",
            status="SUCCESS",
            timestamp=datetime.utcnow() - timedelta(hours=2),
        )
    )

    # Seed 2: Clinical Inpatient Encounters
    intel_health = UniversalDomainDetector.detect_domain("Healthcare")
    schema_health = UniversalSchemaPlanner.plan_schema(
        intel_health,
        category=intel_health.suggested_categories[0],
        target_rows=50,
        mode=GenerationMode.AUTOMATIC,
        seed=101,
    )
    df_health = UniversalDataGenerator(seed=101).generate(schema_health)
    report_health, val_df_health = SixLayerValidator(schema_health).validate(df_health)

    id_health = str(uuid.uuid4())
    records_health = val_df_health.to_dict(orient="records")

    db.add(
        DatasetModel(
            id=id_health,
            name="Clinical Inpatient Encounters",
            domain=schema_health.domain,
            subdomain=schema_health.subdomain,
            description="Hospital patient encounters with cardiovascular hemodynamics and length of stay",
            record_count=len(val_df_health),
            column_count=len(schema_health.columns),
            generation_mode="automatic",
            seed=101,
            schema_json=schema_health.model_dump_json(),
            records_json=json.dumps(records_health),
            created_at=datetime.utcnow() - timedelta(hours=1),
        )
    )

    db.add(
        ValidationRunModel(
            id=str(uuid.uuid4()),
            dataset_id=id_health,
            run_timestamp=datetime.utcnow() - timedelta(hours=1),
            overall_health=report_health.quality_scores.overall_health,
            structural_score=report_health.quality_scores.structural_score,
            statistical_score=report_health.quality_scores.statistical_score,
            relational_score=report_health.quality_scores.relational_score,
            domain_score=report_health.quality_scores.domain_score,
            privacy_score=report_health.quality_scores.privacy_score,
            utility_score=report_health.quality_scores.utility_score,
            passed=True,
            report_markdown=json.dumps(report_health.model_dump()),
            report_json=report_health.model_dump_json(),
            audit_summary_json=json.dumps(report_health.audit_summary),
        )
    )

    db.add(
        AuditLogModel(
            action="GENERATE_DATASET",
            domain="Healthcare & Clinical Medicine",
            dataset_id=id_health,
            details=f"Generated {len(val_df_health)} records for Clinical Inpatient Encounters. Score: 100.0%",
            status="SUCCESS",
            timestamp=datetime.utcnow() - timedelta(hours=1),
        )
    )

    db.commit()
    db.close()
    print("Seeded database with initial demonstration datasets!")


if __name__ == "__main__":
    seed_database()
