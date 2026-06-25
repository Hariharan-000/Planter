import argparse
import json
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score

from src.utils.helpers import (
    load_joblib,
    evaluate_classification,
    pretty_confusion_matrix,
    save_json,
)

OUTCOME_COL = "Outcome"
RECOVERY_COL = "Recovery_Time_weeks"
RECURRENCE_COL = "Recurrence"


def get_probabilities(model, features: pd.DataFrame) -> np.ndarray:
    if hasattr(model, "predict_proba"):
        return model.predict_proba(features)[:, 1]
    if hasattr(model, "decision_function"):
        decision = model.decision_function(features)
        return 1 / (1 + np.exp(-decision))
    raise AttributeError("Model does not support probability predictions.")


def regression_metrics(y_true, y_pred):
    mse = mean_squared_error(y_true, y_pred)
    return {
        "mae": float(mean_absolute_error(y_true, y_pred)),
        "rmse": float(np.sqrt(mse)),
        "r2": float(r2_score(y_true, y_pred)),
    }


def main():
    parser = argparse.ArgumentParser(description="Evaluate trained plantar wart models.")
    parser.add_argument(
        "--data_path",
        type=Path,
        default=Path("data/processed/plantar_wart_dataset_featured.csv"),
    )
    parser.add_argument(
        "--model_dir", type=Path, default=Path("src/models"),
    )
    parser.add_argument("--results_dir", type=Path, default=Path("results"))
    args = parser.parse_args()

    df = pd.read_csv(args.data_path)
    feature_cols = [col for col in df.columns if col not in (OUTCOME_COL, RECOVERY_COL, RECURRENCE_COL)]
    X = df[feature_cols]

    outcome_model = load_joblib(args.model_dir / "plantar_wart_outcome_model.pkl")
    outcome_pred = outcome_model.predict(X)
    outcome_prob = get_probabilities(outcome_model, X)
    outcome_metrics = evaluate_classification(df[OUTCOME_COL].values, outcome_pred, outcome_prob)

    recovery_model = load_joblib(args.model_dir / "plantar_wart_recovery_model.pkl")
    recovery_pred = recovery_model.predict(X)
    recovery_metrics = regression_metrics(df[RECOVERY_COL].values, recovery_pred)

    recurrence_model = load_joblib(args.model_dir / "plantar_wart_recurrence_model.pkl")
    recurrence_pred = recurrence_model.predict(X)
    recurrence_prob = get_probabilities(recurrence_model, X)
    recurrence_metrics = evaluate_classification(df[RECURRENCE_COL].values, recurrence_pred, recurrence_prob)

    payload = {
        "outcome": {
            "metrics": outcome_metrics,
            "confusion_matrix": pretty_confusion_matrix(df[OUTCOME_COL].values, outcome_pred),
        },
        "recovery": recovery_metrics,
        "recurrence": recurrence_metrics,
    }
    save_json(payload, args.results_dir / "model_evaluation.json")
    print(json.dumps(payload, indent=2))


if __name__ == "__main__":
    main()


