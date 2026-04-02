# >> Pricing Preprocessor — transforms PricingRequest into numpy array for ONNX model.

import numpy as np

from core.schemas.pricing import PricingRequest

# >> Encoding maps (must match training pipeline)
BRAND_ENCODING: dict[str, int] = {
    "Toyota": 0, "Honda": 1, "Isuzu": 2, "Mitsubishi": 3,
    "Nissan": 4, "Mazda": 5, "Ford": 6, "Suzuki": 7,
    "MG": 8, "BMW": 9, "Mercedes-Benz": 10, "Other": 99,
}

COVERAGE_ENCODING: dict[str, int] = {
    "type1": 0, "type2plus": 1, "type2": 2,
    "type3plus": 3, "type3": 4, "cmi": 5,
}

USAGE_ENCODING: dict[str, int] = {"personal": 0, "commercial": 1}
GENDER_ENCODING: dict[str, int] = {"male": 0, "female": 1}


class PricingPreprocessor:
    """Converts PricingRequest fields into a numeric feature array."""

    def transform(self, req: PricingRequest) -> np.ndarray:
        features = [
            float(BRAND_ENCODING.get(req.vehicle_brand, 99)),
            float(2026 - req.vehicle_year),
            float(req.vehicle_cc),
            float(USAGE_ENCODING.get(req.vehicle_usage, 0)),
            float(req.customer_age),
            float(GENDER_ENCODING.get(req.customer_gender, 0)),
            float(req.driving_years),
            float(req.claims_history),
            float(COVERAGE_ENCODING.get(req.coverage_type, 0)),
        ]

        return np.array([features], dtype=np.float32)
