# =============================================================================
# test_fraud_engine.py — ทดสอบ Fraud Detection Engine (rule-based)
# =============================================================================
#
# ทดสอบโหมด rule-based (ไม่ใช้ ONNX model)
#
# สิ่งที่ทดสอบ:
#   1. เคลมปกติ → score ต่ำ, risk = low, ไม่มี flag
#   2. แต่ละ rule ทำงานถูกต้อง (เคลมเร็ว/กลางคืน/บ่อย/ค่าซ่อมสูง)
#   3. หลาย flag พร้อมกัน → score สูง, risk = high
#   4. score ไม่เกิน 100
# =============================================================================

from modules.fraud.engine import FraudEngine
from modules.fraud.schema import FraudRequest


# ── Helper: สร้าง request ตั้งต้น (ค่า default = เคลมปกติ) ──────
def _make_request(**overrides) -> FraudRequest:  # type: ignore[no-untyped-def]
    defaults = {
        "claim_id": "CLM-001",
        "policy_id": "POL-001",
        "days_since_policy_start": 180,     # ซื้อมานานแล้ว
        "claim_hour": 14,                    # ช่วงบ่ายปกติ
        "claims_last_6_months": 0,           # ไม่เคยเคลม
        "claim_amount": 15000.0,             # ยอดเคลมปกติ
        "estimated_repair_cost": 15000.0,    # ค่าซ่อมสมเหตุสมผล
        "vehicle_age_years": 3,
        "vehicle_brand": "Toyota",
        "province": "กรุงเทพมหานคร",
        "same_location_claims": 0,           # ไม่เคยเคลมที่เดิม
    }
    defaults.update(overrides)
    return FraudRequest(**defaults)


engine = FraudEngine()


# ── Test 1: เคลมปกติ → score ต่ำ ───────────────────
def test_clean_claim_scores_low() -> None:
    """request ปกติทุกอย่าง → score < 30, risk = low, ไม่มี flag."""
    resp = engine.predict(_make_request())
    assert resp.score < 30
    assert resp.risk_level == "low"
    assert len(resp.flags) == 0


# ── Test 2-5: แต่ละ rule ทำงานถูกต้อง ──────────────
def test_new_policy_claim_flags() -> None:
    """ซื้อแล้วเคลมเร็ว (3 วัน) → flag claim_too_soon."""
    resp = engine.predict(_make_request(days_since_policy_start=3))
    assert "claim_too_soon_after_purchase" in resp.flags
    assert resp.score >= 25


def test_late_night_claim_flags() -> None:
    """เคลมตี 2 → flag late_night."""
    resp = engine.predict(_make_request(claim_hour=2))
    assert "late_night_claim" in resp.flags


def test_frequent_claims_flags() -> None:
    """เคลม 4 ครั้งใน 6 เดือน → flag frequent_claims."""
    resp = engine.predict(_make_request(claims_last_6_months=4))
    assert "frequent_claims" in resp.flags


def test_repair_cost_anomaly_flags() -> None:
    """ยอดเคลม 80k / ค่าซ่อม 15k = 5.3x → flag repair_cost_anomaly."""
    resp = engine.predict(_make_request(claim_amount=80000.0, estimated_repair_cost=15000.0))
    assert "repair_cost_anomaly" in resp.flags


# ── Test 6-7: หลาย rule + ขอบเขต ───────────────────
def test_multiple_flags_high_score() -> None:
    """ทุก rule โดนพร้อมกัน → score >= 70, risk = high."""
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
    """แม้ rule รวมเกิน 100 → score ต้องไม่เกิน 100."""
    resp = engine.predict(_make_request(
        days_since_policy_start=1,
        claim_hour=1,
        claims_last_6_months=10,
        claim_amount=200000.0,
        estimated_repair_cost=10000.0,
        same_location_claims=10,
    ))
    assert resp.score <= 100
