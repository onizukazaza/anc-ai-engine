# >> Train Pricing Prediction Model
# ใช้ LightGBM + export เป็น ONNX สำหรับ serving ใน FastAPI
#
# Usage:
#   python -m training.train_pricing --data data/premiums.csv --output models/pricing_v1.onnx

import argparse
from pathlib import Path

import polars as pl
import mlflow
import structlog

logger = structlog.get_logger()


def main(data_path: str, output_path: str) -> None:
    logger.info("starting_training", model="pricing", data=data_path)

    # >> 1. Load data
    # df = pl.read_csv(data_path)

    # >> 2. Feature engineering
    # features = preprocess(df)

    # >> 3. Train with MLflow tracking
    # mlflow.set_experiment("pricing-prediction")
    # with mlflow.start_run():
    #     model = lgb.LGBMRegressor(...)
    #     model.fit(X_train, y_train)
    #     mlflow.log_metric("rmse", ...)
    #     mlflow.log_metric("mae", ...)

    # >> 4. Export to ONNX
    # onnx_model = convert(model, ...)
    # save(output_path)

    logger.info("training_complete", output=output_path)
    print(f"[TODO] Implement training pipeline. Output: {output_path}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Train pricing prediction model")
    parser.add_argument("--data", default="data/premiums.csv", help="Path to training data")
    parser.add_argument("--output", default="models/pricing_v1.onnx", help="Output ONNX model path")
    args = parser.parse_args()
    main(args.data, args.output)
