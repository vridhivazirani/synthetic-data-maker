"""Universal Synthetic Data Generator: Multi-method synthesis driven by UniversalSchema."""
from __future__ import annotations

import random
import re
from datetime import date, timedelta
from typing import Any, Dict, List, Optional
import pandas as pd
from faker import Faker

from app.core.types import ColumnSpec, DataType, DistributionType, UniversalSchema
from app.generators.mathematical_solver import MathematicalSolver
from app.generators.statistical_sampler import StatisticalSampler


class UniversalDataGenerator:
    """Generates synthetic records according to the universal schema specification."""

    def __init__(self, seed: Optional[int] = 42):
        self.seed = seed
        self.sampler = StatisticalSampler(seed=seed)
        self.fake = Faker()
        if seed is not None:
            Faker.seed(seed)
            random.seed(seed)

    def generate(self, schema: UniversalSchema) -> pd.DataFrame:
        """Generate a complete synthetic dataset adhering to schema, distributions, and formulas."""
        n_rows = schema.target_row_count or 50
        data: Dict[str, List[Any]] = {col.name: [] for col in schema.columns}

        # Step 1: Pre-generate independent statistical & entity columns
        for col in schema.columns:
            if col.distribution == DistributionType.DETERMINISTIC:
                continue  # Computed in Step 2

            if col.data_type == DataType.CATEGORICAL:
                samples = self.sampler.sample_column(col, size=n_rows)
                data[col.name] = list(samples)

            elif col.data_type in [DataType.FLOAT, DataType.INTEGER]:
                samples = self.sampler.sample_column(col, size=n_rows)
                if col.data_type == DataType.INTEGER:
                    data[col.name] = [int(x) for x in samples]
                else:
                    data[col.name] = list(samples)

            elif col.data_type == DataType.BOOLEAN:
                data[col.name] = [bool(random.choice([True, False])) for _ in range(n_rows)]

            elif col.data_type == DataType.DATE:
                today = date.today()
                data[col.name] = [
                    (today - timedelta(days=random.randint(1, 1000))).isoformat()
                    for _ in range(n_rows)
                ]

            elif col.data_type == DataType.STRING:
                data[col.name] = [self._generate_string_field(col, idx) for idx in range(n_rows)]

            elif col.data_type == DataType.IDENTIFIER:
                prefix = col.name[:3].upper()
                data[col.name] = [f"{prefix}-{10000 + i}" for i in range(n_rows)]

            else:
                data[col.name] = [f"Val_{i}" for i in range(n_rows)]

        # Step 2: Compute coupled / deterministic columns row-by-row
        deterministic_cols = [c for c in schema.columns if c.distribution == DistributionType.DETERMINISTIC or c.formula]
        rows: List[Dict[str, Any]] = []

        for i in range(n_rows):
            row_dict = {col.name: data[col.name][i] for col in schema.columns if col.name in data and len(data[col.name]) > i}
            for d_col in deterministic_cols:
                if d_col.formula:
                    val = MathematicalSolver.evaluate_formula(d_col.formula, row_dict)
                    if d_col.data_type == DataType.INTEGER and val is not None:
                        val = int(val)
                    row_dict[d_col.name] = val
            rows.append(row_dict)

        df = pd.DataFrame(rows)
        return df

    def _generate_string_field(self, col: ColumnSpec, index: int) -> str:
        """Generate appropriate domain text or identifiers."""
        if col.regex_pattern:
            return self._regex_mock(col.regex_pattern, index)

        name_lower = col.name.lower()
        if "mission_name" in name_lower:
            prefixes = ["Artemis", "Apollo", "Voyager", "Kepler", "Perseverance", "Hubble", "James Webb", "Orion", "Falcon", "Starship", "Dragon", "Chandrayaan", "Polaris", "Europa Clipper"]
            suffixes = ["I", "II", "III", "IV", "V", "Alpha", "Prime", "Observer", "Explorer", "Surveyor", "Prospector", "Pathfinder"]
            return f"{random.choice(prefixes)} {random.choice(suffixes)}"

        if col.faker_provider and hasattr(self.fake, col.faker_provider):
            return getattr(self.fake, col.faker_provider)()

        if "email" in name_lower:
            return self.fake.email()
        if "name" in name_lower:
            return self.fake.name()
        if "city" in name_lower:
            return self.fake.city()

        return f"{col.name}_{index + 1}"

    def _regex_mock(self, pattern: str, index: int) -> str:
        """Mock string matching prefix patterns like DEB-00123 or ORD-100234."""
        match = re.search(r"([A-Za-z]+)\-?\[0-9\]\{(\d+)\}", pattern)
        if match:
            prefix = match.group(1)
            digits = int(match.group(2))
            num = (10 ** (digits - 1)) + (index * 7) % (10 ** digits - 10 ** (digits - 1))
            return f"{prefix}-{num}"
        return f"ID-{index + 1000}"

