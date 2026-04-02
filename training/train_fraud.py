# >> Train Fraud Detection Model
# ใช้ XGBoost + export เป็น ONNX สำหรับ serving ใน FastAPI
#
# Usage:
#   python -m training.train_fraud --data data/claims.csv --output models/fraud_v1.onnx

import argparse
from pathlib import Path

import polars as pl
import mlflow
import structlog

logger = structlog.get_logger()


def main(data_path: str, output_path: str) -> None:
    logger.info("starting_training", model="fraud", data=data_path)

    # >> 1. Load data (Polars — faster than pandas)
    # df = pl.read_csv(data_path)
    # logger.info("data_loaded", rows=df.height, cols=df.width)

    # >> 2. Feature engineering
    # features = preprocess(df)
    # X_train, X_test, y_train, y_test = train_test_split(...)

    # >> 3. Train with MLflow tracking
    # mlflow.set_experiment("fraud-detection")
    # with mlflow.start_run():
    #     model = xgb.XGBClassifier(...)
    #     model.fit(X_train, y_train)
    #
    #     # Log metrics
    #     mlflow.log_metric("auc", roc_auc_score(y_test, model.predict_proba(X_test)[:, 1]))
    #     mlflow.log_metric("f1", f1_score(y_test, model.predict(X_test)))

    # >> 4. Export to ONNX
    # from skl2onnx import convert_sklearn
    # onnx_model = convert_sklearn(model, initial_types=[...])
    # with open(output_path, "wb") as f:
    #     f.write(onnx_model.SerializeToString())

    logger.info("training_complete", output=output_path)
    print(f"[TODO] Implement training pipeline. Output: {output_path}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Train fraud detection model")
    parser.add_argument("--data", default="data/claims.csv", help="Path to training data")
    parser.add_argument("--output", default="models/fraud_v1.onnx", help="Output ONNX model path")
    args = parser.parse_args()
    main(args.data, args.output)
