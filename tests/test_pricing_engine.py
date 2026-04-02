# >> Tests — Pricing Engine (heuristic fallback)

from core.schemas.pricing import PricingRequest
from core.engines.pricing_engine import PricingEngine


def _make_request(**overrides) -> PricingRequest:  # type: ignore[no-untyped-def]
    defaults = {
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
    defaults.update(overrides)
    return PricingRequest(**defaults)


engine = PricingEngine()


def test_type1_premium_reasonable() -> None:
    resp = engine.predict(_make_request())
    assert 5000 < resp.predicted_premium < 50000
    assert resp.confidence_low < resp.predicted_premium < resp.confidence_high


def test_cmi_premium_cheapest() -> None:
    cmi = engine.predict(_make_request(coverage_type="cmi"))
    type1 = engine.predict(_make_request(coverage_type="type1"))
    assert cmi.predicted_premium < type1.predicted_premium


def test_young_driver_pays_more() -> None:
    young = engine.predict(_make_request(customer_age=20, driving_years=1))
    experienced = engine.predict(_make_request(customer_age=40, driving_years=20))
    assert young.predicted_premium > experienced.predicted_premium


def test_big_engine_pays_more() -> None:
    big = engine.predict(_make_request(vehicle_cc=3000))
    small = engine.predict(_make_request(vehicle_cc=800))
    assert big.predicted_premium > small.predicted_premium


def test_claims_history_increases_premium() -> None:
    clean = engine.predict(_make_request(claims_history=0))
    risky = engine.predict(_make_request(claims_history=3))
    assert risky.predicted_premium > clean.predicted_premium


def test_factors_returned() -> None:
    resp = engine.predict(_make_request())
    assert "vehicle_age" in resp.factors
    assert "engine_cc" in resp.factors
    assert "driver_age" in resp.factors


def test_premium_never_negative() -> None:
    resp = engine.predict(_make_request(vehicle_year=1990, vehicle_cc=660))
    assert resp.predicted_premium >= 500
