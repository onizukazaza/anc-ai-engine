# =============================================================================
# test_pricing_engine.py — ทดสอบ Premium Pricing Engine (heuristic)
# =============================================================================
#
# ทดสอบโหมด heuristic (ไม่ใช้ ONNX model)
#
# สิ่งที่ทดสอบ:
#   1. เบี้ยอยู่ในช่วงสมเหตุสมผล
#   2. พ.ร.บ. ถูกกว่า type1 เสมอ
#   3. คนอายุน้อยจ่ายแพงกว่า / เครื่องใหญ่แพงกว่า
#   4. ประวัติเคลมเพิ่มเบี้ย / factors ครบ / เบี้ยไม่ติดลบ
# =============================================================================

from modules.pricing.engine import PricingEngine
from modules.pricing.schema import PricingRequest


# ── Helper: สร้าง request ตั้งต้น (ค่า default = คนขับปกติ) ──────
def _make_request(**overrides) -> PricingRequest:  # type: ignore[no-untyped-def]
    defaults = {
        "vehicle_brand": "Toyota",
        "vehicle_model": "Yaris",
        "vehicle_year": 2023,               # รถอายุ 3 ปี
        "vehicle_cc": 1200,                  # เครื่องกลาง
        "vehicle_usage": "personal",         # ใช้ส่วนตัว
        "customer_age": 35,                  # วัยทำงาน
        "customer_gender": "male",
        "province": "กรุงเทพมหานคร",
        "driving_years": 10,                 # ขับมานาน
        "claims_history": 0,                 # ไม่เคยเคลม
        "coverage_type": "type1",             # ชั้น 1
    }
    defaults.update(overrides)
    return PricingRequest(**defaults)


engine = PricingEngine()


# ── Test 1: เบี้ยอยู่ในช่วงสมเหตุสมผล ──────────────
def test_type1_premium_reasonable() -> None:
    """คนขับปกติ ชั้น 1 → เบี้ยอยู่ในช่วง 5k - 50k."""
    resp = engine.predict(_make_request())
    assert 5000 < resp.predicted_premium < 50000
    assert resp.confidence_low < resp.predicted_premium < resp.confidence_high


# ── Test 2: พ.ร.บ. ถูกกว่า type1 ─────────────────────
def test_cmi_premium_cheapest() -> None:
    """พ.ร.บ. (cmi) ต้องถูกกว่า type1 เสมอ."""
    cmi = engine.predict(_make_request(coverage_type="cmi"))
    type1 = engine.predict(_make_request(coverage_type="type1"))
    assert cmi.predicted_premium < type1.predicted_premium


# ── Test 3-4: ปัจจัยที่ทำให้เบี้ยแพงขึ้น ─────────────
def test_young_driver_pays_more() -> None:
    """คนอายุ 20 (ประสบการณ์ 1 ปี) จ่ายแพงกว่าคนอายุ 40."""
    young = engine.predict(_make_request(customer_age=20, driving_years=1))
    experienced = engine.predict(_make_request(customer_age=40, driving_years=20))
    assert young.predicted_premium > experienced.predicted_premium


def test_big_engine_pays_more() -> None:
    """เครื่อง 3000cc จ่ายแพงกว่า 800cc."""
    big = engine.predict(_make_request(vehicle_cc=3000))
    small = engine.predict(_make_request(vehicle_cc=800))
    assert big.predicted_premium > small.predicted_premium


# ── Test 5-7: ประวัติเคลม + factors + ขอบเขต ────────
def test_claims_history_increases_premium() -> None:
    """เคลม 3 ครั้ง เบี้ยแพงกว่าคนไม่เคยเคลม."""
    clean = engine.predict(_make_request(claims_history=0))
    risky = engine.predict(_make_request(claims_history=3))
    assert risky.predicted_premium > clean.predicted_premium


def test_factors_returned() -> None:
    """ต้องมี factors ครบทุกตัวใน response."""
    resp = engine.predict(_make_request())
    assert "vehicle_age" in resp.factors
    assert "engine_cc" in resp.factors
    assert "driver_age" in resp.factors


def test_premium_never_negative() -> None:
    """รถเก่ามาก + เครื่องเล็ก → เบี้ยยังต้อง >= 500."""
    resp = engine.predict(_make_request(vehicle_year=1990, vehicle_cc=660))
    assert resp.predicted_premium >= 500
