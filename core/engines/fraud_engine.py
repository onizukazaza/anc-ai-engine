# =============================================================================
# fraud_engine.py — Backward-compatible re-export จาก modules/fraud/
# =============================================================================
# ⚠️  ไฟล์นี้เป็น re-export เฉย — logic จริงอยู่ที่ modules/fraud/engine.py
# =============================================================================

from modules.fraud.engine import FraudEngine  # noqa: F401


def _detect_flags(req: FraudRequest) -> list[str]:
    """ตรวจจับสัญญาณน่าสงสัยจาก request (ใช้คู่กับ ONNX mode)."""
    flags: list[str] = []

    if req.days_since_policy_start < 14:
        flags.append("claim_too_soon_after_purchase")
    if 0 <= req.claim_hour <= 5:
        flags.append("late_night_claim")
    if req.claims_last_6_months >= 3:
        flags.append("frequent_claims")
    if req.estimated_repair_cost > 0 and req.claim_amount / req.estimated_repair_cost > 3.0:
        flags.append("repair_cost_anomaly")
    if req.same_location_claims >= 3:
        flags.append("repeated_location")

    return flags
