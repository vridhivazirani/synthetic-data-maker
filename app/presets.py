"""Industry dataset presets ready for immediate generation and validation."""
from app.models import CrossFieldRule, DatasetSchema, FieldConstraint, FieldDefinition, FieldType

PRESETS = {
    "Space Missions": DatasetSchema(
        dataset_name="space_missions",
        description="Space exploration missions, orbital satellites, launch vehicles, and celestial targets",
        target_row_count=50,
        fields=[
            FieldDefinition(
                name="mission_id",
                type=FieldType.STRING,
                description="Unique mission registration identifier",
                is_required=True,
                constraints=FieldConstraint(regex_pattern=r"^MSN-[0-9]{5}$"),
            ),
            FieldDefinition(
                name="mission_name",
                type=FieldType.STRING,
                description="Official name of the space mission or satellite",
                is_required=True,
                constraints=FieldConstraint(min_length=4, max_length=50),
            ),
            FieldDefinition(
                name="space_agency",
                type=FieldType.CHOICE,
                description="Operating space agency or commercial aerospace provider",
                is_required=True,
                constraints=FieldConstraint(
                    choices=["NASA", "ESA", "ISRO", "JAXA", "SpaceX", "Rocket Lab", "Blue Origin"]
                ),
            ),
            FieldDefinition(
                name="destination_target",
                type=FieldType.CHOICE,
                description="Target celestial body or orbital regime",
                is_required=True,
                constraints=FieldConstraint(
                    choices=[
                        "Low Earth Orbit",
                        "Geostationary Orbit",
                        "Moon (Lunar Gateway)",
                        "Mars Surface",
                        "Europa (Jupiter)",
                        "Titan (Saturn)",
                        "Lagrange Point L2",
                        "Asteroid Belt",
                    ]
                ),
            ),
            FieldDefinition(
                name="orbit_altitude_km",
                type=FieldType.INTEGER,
                description="Orbital apogee altitude in kilometers",
                is_required=True,
                constraints=FieldConstraint(min_value=160, max_value=400000),
            ),
            FieldDefinition(
                name="payload_mass_kg",
                type=FieldType.FLOAT,
                description="Mass of satellite or scientific payload in kg",
                is_required=True,
                constraints=FieldConstraint(min_value=50.0, max_value=65000.0, decimal_places=1),
            ),
            FieldDefinition(
                name="launch_date",
                type=FieldType.DATE,
                description="Mission launch date",
                is_required=True,
            ),
            FieldDefinition(
                name="duration_days",
                type=FieldType.INTEGER,
                description="Planned operational duration in days",
                is_required=True,
                constraints=FieldConstraint(min_value=1, max_value=3650),
            ),
            FieldDefinition(
                name="budget_million_usd",
                type=FieldType.FLOAT,
                description="Total mission budget in millions of USD",
                is_required=True,
                constraints=FieldConstraint(min_value=10.0, max_value=5000.0, decimal_places=2),
            ),
            FieldDefinition(
                name="mission_status",
                type=FieldType.CHOICE,
                description="Current operational lifecycle status",
                is_required=True,
                constraints=FieldConstraint(
                    choices=["Active / In Orbit", "Scheduled", "Completed", "En Route", "Retired"]
                ),
            ),
            FieldDefinition(
                name="is_crewed",
                type=FieldType.BOOLEAN,
                description="Whether astronauts are on board the spacecraft",
                is_required=True,
            ),
        ],
        cross_field_rules=[
            CrossFieldRule(
                name="budget_nonzero",
                description="Mission budget must be non-zero",
                primary_field="budget_million_usd",
                secondary_field="duration_days",
                operator="!=",
                error_message="Mission budget must be defined.",
            )
        ],
    ),
    "E-Commerce Orders": DatasetSchema(
        dataset_name="ecommerce_orders",
        description="E-commerce customer orders with transaction totals, items count, and order status",
        target_row_count=50,
        fields=[
            FieldDefinition(
                name="order_id",
                type=FieldType.UUID,
                description="Unique order identifier",
                is_required=True,
            ),
            FieldDefinition(
                name="customer_name",
                type=FieldType.NAME,
                description="Customer full name",
                is_required=True,
                constraints=FieldConstraint(faker_provider="name"),
            ),
            FieldDefinition(
                name="customer_email",
                type=FieldType.EMAIL,
                description="Customer contact email",
                is_required=True,
                constraints=FieldConstraint(faker_provider="email"),
            ),
            FieldDefinition(
                name="item_count",
                type=FieldType.INTEGER,
                description="Quantity of items ordered",
                is_required=True,
                constraints=FieldConstraint(min_value=1, max_value=20),
            ),
            FieldDefinition(
                name="subtotal",
                type=FieldType.FLOAT,
                description="Order subtotal before tax and discount",
                is_required=True,
                constraints=FieldConstraint(min_value=5.0, max_value=1500.0, decimal_places=2),
            ),
            FieldDefinition(
                name="tax",
                type=FieldType.FLOAT,
                description="Applicable sales tax",
                is_required=True,
                constraints=FieldConstraint(min_value=0.0, max_value=200.0, decimal_places=2),
            ),
            FieldDefinition(
                name="total_amount",
                type=FieldType.FLOAT,
                description="Final transaction total",
                is_required=True,
                constraints=FieldConstraint(min_value=5.0, max_value=2000.0, decimal_places=2),
            ),
            FieldDefinition(
                name="payment_status",
                type=FieldType.CHOICE,
                description="Payment processing state",
                is_required=True,
                constraints=FieldConstraint(
                    choices=["paid", "pending", "failed", "refunded"]
                ),
            ),
            FieldDefinition(
                name="order_date",
                type=FieldType.DATE,
                description="Date order was placed",
                is_required=True,
                constraints=FieldConstraint(date_format="%Y-%m-%d"),
            ),
            FieldDefinition(
                name="shipping_country",
                type=FieldType.CHOICE,
                description="Destination country",
                is_required=True,
                constraints=FieldConstraint(
                    choices=["United States", "United Kingdom", "Canada", "Germany", "France", "Japan", "India"]
                ),
            ),
        ],
        cross_field_rules=[
            CrossFieldRule(
                name="total_greater_or_equal_subtotal",
                description="Total amount must be at least the subtotal amount",
                primary_field="total_amount",
                secondary_field="subtotal",
                operator=">=",
                error_message="Total amount must be greater than or equal to subtotal.",
            )
        ],
    ),
    "Healthcare Patient Records": DatasetSchema(
        dataset_name="healthcare_patients",
        description="Patient clinical visits, vital signs, diagnoses, and admission dates",
        target_row_count=50,
        fields=[
            FieldDefinition(
                name="patient_id",
                type=FieldType.STRING,
                description="Standard patient ID string",
                is_required=True,
                constraints=FieldConstraint(regex_pattern=r"^PAT-[0-9]{5}$"),
            ),
            FieldDefinition(
                name="full_name",
                type=FieldType.NAME,
                description="Patient full legal name",
                is_required=True,
                constraints=FieldConstraint(faker_provider="name"),
            ),
            FieldDefinition(
                name="age",
                type=FieldType.INTEGER,
                description="Patient age in years",
                is_required=True,
                constraints=FieldConstraint(min_value=0, max_value=110),
            ),
            FieldDefinition(
                name="blood_group",
                type=FieldType.CHOICE,
                description="ABO/Rh blood typing",
                is_required=True,
                constraints=FieldConstraint(
                    choices=["A+", "A-", "B+", "B-", "AB+", "AB-", "O+", "O-"]
                ),
            ),
            FieldDefinition(
                name="systolic_bp",
                type=FieldType.INTEGER,
                description="Systolic blood pressure (mmHg)",
                is_required=True,
                constraints=FieldConstraint(min_value=70, max_value=200),
            ),
            FieldDefinition(
                name="diastolic_bp",
                type=FieldType.INTEGER,
                description="Diastolic blood pressure (mmHg)",
                is_required=True,
                constraints=FieldConstraint(min_value=40, max_value=130),
            ),
            FieldDefinition(
                name="admission_date",
                type=FieldType.DATE,
                description="Hospital admission date",
                is_required=True,
            ),
            FieldDefinition(
                name="discharge_date",
                type=FieldType.DATE,
                description="Hospital discharge date",
                is_required=True,
            ),
            FieldDefinition(
                name="diagnosis_category",
                type=FieldType.CHOICE,
                description="Primary clinical diagnosis category",
                is_required=True,
                constraints=FieldConstraint(
                    choices=["Cardiology", "Neurology", "Orthopedics", "Respiratory", "Gastroenterology", "General"]
                ),
            ),
        ],
        cross_field_rules=[
            CrossFieldRule(
                name="systolic_greater_than_diastolic",
                description="Systolic BP must be strictly greater than diastolic BP",
                primary_field="systolic_bp",
                secondary_field="diastolic_bp",
                operator=">",
                error_message="Systolic BP must be greater than diastolic BP.",
            ),
            CrossFieldRule(
                name="discharge_after_admission",
                description="Discharge date must be on or after admission date",
                primary_field="discharge_date",
                secondary_field="admission_date",
                operator=">=",
                error_message="Discharge date must be on or after admission date.",
            ),
        ],
    ),
    "SaaS Subscriptions & Users": DatasetSchema(
        dataset_name="saas_subscriptions",
        description="SaaS user accounts, subscription tiers, MRR, and seat usage",
        target_row_count=50,
        fields=[
            FieldDefinition(
                name="company_name",
                type=FieldType.STRING,
                description="Customer organization",
                is_required=True,
                constraints=FieldConstraint(faker_provider="company"),
            ),
            FieldDefinition(
                name="contact_email",
                type=FieldType.EMAIL,
                description="Primary billing contact",
                is_required=True,
                constraints=FieldConstraint(faker_provider="company_email"),
            ),
            FieldDefinition(
                name="plan_tier",
                type=FieldType.CHOICE,
                description="Subscription tier",
                is_required=True,
                constraints=FieldConstraint(
                    choices=["Starter", "Growth", "Pro", "Enterprise"]
                ),
            ),
            FieldDefinition(
                name="seats_purchased",
                type=FieldType.INTEGER,
                description="Total seats contracted",
                is_required=True,
                constraints=FieldConstraint(min_value=1, max_value=500),
            ),
            FieldDefinition(
                name="seats_active",
                type=FieldType.INTEGER,
                description="Currently active provisioned seats",
                is_required=True,
                constraints=FieldConstraint(min_value=0, max_value=500),
            ),
            FieldDefinition(
                name="monthly_recurring_revenue",
                type=FieldType.FLOAT,
                description="Monthly bill amount in USD",
                is_required=True,
                constraints=FieldConstraint(min_value=29.0, max_value=15000.0, decimal_places=2),
            ),
            FieldDefinition(
                name="renewal_date",
                type=FieldType.DATE,
                description="Next renewal date",
                is_required=True,
            ),
            FieldDefinition(
                name="auto_renew",
                type=FieldType.BOOLEAN,
                description="Auto-renewal enabled",
                is_required=True,
            ),
        ],
        cross_field_rules=[
            CrossFieldRule(
                name="seats_active_lte_purchased",
                description="Active seats cannot exceed contracted seats",
                primary_field="seats_purchased",
                secondary_field="seats_active",
                operator=">=",
                error_message="Active seats cannot exceed total seats purchased.",
            )
        ],
    ),
    "Financial Fraud Detection": DatasetSchema(
        dataset_name="financial_transactions",
        description="Banking transactions with card details, merchant categories, amounts, and fraud labels",
        target_row_count=50,
        fields=[
            FieldDefinition(
                name="transaction_id",
                type=FieldType.UUID,
                description="Unique transaction reference",
                is_required=True,
            ),
            FieldDefinition(
                name="account_number",
                type=FieldType.STRING,
                description="Masked bank account number",
                is_required=True,
                constraints=FieldConstraint(regex_pattern=r"^ACCT-[0-9]{8}$"),
            ),
            FieldDefinition(
                name="amount",
                type=FieldType.FLOAT,
                description="Transaction amount in USD",
                is_required=True,
                constraints=FieldConstraint(min_value=0.50, max_value=25000.0, decimal_places=2),
            ),
            FieldDefinition(
                name="merchant_category",
                type=FieldType.CHOICE,
                description="MCC classification",
                is_required=True,
                constraints=FieldConstraint(
                    choices=["Grocery", "Electronics", "Travel", "Dining", "Entertainment", "Utilities", "Wire Transfer"]
                ),
            ),
            FieldDefinition(
                name="channel",
                type=FieldType.CHOICE,
                description="Payment channel",
                is_required=True,
                constraints=FieldConstraint(choices=["POS", "Online", "ATM", "Mobile_App"]),
            ),
            FieldDefinition(
                name="is_international",
                type=FieldType.BOOLEAN,
                description="Cross-border transaction indicator",
                is_required=True,
            ),
            FieldDefinition(
                name="risk_score",
                type=FieldType.FLOAT,
                description="ML anomaly risk score 0.0 to 1.0",
                is_required=True,
                constraints=FieldConstraint(min_value=0.0, max_value=1.0, decimal_places=4),
            ),
            FieldDefinition(
                name="is_flagged_fraud",
                type=FieldType.BOOLEAN,
                description="Fraud review flag",
                is_required=True,
            ),
        ],
        cross_field_rules=[],
    ),
    "Real Estate Properties": DatasetSchema(
        dataset_name="real_estate_listings",
        description="Real estate residential listings, bedroom counts, square footage, and property prices",
        target_row_count=50,
        fields=[
            FieldDefinition(
                name="property_id",
                type=FieldType.STRING,
                description="Unique property listing identifier",
                is_required=True,
                constraints=FieldConstraint(regex_pattern=r"^PROP-[0-9]{6}$"),
            ),
            FieldDefinition(
                name="property_type",
                type=FieldType.CHOICE,
                description="Architectural building type",
                is_required=True,
                constraints=FieldConstraint(
                    choices=["Single Family", "Condominium", "Townhouse", "Multi-Family", "Luxury Penthouse"]
                ),
            ),
            FieldDefinition(
                name="city",
                type=FieldType.STRING,
                description="City location",
                is_required=True,
                constraints=FieldConstraint(faker_provider="city"),
            ),
            FieldDefinition(
                name="bedrooms",
                type=FieldType.INTEGER,
                description="Number of bedrooms",
                is_required=True,
                constraints=FieldConstraint(min_value=1, max_value=8),
            ),
            FieldDefinition(
                name="bathrooms",
                type=FieldType.FLOAT,
                description="Number of bathrooms",
                is_required=True,
                constraints=FieldConstraint(min_value=1.0, max_value=6.0, decimal_places=1),
            ),
            FieldDefinition(
                name="square_feet",
                type=FieldType.INTEGER,
                description="Interior living space area in square feet",
                is_required=True,
                constraints=FieldConstraint(min_value=450, max_value=12000),
            ),
            FieldDefinition(
                name="listing_price",
                type=FieldType.FLOAT,
                description="Current asking price in USD",
                is_required=True,
                constraints=FieldConstraint(min_value=85000.0, max_value=12500000.0, decimal_places=2),
            ),
            FieldDefinition(
                name="listing_status",
                type=FieldType.CHOICE,
                description="Market availability status",
                is_required=True,
                constraints=FieldConstraint(
                    choices=["Active", "Under Contract", "Pending", "Sold"]
                ),
            ),
            FieldDefinition(
                name="has_garage",
                type=FieldType.BOOLEAN,
                description="Whether property includes a garage",
                is_required=True,
            ),
        ],
        cross_field_rules=[],
    ),
}
