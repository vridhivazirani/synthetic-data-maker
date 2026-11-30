"""Natural language prompt parser: Heuristic NLP engine + LLM fallback."""
from __future__ import annotations

import json
import os
import re
from typing import Any, Dict, List, Optional, Tuple

import requests

from app.models import (
    CrossFieldRule,
    DatasetSchema,
    FieldConstraint,
    FieldDefinition,
    FieldType,
)
from app.presets import PRESETS


def extract_row_count(prompt: str, default: int = 50) -> int:
    """Extract requested number of rows from prompt, e.g. '100 rows', '50 patients', '100 e-commerce orders'."""
    leading_match = re.search(r"^\s*(\d+)\b", prompt)
    if leading_match:
        return max(1, min(int(leading_match.group(1)), 5000))

    patterns = [
        r"(?:make|generate|create)\s*(\d+)",
        r"(\d+)\s*(?:[\w\-]+\s+){0,3}(?:rows?|records?|samples?|entries?|items?|data points?|users?|orders?|patients?|transactions?|missions?)",
        r"\b(\d+)\s*(?:rows?|records?|samples?|entries?|items?)",
    ]
    for pattern in patterns:
        match = re.search(pattern, prompt, re.IGNORECASE)
        if match:
            count = int(match.group(1))
            return max(1, min(count, 5000))
    return default


def parse_prompt_heuristic(prompt: str) -> DatasetSchema:
    """
    Intelligent rule-based parser that converts natural language into a structured DatasetSchema
    without requiring any external API keys.
    """
    row_count = extract_row_count(prompt, default=50)
    prompt_lower = prompt.lower().strip()

    # If user explicitly provides custom fields using 'with', 'having', 'fields:', or 'columns:'
    has_explicit_fields = bool(re.search(r"(?:with|having|including|containing|fields?:|columns?:)\s*[\w_]", prompt, re.IGNORECASE))

    # If no explicit columns are defined, or prompt matches domain keywords, map to rich domain presets:
    if not has_explicit_fields:
        # 1. Space & Astronomy
        if any(k in prompt_lower for k in [
            "space", "satellite", "astronomy", "nasa", "cosmos", "orbit",
            "rocket", "mars", "moon", "galaxy", "telescope", "interplanetary", "astronaut", "spacecraft"
        ]):
            base = PRESETS["Space Missions"].model_copy(deep=True)
            base.target_row_count = row_count
            return base

        # 2. Real Estate
        if any(k in prompt_lower for k in ["real estate", "property", "properties", "housing", "apartment", "realtor", "home listing"]):
            base = PRESETS["Real Estate Properties"].model_copy(deep=True)
            base.target_row_count = row_count
            return base

        # 3. E-Commerce
        if any(k in prompt_lower for k in ["ecommerce", "e-commerce", "online order", "shopping", "cart", "purchase order", "store"]):
            base = PRESETS["E-Commerce Orders"].model_copy(deep=True)
            base.target_row_count = row_count
            return base

        # 4. Healthcare
        if any(k in prompt_lower for k in ["patient", "hospital", "healthcare", "clinical", "medical", "doctor", "health"]):
            base = PRESETS["Healthcare Patient Records"].model_copy(deep=True)
            base.target_row_count = row_count
            return base

        # 5. SaaS
        if any(k in prompt_lower for k in ["saas", "subscription", "mrr", "churn", "seat", "software as a service"]):
            base = PRESETS["SaaS Subscriptions & Users"].model_copy(deep=True)
            base.target_row_count = row_count
            return base

        # 6. Fraud & Finance
        if any(k in prompt_lower for k in ["fraud", "banking", "credit card", "financial transaction", "finance"]):
            base = PRESETS["Financial Fraud Detection"].model_copy(deep=True)
            base.target_row_count = row_count
            return base

    # Check for domain keywords even if words are mixed
    if any(k in prompt_lower for k in ["space", "satellite", "nasa", "astronomy", "cosmos"]) and not has_explicit_fields:
        base = PRESETS["Space Missions"].model_copy(deep=True)
        base.target_row_count = row_count
        return base

    if any(k in prompt_lower for k in ["ecommerce", "e-commerce", "online order", "shopping", "cart", "purchase order"]):
        base = PRESETS["E-Commerce Orders"].model_copy(deep=True)
        base.target_row_count = row_count
        return base
    elif any(k in prompt_lower for k in ["patient", "hospital", "healthcare", "clinical", "medical", "doctor"]):
        base = PRESETS["Healthcare Patient Records"].model_copy(deep=True)
        base.target_row_count = row_count
        return base
    elif any(k in prompt_lower for k in ["saas", "subscription", "mrr", "churn", "seat"]):
        base = PRESETS["SaaS Subscriptions & Users"].model_copy(deep=True)
        base.target_row_count = row_count
        return base
    elif any(k in prompt_lower for k in ["fraud", "banking", "credit card", "financial transaction"]):
        base = PRESETS["Financial Fraud Detection"].model_copy(deep=True)
        base.target_row_count = row_count
        return base

    # Generic extraction from natural language when user specifies custom columns
    fields: List[FieldDefinition] = []
    dataset_name = "custom_dataset"

    for name_candidate in ["users", "customers", "employees", "products", "orders", "events", "logs", "students", "inventory", "leads", "space_missions"]:
        if name_candidate in prompt_lower:
            dataset_name = name_candidate
            break

    extracted_tokens = _extract_column_tokens(prompt)

    if not extracted_tokens:
        extracted_tokens = ["id", "name", "email", "status", "created_at"]

    for token in extracted_tokens:
        field_def = _infer_field_definition(token, prompt_lower)
        if field_def and not any(f.name == field_def.name for f in fields):
            fields.append(field_def)

    if not any("id" in f.name.lower() for f in fields):
        fields.insert(
            0,
            FieldDefinition(
                name="id",
                type=FieldType.UUID,
                description="Unique identifier",
                is_required=True,
            ),
        )

    cross_rules = _infer_cross_field_rules(fields)

    return DatasetSchema(
        dataset_name=dataset_name,
        description=f"Generated schema based on user prompt: '{prompt[:100]}'",
        target_row_count=row_count,
        fields=fields,
        cross_field_rules=cross_rules,
    )


def _extract_column_tokens(prompt: str) -> List[str]:
    """Extract candidate column names from natural language phrases respecting parentheses."""
    match = re.search(r"(?:with|having|including|containing|fields?:?|columns?:?)\s*(.+)$", prompt, re.IGNORECASE)
    text_to_scan = match.group(1) if match else prompt

    parts = []
    current = []
    in_paren = False
    for char in text_to_scan:
        if char == "(":
            in_paren = True
            current.append(char)
        elif char == ")":
            in_paren = False
            current.append(char)
        elif not in_paren and (char in [",", ";", "\n"]):
            part_str = "".join(current).strip()
            if part_str:
                parts.append(part_str)
            current = []
        else:
            current.append(char)
    if current:
        part_str = "".join(current).strip()
        if part_str:
            parts.append(part_str)

    tokens: List[str] = []
    for p in parts:
        subparts = re.split(r"\s+\band\b\s+", p) if "(" not in p else [p]
        for sp in subparts:
            sp = sp.strip()
            if not sp:
                continue
            sp = re.sub(r"^(?:a|an|the|their|its|some|validated|synthetic|data|and)\s+", "", sp, flags=re.IGNORECASE)
            tokens.append(sp)

    return [t for t in tokens if len(t) > 1][:15]


def _infer_field_definition(token: str, full_prompt: str) -> FieldDefinition:
    """Infer field type and constraints from token name and context."""
    choice_match = re.search(r"\((.*?)\)", token)
    name = re.sub(r"\(.*?\)", "", token).strip().replace(" ", "_").lower()
    name = re.sub(r"[^\w_]", "", name) or "field"

    if choice_match:
        choices = [c.strip().strip("'\"") for c in choice_match.group(1).split(",") if c.strip()]
        if choices:
            return FieldDefinition(
                name=name,
                type=FieldType.CHOICE,
                description=f"Selectable choice for {name}",
                is_required=True,
                constraints=FieldConstraint(choices=choices),
            )

    if any(k in name for k in ["email", "mail"]):
        return FieldDefinition(
            name=name,
            type=FieldType.EMAIL,
            description="Email address",
            is_required=True,
            constraints=FieldConstraint(faker_provider="email"),
        )
    if any(k in name for k in ["first_name", "last_name", "full_name", "name", "author", "customer", "patient"]):
        return FieldDefinition(
            name=name,
            type=FieldType.NAME,
            description="Person name",
            is_required=True,
            constraints=FieldConstraint(faker_provider="name"),
        )
    if any(k in name for k in ["uuid", "guid"]) or name.endswith("_id") or name == "id":
        return FieldDefinition(
            name=name,
            type=FieldType.UUID,
            description="Unique identifier",
            is_required=True,
        )
    if any(k in name for k in ["price", "amount", "total", "cost", "salary", "subtotal", "tax", "fee", "revenue", "gpa", "budget", "mass"]):
        is_gpa = "gpa" in name
        min_v = 1.0 if is_gpa else 1.0
        max_v = 4.0 if is_gpa else 5000.0
        return FieldDefinition(
            name=name,
            type=FieldType.FLOAT,
            description=f"Monetary or decimal value for {name}",
            is_required=True,
            constraints=FieldConstraint(min_value=min_v, max_value=max_v, decimal_places=2),
        )
    if any(k in name for k in ["age", "count", "quantity", "qty", "year", "score", "rating", "seats", "duration", "altitude"]):
        min_v = 18 if "age" in name else (1 if "qty" in name or "count" in name else 0)
        max_v = 85 if "age" in name else (5 if "rating" in name else 1000)
        return FieldDefinition(
            name=name,
            type=FieldType.INTEGER,
            description=f"Integer value for {name}",
            is_required=True,
            constraints=FieldConstraint(min_value=min_v, max_value=max_v),
        )
    if any(k in name for k in ["date", "dob", "birthday", "admission", "discharge", "created_at", "updated_at", "deadline", "launch"]):
        return FieldDefinition(
            name=name,
            type=FieldType.DATE,
            description=f"Date for {name}",
            is_required=True,
            constraints=FieldConstraint(date_format="%Y-%m-%d"),
        )
    if any(k in name for k in ["phone", "mobile", "cell"]):
        return FieldDefinition(
            name=name,
            type=FieldType.PHONE,
            description="Contact phone number",
            is_required=True,
            constraints=FieldConstraint(faker_provider="phone_number"),
        )
    if any(k in name for k in ["address", "city", "country", "state", "zip", "postal"]):
        return FieldDefinition(
            name=name,
            type=FieldType.ADDRESS,
            description=f"Location info for {name}",
            is_required=True,
            constraints=FieldConstraint(faker_provider="address"),
        )
    if any(k in name for k in ["status", "state", "role", "tier", "grade", "category", "priority", "agency", "orbit", "target"]):
        choices_map = {
            "status": ["active", "inactive", "pending", "completed"],
            "role": ["admin", "member", "viewer", "guest"],
            "priority": ["low", "medium", "high", "critical"],
            "tier": ["free", "pro", "enterprise"],
            "grade": ["Freshman", "Sophomore", "Junior", "Senior"],
            "agency": ["NASA", "ESA", "ISRO", "JAXA", "SpaceX"],
            "target": ["Low Earth Orbit", "Moon", "Mars", "Europa"],
        }
        matched_key = next((k for k in choices_map if k in name), "status")
        return FieldDefinition(
            name=name,
            type=FieldType.CHOICE,
            description=f"Category choice for {name}",
            is_required=True,
            constraints=FieldConstraint(choices=choices_map[matched_key]),
        )
    if any(k in name for k in ["is_", "has_", "active", "enabled", "verified", "subscribed", "crewed"]):
        return FieldDefinition(
            name=name,
            type=FieldType.BOOLEAN,
            description=f"Boolean flag for {name}",
            is_required=True,
        )

    return FieldDefinition(
        name=name,
        type=FieldType.STRING,
        description=f"Text value for {name}",
        is_required=True,
        constraints=FieldConstraint(min_length=3, max_length=50),
    )


def _infer_cross_field_rules(fields: List[FieldDefinition]) -> List[CrossFieldRule]:
    """Automatically detect logical cross-field rules based on column combinations."""
    rules: List[CrossFieldRule] = []
    field_names = [f.name for f in fields]

    if "total_amount" in field_names and "subtotal" in field_names:
        rules.append(
            CrossFieldRule(
                name="total_gte_subtotal",
                description="Total amount must be greater than or equal to subtotal",
                primary_field="total_amount",
                secondary_field="subtotal",
                operator=">=",
                error_message="Total amount must be >= subtotal.",
            )
        )
    elif "total" in field_names and "subtotal" in field_names:
        rules.append(
            CrossFieldRule(
                name="total_gte_subtotal",
                description="Total amount must be greater than or equal to subtotal",
                primary_field="total",
                secondary_field="subtotal",
                operator=">=",
                error_message="Total must be >= subtotal.",
            )
        )

    date_pairs = [
        ("discharge_date", "admission_date"),
        ("end_date", "start_date"),
        ("updated_at", "created_at"),
        ("delivery_date", "order_date"),
    ]
    for later_field, earlier_field in date_pairs:
        if later_field in field_names and earlier_field in field_names:
            rules.append(
                CrossFieldRule(
                    name=f"{later_field}_after_{earlier_field}",
                    description=f"{later_field} must be on or after {earlier_field}",
                    primary_field=later_field,
                    secondary_field=earlier_field,
                    operator=">=",
                    error_message=f"{later_field} must be >= {earlier_field}.",
                )
            )

    if "seats_purchased" in field_names and "seats_active" in field_names:
        rules.append(
            CrossFieldRule(
                name="seats_active_lte_purchased",
                description="Active seats cannot exceed purchased seats",
                primary_field="seats_purchased",
                secondary_field="seats_active",
                operator=">=",
                error_message="Active seats cannot exceed total seats purchased.",
            )
        )

    return rules


def parse_prompt_with_llm(
    prompt: str,
    api_key: Optional[str] = None,
    provider: str = "gemini",
) -> DatasetSchema:
    """
    Parse prompt into a DatasetSchema using Gemini or OpenAI compatible API.
    Falls back cleanly to the heuristic parser if the API call fails or key is missing.
    """
    key = api_key or os.environ.get("GEMINI_API_KEY") or os.environ.get("OPENAI_API_KEY")
    if not key:
        return parse_prompt_heuristic(prompt)

    try:
        if provider.lower() == "gemini" or key.startswith("AIza"):
            return _call_gemini_api(prompt, key)
        else:
            return _call_openai_api(prompt, key)
    except Exception:
        return parse_prompt_heuristic(prompt)


def _call_gemini_api(prompt: str, api_key: str) -> DatasetSchema:
    """Call Google Gemini REST API to extract DatasetSchema."""
    url = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-1.5-flash:generateContent?key={api_key}"
    system_instruction = (
        "You are an expert database architect and synthetic data engineer. "
        "Analyze the user's request and return a JSON object with: "
        "'dataset_name' (str), 'description' (str), 'target_row_count' (int), "
        "'fields': list of objects with {'name': str, 'type': str (one of string, integer, float, boolean, date, datetime, email, uuid, choice, phone, address, name), 'description': str, 'is_required': bool, 'constraints': {'min_value': float, 'max_value': float, 'choices': [str], 'regex_pattern': str, 'faker_provider': str}}, "
        "'cross_field_rules': list of objects with {'name': str, 'description': str, 'primary_field': str, 'secondary_field': str, 'operator': str ('>=', '<=', '>', '<', '=='), 'error_message': str}. "
        "Return ONLY pure valid JSON."
    )
    payload = {
        "contents": [
            {
                "parts": [
                    {"text": f"{system_instruction}\n\nUser request: {prompt}"}
                ]
            }
        ],
        "generationConfig": {
            "responseMimeType": "application/json",
            "temperature": 0.2,
        },
    }
    resp = requests.post(url, json=payload, timeout=12)
    resp.raise_for_status()
    data = resp.json()
    text = data["candidates"][0]["content"]["parts"][0]["text"]
    parsed = json.loads(text)
    return DatasetSchema(**parsed)


def _call_openai_api(prompt: str, api_key: str) -> DatasetSchema:
    """Call OpenAI compatible REST API to extract DatasetSchema."""
    url = "https://api.openai.com/v1/chat/completions"
    headers = {"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"}
    payload = {
        "model": "gpt-4o-mini",
        "response_format": {"type": "json_object"},
        "messages": [
            {
                "role": "system",
                "content": (
                    "Analyze the user request and return a DatasetSchema JSON containing "
                    "dataset_name, description, target_row_count, fields, cross_field_rules."
                ),
            },
            {"role": "user", "content": prompt},
        ],
        "temperature": 0.2,
    }
    resp = requests.post(url, headers=headers, json=payload, timeout=12)
    resp.raise_for_status()
    data = resp.json()
    text = data["choices"][0]["message"]["content"]
    parsed = json.loads(text)
    return DatasetSchema(**parsed)
