"""
Prediction pipeline (Step 5).
Loads the trained model plus preprocessing artifacts,
scores incoming patient records, and generates recommendations.
"""

from __future__ import annotations

import argparse
from pathlib import Path
from typing import List

import joblib
import numpy as np
import pandas as pd

from src.prediction.recommendation_engine import build_recommendation
from src.utils.helpers import ensure_directory

MODEL_PATH = Path("src/models/plantar_wart_best_model.pkl")
ARTIFACT_DIR = Path("src/models/artifacts")
DEFAULT_INPUT = Path("data/processed/plantar_wart_dataset_featured_unscaled.csv")
OUTPUT_DIR = Path("results")


def load_artifacts():
    if not MODEL_PATH.exists():
        raise FileNotFoundError("Model not found. Run train_model.py first.")
    model = joblib.load(MODEL_PATH)
    label_encoders = joblib.load(ARTIFACT_DIR / "label_encoders.pkl")
    scaler_payload = joblib.load(ARTIFACT_DIR / "scaler.pkl")
    feature_payload = joblib.load(ARTIFACT_DIR / "feature_list.pkl")
    return model, label_encoders, scaler_payload, feature_payload


def apply_label_encoders(df: pd.DataFrame, encoders) -> pd.DataFrame:
    for col, encoder in encoders.items():
        if col not in df.columns:
            continue
        unseen = set(df[col].unique()) - set(encoder.classes_)
        if unseen:
            # map unseen categories to "Unknown" if available, else extend encoder
            if "Unknown" in encoder.classes_:
                df.loc[df[col].isin(unseen), col] = "Unknown"
            else:
                # extend encoder classes
                encoder.classes_ = np.concatenate([encoder.classes_, list(unseen)])
        df[col] = encoder.transform(df[col])
    return df


def scale_numeric(df: pd.DataFrame, scaler_payload) -> pd.DataFrame:
    scaler = scaler_payload["scaler"]
    numeric_columns: List[str] = scaler_payload["numeric_columns"]
    df[numeric_columns] = scaler.transform(df[numeric_columns])
    return df


def ensure_feature_columns(df: pd.DataFrame, feature_payload) -> pd.DataFrame:
    expected = feature_payload["features"]
    missing = [col for col in expected if col not in df.columns]
    if missing:
        raise ValueError(f"Missing columns required for inference: {missing}")
    return df[expected]


def load_input_data(path: Path) -> pd.DataFrame:
    if not path.exists():
        raise FileNotFoundError(f"Input file not found: {path}")
    return pd.read_csv(path)


def main() -> None:
    parser = argparse.ArgumentParser(description="Plantar wart prediction pipeline")
    parser.add_argument("--input", type=Path, default=DEFAULT_INPUT, help="CSV file containing patient records")
    args = parser.parse_args()

    model, label_encoders, scaler_payload, feature_payload = load_artifacts()
    input_df = load_input_data(args.input)

    # keep copy for reporting
    report_df = input_df.copy()

    processed_df = apply_label_encoders(input_df.copy(), label_encoders)
    processed_df = scale_numeric(processed_df, scaler_payload)
    feature_df = ensure_feature_columns(processed_df, feature_payload)

    probabilities = model.predict_proba(feature_df)[:, 1]
    predictions = (probabilities >= 0.5).astype(int)

    result_df = report_df.assign(
        Predicted_Success_Prob=probabilities,
        Predicted_Class=predictions,
    )
    result_df["Recommendation"] = [
        build_recommendation(prob, risk).recommendation for prob, risk in zip(probabilities, report_df["Risk_Index"])
    ]
    result_df["Recurrence_Risk_Label"] = [
        build_recommendation(prob, risk).recurrence_risk for prob, risk in zip(probabilities, report_df["Risk_Index"])
    ]

    ensure_directory(OUTPUT_DIR)
    prediction_path = OUTPUT_DIR / "prediction_output.csv"
    recommendation_path = OUTPUT_DIR / "prediction_with_recommendations.csv"
    result_df.to_csv(prediction_path, index=False)
    result_df[["Predicted_Success_Prob", "Recommendation", "Recurrence_Risk_Label"]].to_csv(
        recommendation_path, index=False
    )

    print(f"Predictions saved to {prediction_path}")
    print(f"Recommendations saved to {recommendation_path}")


if __name__ == "__main__":
    main()

