# >> Fraud Detection Schemas — request/response contracts.
# Go API sends these JSON payloads, Python returns prediction.

from pydantic import BaseModel, Field


class FraudRequest(BaseModel):
    """Input features for fraud scoring."""

    claim_id: str = Field(description="Unique claim identifier")
    policy_id: str = Field(description="Policy number")

    # >> Temporal features
    days_since_policy_start: int = Field(ge=0, description="Days between policy start and claim")
    claim_hour: int = Field(ge=0, le=23, description="Hour of day when claim was filed")
    claims_last_6_months: int = Field(ge=0, description="Number of claims in last 6 months")

    # >> Financial features
    claim_amount: float = Field(gt=0, description="Claimed repair amount (THB)")
    estimated_repair_cost: float = Field(gt=0, description="Benchmark repair cost (THB)")

    # >> Vehicle features
    vehicle_age_years: int = Field(ge=0, description="Age of vehicle in years")
    vehicle_brand: str = Field(description="Vehicle manufacturer")

    # >> Location
    province: str = Field(description="Province where incident occurred")
    same_location_claims: int = Field(ge=0, default=0, description="Claims at same location historically")

    model_config = {"json_schema_extra": {"examples": [
        {
            "claim_id": "CLM-2026-001",
            "policy_id": "POL-2026-001",
            "days_since_policy_start": 5,
            "claim_hour": 3,
            "claims_last_6_months": 2,
            "claim_amount": 85000.0,
            "estimated_repair_cost": 15000.0,
            "vehicle_age_years": 12,
            "vehicle_brand": "Toyota",
            "province": "กรุงเทพมหานคร",
            "same_location_claims": 3,
        }
    ]}}


class FraudResponse(BaseModel):
    """Fraud scoring result."""

    claim_id: str
    score: float = Field(ge=0, le=100, description="Fraud risk score (0=clean, 100=fraud)")
    risk_level: str = Field(description="low | medium | high")
    flags: list[str] = Field(default_factory=list, description="Triggered risk indicators")
    model_version: str = Field(description="Model version used for prediction")
