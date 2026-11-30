"""Synthetic data generator: Faker + heuristics + cross-field coherence."""
from __future__ import annotations

import random
import re
import string
import uuid
from datetime import date, datetime, timedelta
from typing import Any, Dict, List, Optional

from faker import Faker

from app.models import DatasetSchema, FieldConstraint, FieldDefinition, FieldType


class SyntheticDataGenerator:
    """Generates synthetic rows honoring schema definitions, types, and constraints."""

    def __init__(self, seed: Optional[int] = None):
        self.fake = Faker()
        if seed is not None:
            self.set_seed(seed)

    def set_seed(self, seed: int) -> None:
        random.seed(seed)
        Faker.seed(seed)
        self.fake = Faker()

    def generate_single_field(self, field: FieldDefinition, context: Dict[str, Any]) -> Any:
        """Generate a single field value respecting its type and constraints."""
        c = field.constraints
        ftype = field.type

        if ftype == FieldType.UUID:
            return str(uuid.uuid4())

        if ftype == FieldType.CHOICE:
            if c.choices:
                return random.choice(c.choices)
            return "Option_A"

        if ftype == FieldType.NAME:
            return self.fake.name()

        if ftype == FieldType.EMAIL:
            # Generate email based on person name if available in context
            name_val = context.get("customer_name") or context.get("name") or context.get("full_name")
            if name_val and isinstance(name_val, str):
                cleaned_name = re.sub(r"[^\w]", "", name_val.lower().replace(" ", "."))
                domain = random.choice(["example.com", "mail.org", "company.io", "test.net"])
                return f"{cleaned_name}_{random.randint(10, 99)}@{domain}"
            return self.fake.email()

        if ftype == FieldType.PHONE:
            return self.fake.phone_number()

        if ftype == FieldType.ADDRESS:
            return self.fake.address().replace("\n", ", ")

        if ftype == FieldType.BOOLEAN:
            return random.choice([True, False])

        if ftype == FieldType.INTEGER:
            min_v = int(c.min_value if c.min_value is not None else 0)
            max_v = int(c.max_value if c.max_value is not None else 1000)
            if min_v > max_v:
                min_v, max_v = max_v, min_v
            return random.randint(min_v, max_v)

        if ftype == FieldType.FLOAT:
            min_v = float(c.min_value if c.min_value is not None else 0.0)
            max_v = float(c.max_value if c.max_value is not None else 1000.0)
            if min_v > max_v:
                min_v, max_v = max_v, min_v
            places = c.decimal_places if c.decimal_places is not None else 2
            return round(random.uniform(min_v, max_v), places)

        if ftype == FieldType.DATE:
            # Generate date within past 2 years or future depending on context
            is_future = any(k in field.name.lower() for k in ["renewal", "discharge", "deadline", "delivery", "due"])
            today = date.today()
            if is_future:
                days_ahead = random.randint(1, 180)
                gen_date = today + timedelta(days=days_ahead)
            else:
                days_ago = random.randint(1, 730)
                gen_date = today - timedelta(days=days_ago)
            fmt = c.date_format or "%Y-%m-%d"
            return gen_date.strftime(fmt)

        if ftype == FieldType.DATETIME:
            days_ago = random.randint(1, 365)
            dt = datetime.now() - timedelta(days=days_ago, minutes=random.randint(0, 1440))
            return dt.isoformat(timespec="seconds")

        if ftype == FieldType.TEXT:
            return self.fake.sentence(nb_words=8)

        # String type
        if "mission_name" in field.name.lower():
            prefixes = [
                "Artemis", "Apollo", "Voyager", "Kepler", "Perseverance", "Curiosity",
                "Hubble", "James Webb", "Orion", "Falcon", "Starship", "Dragon",
                "Tianzhou", "Chandrayaan", "Aditya", "Sentinel", "Galileo", "Cassini",
                "New Horizons", "Polaris", "Europa Clipper", "Lucy", "Psyche",
            ]
            suffixes = [
                "I", "II", "III", "IV", "V", "Alpha", "Prime", "Observer", "Explorer",
                "Surveyor", "Prospector", "Deep Space", "Pathfinder", "Orbiter", "Lander",
            ]
            return f"{random.choice(prefixes)} {random.choice(suffixes)}"

        if c.regex_pattern:
            return self._generate_from_regex_pattern(c.regex_pattern)

        if c.faker_provider and hasattr(self.fake, c.faker_provider):
            return getattr(self.fake, c.faker_provider)()

        # Default string
        length = random.randint(c.min_length or 5, c.max_length or 15)
        return "".join(random.choices(string.ascii_letters, k=length)).capitalize()

    def _generate_from_regex_pattern(self, pattern: str) -> str:
        """Generate formatted mock string matching simple regex patterns."""
        # PAT-[0-9]{5}
        if "PAT-[0-9]{5}" in pattern:
            return f"PAT-{random.randint(10000, 99999)}"
        # ACCT-[0-9]{8}
        if "ACCT-[0-9]{8}" in pattern:
            return f"ACCT-{random.randint(10000000, 99999999)}"
        # Generic prefix pattern
        prefix_match = re.search(r"\^?([A-Za-z]+)\-?\[0-9\]\{(\d+)\}", pattern)
        if prefix_match:
            prefix = prefix_match.group(1)
            digits = int(prefix_match.group(2))
            low = 10 ** (digits - 1)
            high = (10**digits) - 1
            return f"{prefix}-{random.randint(low, high)}"
        return f"VAL-{random.randint(1000, 9999)}"

    def generate_row(self, schema: DatasetSchema) -> Dict[str, Any]:
        """Generate one coherent row adhering to field constraints and cross-field logic."""
        row: Dict[str, Any] = {}

        # First pass: generate each individual field
        for field in schema.fields:
            row[field.name] = self.generate_single_field(field, row)

        # Second pass: harmonize cross-field dependencies
        self._harmonize_cross_fields(row, schema)

        return row

    def _harmonize_cross_fields(self, row: Dict[str, Any], schema: DatasetSchema) -> None:
        """Adjust fields to satisfy cross-field rules proactively."""
        # Subtotal & Tax & Total amount
        if "subtotal" in row and "tax" in row and "total_amount" in row:
            sub = float(row["subtotal"])
            tax = round(sub * random.uniform(0.05, 0.12), 2)
            row["tax"] = tax
            row["total_amount"] = round(sub + tax, 2)
        elif "subtotal" in row and "total" in row:
            sub = float(row["subtotal"])
            row["total"] = round(sub * random.uniform(1.05, 1.25), 2)

        # Dates: admission_date and discharge_date
        if "admission_date" in row and "discharge_date" in row:
            try:
                adm = date.fromisoformat(str(row["admission_date"]))
                stay_days = random.randint(1, 14)
                row["discharge_date"] = (adm + timedelta(days=stay_days)).isoformat()
            except Exception:
                pass

        # Dates: start_date and end_date
        if "start_date" in row and "end_date" in row:
            try:
                st = date.fromisoformat(str(row["start_date"]))
                duration = random.randint(1, 60)
                row["end_date"] = (st + timedelta(days=duration)).isoformat()
            except Exception:
                pass

        # Blood pressure: systolic > diastolic
        if "systolic_bp" in row and "diastolic_bp" in row:
            dias = int(row["diastolic_bp"])
            sys_val = int(row["systolic_bp"])
            if sys_val <= dias:
                row["systolic_bp"] = dias + random.randint(25, 55)

        # Seats: seats_active <= seats_purchased
        if "seats_purchased" in row and "seats_active" in row:
            purchased = int(row["seats_purchased"])
            row["seats_active"] = random.randint(0, purchased)

    def generate_dataset(self, schema: DatasetSchema, row_count: Optional[int] = None) -> List[Dict[str, Any]]:
        """Generate full dataset of synthetic records."""
        count = row_count or schema.target_row_count or 50
        return [self.generate_row(schema) for _ in range(count)]

