# >> Pricing Prediction Schemas — request/response contracts.

from pydantic import BaseModel, Field


class PricingRequest(BaseModel):
    """Input features for premium prediction."""

    # >> Vehicle info
    vehicle_brand: str = Field(description="Vehicle manufacturer")
    vehicle_model: str = Field(description="Vehicle model name")
    vehicle_year: int = Field(ge=1990, description="Manufacturing year")
    vehicle_cc: int = Field(gt=0, description="Engine displacement (cc)")
    vehicle_usage: str = Field(description="personal | commercial")

    # >> Customer info
    customer_age: int = Field(ge=18, le=100, description="Customer age")
    customer_gender: str = Field(description="male | female")
    province: str = Field(description="Customer province")
    driving_years: int = Field(ge=0, description="Years of driving experience")
    claims_history: int = Field(ge=0, default=0, description="Number of past claims")

    # >> Coverage type
    coverage_type: str = Field(description="type1 | type2 | type2plus | type3 | type3plus | cmi")

    model_config = {"json_schema_extra": {"examples": [
        {
            "vehicle_brand": "Toyota",
            "vehicle_model": "Yaris",
            "vehicle_year": 2023,
            "vehicle_cc": 1200,
            "vehicle_usage": "personal",
            "customer_age": 35,
            "customer_gender": "male",
            "province": "กรุงเทพมหานคร",
            "driving_years": 10,
            "claims_history": 0,
            "coverage_type": "type1",
        }
    ]}}


class PricingResponse(BaseModel):
    """Premium prediction result."""

    predicted_premium: float = Field(gt=0, description="Predicted annual premium (THB)")
    confidence_low: float = Field(description="Lower bound estimate (THB)")
    confidence_high: float = Field(description="Upper bound estimate (THB)")
    factors: dict[str, float] = Field(
        default_factory=dict,
        description="Feature importance — which factors affected price most",
    )
    model_version: str = Field(description="Model version used")
