# >> Fraud Preprocessor — transforms FraudRequest into numpy array for ONNX model.

import numpy as np

from core.schemas.fraud import FraudRequest


class FraudPreprocessor:
    """Converts FraudRequest fields into a numeric feature array."""

    def transform(self, req: FraudRequest) -> np.ndarray:
        repair_ratio = (
            req.claim_amount / req.estimated_repair_cost
            if req.estimated_repair_cost > 0
            else 0.0
        )

        features = [
            float(req.days_since_policy_start),
            float(req.claim_hour),
            float(req.claims_last_6_months),
            float(req.claim_amount),
            float(req.estimated_repair_cost),
            repair_ratio,
            float(req.vehicle_age_years),
            float(req.same_location_claims),
        ]

        return np.array([features], dtype=np.float32)
