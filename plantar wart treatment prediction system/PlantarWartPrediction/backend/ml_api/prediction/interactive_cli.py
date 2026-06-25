import argparse
from pathlib import Path
from typing import Dict, Tuple

import pandas as pd

from src.preprocessing.feature_engineering import FeatureEngineer
from src.prediction.recommendation_engine import (
    classify_success,
    treatment_recommendation,
)
from src.utils.helpers import load_joblib

OUTCOME_COL = "Outcome"
RECOVERY_COL = "Recovery_Time_weeks"
RECURRENCE_COL = "Recurrence"


def load_artifacts(
    feature_engineer_path: Path,
    outcome_model_path: Path,
    recovery_model_path: Path,
    recurrence_model_path: Path,
) -> Tuple[FeatureEngineer, object, object, object]:
    engineer: FeatureEngineer = load_joblib(feature_engineer_path)
    outcome_model = load_joblib(outcome_model_path)
    recovery_model = load_joblib(recovery_model_path)
    recurrence_model = load_joblib(recurrence_model_path)
    return engineer, outcome_model, recovery_model, recurrence_model


def prompt(prompt_text: str, validator=None):
    while True:
        response = input(f"{prompt_text}: ").strip()
        if not response:
            print("Value required. Please try again.")
            continue
        if validator:
            try:
                return validator(response)
            except ValueError as exc:
                print(f"{exc} Please try again.")
        else:
            return response


def bool_prompt(text: str) -> int:
    return prompt(
        f"{text} (y/n)",
        validator=lambda x: {"y": 1, "yes": 1, "n": 0, "no": 0}[x.lower()],
    )


def numeric_prompt(text: str, cast=float, min_value=None, max_value=None):
    def validator(value: str):
        num = cast(value)
        if min_value is not None and num < min_value:
            raise ValueError(f"Value must be >= {min_value}.")
        if max_value is not None and num > max_value:
            raise ValueError(f"Value must be <= {max_value}.")
        return num

    return prompt(text, validator=validator)


def gather_patient_input() -> Dict:
    print("\nEnter patient demographic information")
    age = numeric_prompt("Age", cast=int, min_value=1, max_value=100)
    gender = prompt("Gender (Male/Female/Other)").title()
    athlete = bool_prompt("Athlete")
    immunocompromised = bool_prompt("Immunocompromised")
    diabetes = bool_prompt("Diabetes")

    print("\nEnter wart characteristics")
    wart_type = prompt("Wart Type (Plantar/Mosaic/Common/Other)").title()
    location = prompt("Location (Heel/Toe/Forefoot/Multiple)").title()
    size_mm = numeric_prompt("Size in mm", cast=float, min_value=1)
    count = numeric_prompt("Wart Count", cast=int, min_value=1)
    duration_weeks = numeric_prompt("Duration (weeks)", cast=int, min_value=1)
    pain_score = numeric_prompt("Pain Score (0-10)", cast=int, min_value=0, max_value=10)
    mosaic = bool_prompt("Mosaic type wart")

    print("\nEnter medical history")
    prior_sal = bool_prompt("Prior Salicylic treatment")
    prior_cryo = bool_prompt("Prior Cryotherapy")
    prior_laser = bool_prompt("Prior Laser")
    prior_immuno = bool_prompt("Prior Immunotherapy")
    adherence = numeric_prompt("Adherence Score (0-10)", cast=int, min_value=0, max_value=10)

    print("\nEnter treatment plan")
    treatment = prompt("Treatment (Cryotherapy/Salicylic Acid/Laser/Immunotherapy)").title()
    sessions = numeric_prompt("Planned Sessions", cast=int, min_value=1)

    return {
        "Age": age,
        "Gender": gender,
        "Athlete": athlete,
        "Diabetes": diabetes,
        "Immune_Status": "Compromised" if immunocompromised else "Normal",
        "Immunocompromised": immunocompromised,
        "Pain_Score": pain_score,
        "Adherence_Score": adherence,
        "Wart_Type": wart_type,
        "Location": location,
        "Wart_Size_mm": size_mm,
        "Wart_Count": count,
        "Duration_Weeks": duration_weeks,
        "Mosaic": mosaic,
        "Prior_Salicylic": prior_sal,
        "Prior_Cryotherapy": prior_cryo,
        "Prior_Laser": prior_laser,
        "Prior_Immunotherapy": prior_immuno,
        "Treatment": treatment,
        "Sessions": sessions,
        OUTCOME_COL: 0,
        RECOVERY_COL: 0.0,
        RECURRENCE_COL: 0,
    }


def main():
    parser = argparse.ArgumentParser(description="Interactive single patient prediction.")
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
    args = parser.parse_args()

    engineer, outcome_model, recovery_model, recurrence_model = load_artifacts(
        args.feature_engineer_path,
        args.outcome_model_path,
        args.recovery_model_path,
        args.recurrence_model_path,
    )

    record = gather_patient_input()
    df = pd.DataFrame([record])
    df_encoded = engineer.transform(df.copy())
    feature_cols = [
        col for col in df_encoded.columns if col not in (OUTCOME_COL, RECOVERY_COL, RECURRENCE_COL)
    ]

    outcome_prob = float(outcome_model.predict_proba(df_encoded[feature_cols])[:, 1][0])
    recovery_pred = float(recovery_model.predict(df_encoded[feature_cols])[0])
    recurrence_prob = float(recurrence_model.predict_proba(df_encoded[feature_cols])[:, 1][0])
    recurrence_label = int(recurrence_prob >= 0.5)
    outcome_text, outcome_numeric = classify_success(outcome_prob)
    recommendation = treatment_recommendation(outcome_prob)

    enriched = engineer._create_features(df)

    print("\n--- Prediction Summary ---")
    print(f"Treatment Success Probability: {outcome_prob:.2%}")
    print(f"Outcome: {outcome_text} ({outcome_numeric})")
    print(f"Recommendation: {recommendation}")
    print(f"Estimated Recovery Time (weeks): {recovery_pred:.2f}")
    print(f"Recurrence Probability: {recurrence_prob:.2%} (flag={recurrence_label})")
    print(f"Risk Index: {enriched['Risk_Index'].iloc[0]:.2f}")
    print(f"Recurrence Risk Label: {enriched['Recurrence_Risk_Label'].iloc[0]}")
    print(f"Treatment Intensity Score: {enriched['Treatment_Intensity_Score'].iloc[0]}")
    print("--------------------------\n")


if __name__ == "__main__":
    main()



