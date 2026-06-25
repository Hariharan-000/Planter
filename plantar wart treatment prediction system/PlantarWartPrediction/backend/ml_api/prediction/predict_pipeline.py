import argparse
from pathlib import Path
from typing import Tuple

import pandas as pd
from joblib import load

from src.preprocessing.feature_engineering import FeatureEngineer
from src.prediction.recommendation_engine import (
    classify_success,
    treatment_recommendation,
)
from src.utils.helpers import load_joblib, save_dataframe

OUTCOME_COL = "Outcome"
RECOVERY_COL = "Recovery_Time_weeks"
RECURRENCE_COL = "Recurrence"
TARGET_COLUMNS = [OUTCOME_COL, RECOVERY_COL, RECURRENCE_COL]


def load_artifacts(
    feature_engineer_path: Path,
    outcome_model_path: Path,
    recovery_model_path: Path,
    recurrence_model_path: Path,
) -> Tuple[FeatureEngineer, object, object, object]:
    if not feature_engineer_path.exists():
        raise FileNotFoundError(
            f"{feature_engineer_path} missing. Run feature_engineering.py."
        )
    missing = [
        path for path in [outcome_model_path, recovery_model_path, recurrence_model_path] if not path.exists()
    ]
    if missing:
        raise FileNotFoundError(
            f"Model artifacts missing: {', '.join(str(path) for path in missing)}. Train the models first."
        )
    feature_engineer: FeatureEngineer = load(feature_engineer_path)
    outcome_model = load_joblib(outcome_model_path)
    recovery_model = load_joblib(recovery_model_path)
    recurrence_model = load_joblib(recurrence_model_path)
    return feature_engineer, outcome_model, recovery_model, recurrence_model


def prepare_features(engineer: FeatureEngineer, df: pd.DataFrame) -> pd.DataFrame:
    """Apply saved feature engineering steps."""
    return engineer.transform(df)


def enrich_patient_view(engineer: FeatureEngineer, df: pd.DataFrame) -> pd.DataFrame:
    """Create human-readable engineered fields without encoding."""
    return engineer._create_features(df)  # noqa: SLF001 - safe internal reuse


def main():
    parser = argparse.ArgumentParser(description="Prediction pipeline for plantar wart.")
    parser.add_argument(
        "--input_path",
        type=Path,
        default=Path("data/processed/plantar_wart_dataset_preprocessed.csv"),
    )
    parser.add_argument("--output_dir", type=Path, default=Path("results"))
    parser.add_argument(
        "--feature_engineer_path",
        type=Path,
        default=Path("src/models/feature_engineer.pkl"),
    )
    parser.add_argument(
        "--outcome_model_path",
        type=Path,
        default=Path("src/models/plantar_wart_outcome_model.pkl"),
    )
    parser.add_argument(
        "--recovery_model_path",
        type=Path,
        default=Path("src/models/plantar_wart_recovery_model.pkl"),
    )
    parser.add_argument(
        "--recurrence_model_path",
        type=Path,
        default=Path("src/models/plantar_wart_recurrence_model.pkl"),
    )
    parser.add_argument(
        "--patient_id_path",
        type=Path,
        default=Path("data/processed/patient_ids.csv"),
    )
    parser.add_argument(
        "--sample_size",
        type=int,
        default=15,
        help="Rows to include in sample_for_ppt.csv",
    )
    args = parser.parse_args()

    df_input = pd.read_csv(args.input_path)
    patient_ids = (
        pd.read_csv(args.patient_id_path)["Patient_ID"].tolist()
        if args.patient_id_path.exists()
        else list(range(len(df_input)))
    )
    if len(patient_ids) != len(df_input):
        raise ValueError("Patient ID count does not match input rows.")
    artifacts = load_artifacts(
        args.feature_engineer_path,
        args.outcome_model_path,
        args.recovery_model_path,
        args.recurrence_model_path,
    )
    engineer, outcome_model, recovery_model, recurrence_model = artifacts
    df_encoded = prepare_features(engineer, df_input)
    df_human = enrich_patient_view(engineer, df_input)

    feature_cols = [col for col in df_encoded.columns if col not in TARGET_COLUMNS]
    X = df_encoded[feature_cols]

    outcome_prob = outcome_model.predict_proba(X)[:, 1]
    outcome_label = outcome_model.predict(X)
    recommendations = [treatment_recommendation(prob) for prob in outcome_prob]
    outcome_text = []
    for prob in outcome_prob:
        label_text, _ = classify_success(prob)
        outcome_text.append(label_text)

    recovery_pred = recovery_model.predict(X)
    recurrence_prob = recurrence_model.predict_proba(X)[:, 1]
    recurrence_pred = recurrence_model.predict(X)

    base_output = pd.DataFrame(
        {
            "Patient_ID": patient_ids,
            "Predicted_Success_Prob": outcome_prob,
            "Outcome": outcome_text,
            "Predicted_Outcome_Label": outcome_label,
            "Predicted_Recovery_Time_weeks": recovery_pred,
            "Predicted_Recurrence_Prob": recurrence_prob,
            "Predicted_Recurrence": recurrence_pred,
        }
    )
    detailed_output = base_output.copy()
    for column in [
        "Recurrence_Risk_Label",
        "Risk_Index",
        "Treatment_Intensity_Score",
        "Duration_Category",
    ]:
        if column in df_human.columns:
            detailed_output[column] = df_human[column]
    detailed_output["Recommendation"] = recommendations

    args.output_dir.mkdir(parents=True, exist_ok=True)
    save_dataframe(base_output, args.output_dir / "prediction_output.csv")
    save_dataframe(
        detailed_output, args.output_dir / "prediction_with_recommendations.csv"
    )
    sample = detailed_output.head(args.sample_size)
    save_dataframe(sample, args.output_dir / "sample_for_ppt.csv")
    print("Prediction pipeline complete. Outputs saved to results directory.")


if __name__ == "__main__":
    main()


