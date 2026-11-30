"""Universal Domain Intelligence: Intent detection, domain taxonomy, and category suggestion."""
from __future__ import annotations

import json
import os
import re
from typing import Any, Dict, List, Optional
import requests

from app.core.types import DatasetCategory, DomainIntelligence


# Universal domain knowledge graph (for 100% offline intelligence across all primary sciences & industries)
KNOWLEDGE_GRAPH: Dict[str, Dict[str, Any]] = {
    "space": {
        "domain": "Space Science & Aerospace",
        "aliases": ["space", "satellite", "astronomy", "nasa", "orbit", "debris", "cosmos", "rocket", "planetary"],
        "subdomains": ["Orbital Mechanics", "Satellite Operations", "Planetary Science", "Space Weather", "Astronomy"],
        "entities": ["Satellite", "Orbit", "Debris", "Mission", "Celestial Body", "Telescope"],
        "categories": [
            DatasetCategory(
                id="orbital_debris",
                name="Orbital Debris Tracking",
                description="Space debris catalog tracking altitude, inclination, radar cross-section, and collision risk",
                target_entity="DebrisObject",
                suggested_columns=["object_id", "altitude_km", "inclination_deg", "eccentricity", "rcs_m2", "orbital_period_min", "decay_risk"],
            ),
            DatasetCategory(
                id="satellite_telemetry",
                name="Satellite Telemetry & Power",
                description="In-orbit satellite sensor logs tracking battery voltage, solar array output, and thermal regulation",
                target_entity="SatelliteTelemetry",
                suggested_columns=["satellite_id", "solar_flux_wm2", "battery_charge_pct", "panel_temp_c", "transmission_power_w", "bus_voltage_v"],
            ),
            DatasetCategory(
                id="space_missions",
                name="Space Missions & Planetary Exploration",
                description="Interplanetary probes, lunar landing manifests, payload specifications, and agency budgets",
                target_entity="SpaceMission",
                suggested_columns=["mission_id", "mission_name", "agency", "destination", "payload_mass_kg", "budget_million_usd", "launch_year"],
            ),
            DatasetCategory(
                id="space_weather",
                name="Space Weather & Solar Activity",
                description="Solar flare classifications, geomagnetic planetary K-index, solar wind velocity, and proton flux",
                target_entity="SpaceWeatherObservation",
                suggested_columns=["timestamp", "solar_wind_speed_kms", "geomagnetic_kp_index", "xray_flux_class", "proton_density_cm3"],
            ),
        ],
    },
    "healthcare": {
        "domain": "Healthcare & Clinical Medicine",
        "subdomains": ["Cardiology", "Inpatient Care", "Epidemiology", "Pharmacology", "Vital Signs"],
        "entities": ["Patient", "ClinicalVisit", "Encounter", "Medication", "LabTest"],
        "categories": [
            DatasetCategory(
                id="patient_encounters",
                name="Clinical Inpatient Encounters",
                description="Hospital admissions, vital signs, primary diagnosis categories, and length of stay",
                target_entity="PatientEncounter",
                suggested_columns=["patient_id", "age", "systolic_bp", "diastolic_bp", "heart_rate_bpm", "admission_date", "length_of_stay_days"],
            ),
            DatasetCategory(
                id="cardiac_monitoring",
                name="Cardiac Telemetry & Vital Signs",
                description="Intensive care cardiovascular readings, oxygen saturation, and troponin biomarkers",
                target_entity="CardiacReading",
                suggested_columns=["record_id", "hr_bpm", "spo2_pct", "systolic_bp", "troponin_ng_ml", "ecg_classification"],
            ),
            DatasetCategory(
                id="clinical_trials",
                name="Pharmaceutical Clinical Trial",
                description="Drug efficacy cohort trials, dosing levels, adverse reactions, and recovery markers",
                target_entity="TrialSubject",
                suggested_columns=["subject_id", "trial_arm", "dosage_mg", "biomarker_response", "adverse_event_grade"],
            ),
        ],
    },
    "finance": {
        "domain": "Financial Systems & Banking",
        "subdomains": ["Fraud Detection", "Credit Risk", "Algorithmic Trading", "Payment Processing"],
        "entities": ["Transaction", "Account", "Merchant", "CreditApplication", "Asset"],
        "categories": [
            DatasetCategory(
                id="fraud_detection",
                name="Financial Fraud & Risk Scoring",
                description="Credit card cardholder transactions, MCC categories, anomaly scores, and fraud flags",
                target_entity="Transaction",
                suggested_columns=["transaction_id", "account_id", "amount_usd", "merchant_category", "risk_score", "is_fraud"],
            ),
            DatasetCategory(
                id="credit_risk",
                name="Loan & Credit Risk Assessment",
                description="Borrower debt-to-income, FICO credit scores, annual income, loan amount, and default risk",
                target_entity="CreditApplication",
                suggested_columns=["applicant_id", "annual_income_usd", "credit_score", "debt_to_income_ratio", "loan_amount_usd", "approval_status"],
            ),
        ],
    },
    "agriculture": {
        "domain": "Agriculture & Agronomy",
        "aliases": ["agriculture", "agricultural", "farming", "crop", "agronomy", "soil", "harvest", "irrigation"],
        "subdomains": ["Crop Yield Modeling", "Soil Science", "Precision Irrigation", "Meteorology"],
        "entities": ["FieldPlot", "CropHarvest", "SoilSensor", "WeatherStation"],
        "categories": [
            DatasetCategory(
                id="crop_yield",
                name="Precision Crop Yield & Soil Sensors",
                description="Farm parcel soil moisture, nitrogen-phosphorus-potassium (NPK) levels, rainfall, and harvest yield",
                target_entity="CropHarvest",
                suggested_columns=["plot_id", "crop_type", "soil_ph", "moisture_pct", "nitrogen_ppm", "rainfall_mm", "yield_tonnes_per_hectare"],
            ),
            DatasetCategory(
                id="greenhouse_climate",
                name="Automated Greenhouse Microclimate",
                description="Controlled environment agriculture sensors for photosynthetically active radiation and humidity",
                target_entity="GreenhouseZone",
                suggested_columns=["zone_id", "temp_c", "relative_humidity_pct", "co2_ppm", "light_par_umol", "irrigation_liters"],
            ),
        ],
    },
    "cybersecurity": {
        "domain": "Cybersecurity & Network Defense",
        "subdomains": ["Intrusion Detection", "Threat Intelligence", "Firewall Logs", "Vulnerability Management"],
        "entities": ["NetworkFlow", "ThreatEvent", "FirewallPacket", "EndpointLog"],
        "categories": [
            DatasetCategory(
                id="network_intrusion",
                name="Network Flow Intrusion Detection",
                description="TCP/UDP packet streams, packet payload sizes, duration, protocol flags, and anomaly severity",
                target_entity="NetworkFlow",
                suggested_columns=["flow_id", "src_ip", "dst_port", "protocol", "duration_sec", "bytes_sent", "anomaly_score", "label"],
            ),
        ],
    },
    "ecommerce": {
        "domain": "E-Commerce & Digital Retail",
        "subdomains": ["Order Fulfillment", "Customer Lifetime Value", "Cart Analytics", "Inventory Logistics"],
        "entities": ["Customer", "Order", "LineItem", "WarehouseProduct"],
        "categories": [
            DatasetCategory(
                id="order_transactions",
                name="E-Commerce Order Transactions",
                description="Customer orders with item quantities, subtotal, tax calculations, discounts, and payment status",
                target_entity="Order",
                suggested_columns=["order_id", "customer_name", "items_count", "subtotal_usd", "tax_usd", "total_amount_usd", "payment_status"],
            ),
        ],
    },
    "climate": {
        "domain": "Climate & Atmospheric Science",
        "subdomains": ["Meteorology", "Carbon Accounting", "Oceanography", "Extreme Weather"],
        "entities": ["WeatherStation", "ClimateReading", "AtmosphericSample"],
        "categories": [
            DatasetCategory(
                id="weather_station",
                name="Surface Weather Station Observations",
                description="Barometric pressure, temperature, dew point, wind speed, solar irradiance, and precipitation",
                target_entity="WeatherObservation",
                suggested_columns=["station_id", "temperature_c", "barometric_pressure_hpa", "humidity_pct", "wind_speed_ms", "precipitation_mm"],
            ),
        ],
    },
    "quantum": {
        "domain": "Quantum Computing & Physics",
        "subdomains": ["Qubit Coherence", "Quantum Gate Fidelity", "Cryogenic Sensor Arrays", "Quantum Error Correction"],
        "entities": ["QuantumProcessor", "QubitState", "GateCalibration"],
        "categories": [
            DatasetCategory(
                id="qubit_calibration",
                name="Superconducting Qubit Calibration & Coherence",
                description="Qubit relaxation time T1, dephasing time T2, readout error rate, gate fidelity, and resonance frequency",
                target_entity="QubitMetrics",
                suggested_columns=["qubit_id", "t1_relaxation_us", "t2_coherence_us", "frequency_ghz", "readout_fidelity_pct", "single_qubit_gate_error"],
            ),
        ],
    },
}


class UniversalDomainDetector:
    """Universal domain classifier and category planner for any natural language prompt."""

    @classmethod
    def detect_domain(cls, prompt: str, api_key: Optional[str] = None) -> DomainIntelligence:
        prompt_clean = prompt.strip().lower()

        # If LLM key available, attempt zero-shot domain classification
        if api_key:
            try:
                return cls._llm_detect(prompt, api_key)
            except Exception:
                pass  # Clean fallback to offline intelligence graph

        # Match against rich offline domain knowledge graph
        for key, domain_info in KNOWLEDGE_GRAPH.items():
            aliases = domain_info.get("aliases", [key])
            if any(alias in prompt_clean for alias in aliases) or any(sd.lower() in prompt_clean for sd in domain_info["subdomains"]):
                return DomainIntelligence(
                    domain=domain_info["domain"],
                    subdomains=domain_info["subdomains"],
                    detected_intent=f"Generate synthetic data for {domain_info['domain']}",
                    entities=domain_info["entities"],
                    suggested_categories=domain_info["categories"],
                    confidence_score=0.98,
                    assumptions=["Domain recognized from prompt keywords", "Using domain-specific mathematical laws"],
                )

        # Dynamic heuristic synthesizer for unseen domains (e.g. "robotics", "genomics", "logistics", "astrophysics")
        clean_title = re.sub(r"[^\w\s]", "", prompt).strip().title() or "Custom Domain"
        words = clean_title.split()
        domain_name = " ".join(words[:3])

        fallback_category = DatasetCategory(
            id="general_dataset",
            name=f"{domain_name} Observations",
            description=f"Synthetic observations and measurements in the domain of {domain_name}",
            target_entity=f"{domain_name}Record",
            suggested_columns=["record_id", "category", "measurement_value", "quality_score", "timestamp", "status"],
        )

        return DomainIntelligence(
            domain=domain_name,
            subdomains=[f"{domain_name} Operations", f"{domain_name} Analytics", f"{domain_name} Research"],
            detected_intent=f"Custom domain synthesis for '{prompt}'",
            entities=[f"{domain_name}Entity", "Measurement"],
            suggested_categories=[
                fallback_category,
                DatasetCategory(
                    id="telemetry_log",
                    name=f"{domain_name} Telemetry & Metrics",
                    description=f"Quantitative time-series metrics and sensor indicators for {domain_name}",
                    target_entity="MetricLog",
                    suggested_columns=["metric_id", "value", "threshold", "deviation_pct", "is_normal"],
                ),
            ],
            confidence_score=0.88,
            assumptions=["Synthesized generic domain taxonomy based on user prompt"],
        )

    @classmethod
    def _llm_detect(cls, prompt: str, api_key: str) -> DomainIntelligence:
        """Call Gemini / OpenAI API for zero-shot domain intelligence extraction."""
        url = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-1.5-flash:generateContent?key={api_key}"
        system_prompt = (
            "Analyze the prompt and return pure JSON with: "
            "'domain' (str), 'subdomains' (list of str), 'detected_intent' (str), 'entities' (list of str), "
            "'suggested_categories' (list of objects with id, name, description, target_entity, suggested_columns), "
            "'confidence_score' (float), 'assumptions' (list of str)."
        )
        payload = {
            "contents": [{"parts": [{"text": f"{system_prompt}\n\nPrompt: {prompt}"}]}],
            "generationConfig": {"responseMimeType": "application/json", "temperature": 0.2},
        }
        resp = requests.post(url, json=payload, timeout=8)
        resp.raise_for_status()
        text = resp.json()["candidates"][0]["content"]["parts"][0]["text"]
        data = json.loads(text)
        return DomainIntelligence(**data)
