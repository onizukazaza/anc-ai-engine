# >> Tests — Fraud Engine (rule-based fallback)

from core.schemas.fraud import FraudRequest
from core.engines.fraud_engine import FraudEngine


def _make_request(**overrides) -> FraudRequest:  # type: ignore[no-untyped-def]
    defaults = {
        "claim_id": "CLM-001",
        "policy_id": "POL-001",
        "days_since_policy_start": 180,
        "claim_hour": 14,
        "claims_last_6_months": 0,
        "claim_amount": 15000.0,
        "estimated_repair_cost": 15000.0,
        "vehicle_age_years": 3,
        "vehicle_brand": "Toyota",
        "province": "กรุงเทพมหานคร",
        "same_location_claims": 0,
    }
    defaults.update(overrides)
    return FraudRequest(**defaults)


engine = FraudEngine()


def test_clean_claim_scores_low() -> None:
    resp = engine.predict(_make_request())
    assert resp.score < 30
    assert resp.risk_level == "low"
    assert len(resp.flags) == 0


def test_new_policy_claim_flags() -> None:
    resp = engine.predict(_make_request(days_since_policy_start=3))
    assert "claim_too_soon_after_purchase" in resp.flags
    assert resp.score >= 25


def test_late_night_claim_flags() -> None:
    resp = engine.predict(_make_request(claim_hour=2))
    assert "late_night_claim" in resp.flags


def test_frequent_claims_flags() -> None:
    resp = engine.predict(_make_request(claims_last_6_months=4))
    assert "frequent_claims" in resp.flags


def test_repair_cost_anomaly_flags() -> None:
    resp = engine.predict(_make_request(claim_amount=80000.0, estimated_repair_cost=15000.0))
    assert "repair_cost_anomaly" in resp.flags


def test_multiple_flags_high_score() -> None:
    resp = engine.predict(_make_request(
        days_since_policy_start=3,
        claim_hour=2,
        claims_last_6_months=4,
        claim_amount=80000.0,
        estimated_repair_cost=15000.0,
        same_location_claims=5,
    ))
    assert resp.risk_level == "high"
    assert resp.score >= 70
    assert len(resp.flags) >= 4


def test_score_capped_at_100() -> None:
    resp = engine.predict(_make_request(
        days_since_policy_start=1,
        claim_hour=1,
        claims_last_6_months=10,
        claim_amount=200000.0,
        estimated_repair_cost=10000.0,
        same_location_claims=10,
    ))
    assert resp.score <= 100
