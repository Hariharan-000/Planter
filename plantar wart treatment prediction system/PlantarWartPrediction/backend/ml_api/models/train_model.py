import argparse
import json
from pathlib import Path
from typing import Dict, Tuple

import numpy as np
import pandas as pd
from sklearn.ensemble import (
    GradientBoostingClassifier,
    GradientBoostingRegressor,
    RandomForestClassifier,
)
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import confusion_matrix, mean_absolute_error, mean_squared_error, r2_score
from sklearn.model_selection import train_test_split

try:
    from xgboost import XGBClassifier  # type: ignore
except ImportError:  # pragma: no cover - optional dependency
    XGBClassifier = None

from src.utils.helpers import (
    dump_joblib,
    evaluate_classification,
    pretty_confusion_matrix,
    save_json,
    set_global_seed,
)
from src.utils.visualization import (
    feature_correlation_heatmap,
    feature_importance_bar,
    plot_confusion_matrix,
    prediction_probability_curve,
    risk_index_distribution,
)

OUTCOME_COL = "Outcome"
RECOVERY_COL = "Recovery_Time_weeks"
RECURRENCE_COL = "Recurrence"
TARGET_COLUMNS = [OUTCOME_COL, RECOVERY_COL, RECURRENCE_COL]


def load_featured_dataset(processed_dir: Path) -> pd.DataFrame:
    featured_path = processed_dir / "plantar_wart_dataset_featured.csv"
    if not featured_path.exists():
        raise FileNotFoundError(
            f"{featured_path} not found. Run feature_engineering.py before training."
        )
    return pd.read_csv(featured_path)


def build_model_registry(random_state: int) -> Dict[str, object]:
    models: Dict[str, object] = {
        "log_reg": LogisticRegression(max_iter=300, random_state=random_state),
        "random_forest": RandomForestClassifier(
            n_estimators=500, max_depth=10, random_state=random_state
        ),
        "gradient_boosting": GradientBoostingClassifier(random_state=random_state),
    }
    if XGBClassifier is not None:
        models["xgboost"] = XGBClassifier(
            n_estimators=500,
            learning_rate=0.05,
            max_depth=4,
            subsample=0.8,
            colsample_bytree=0.8,
            random_state=random_state,
            eval_metric="logloss",
        )
    return models


def select_best_model(
    models: Dict[str, object],
    x_train: pd.DataFrame,
    y_train: pd.Series,
    x_valid: pd.DataFrame,
    y_valid: pd.Series,
) -> Tuple[str, object, Dict[str, Dict[str, float]]]:
    metrics: Dict[str, Dict[str, float]] = {}
    for name, model in models.items():
        model.fit(x_train, y_train)
        y_pred = model.predict(x_valid)
        y_prob = model.predict_proba(x_valid)[:, 1]
        metrics[name] = evaluate_classification(
            y_true=y_valid, y_pred=y_pred, y_prob=y_prob
        )
    best_name = max(
        metrics.keys(),
        key=lambda key: (metrics[key]["roc_auc"], metrics[key]["f1_score"]),
    )
    return best_name, models[best_name], metrics


def save_outcome_artifacts(
    model_name: str,
    model,
    metrics: Dict[str, Dict[str, float]],
    confusion: np.ndarray,
    y_true: np.ndarray,
    y_pred: np.ndarray,
    y_prob: np.ndarray,
    plots_dir: Path,
    results_dir: Path,
    model_dir: Path,
    feature_cols,
):
    dump_joblib(model, model_dir / "plantar_wart_outcome_model.pkl")
    save_json(metrics, results_dir / "outcome_model_metrics.json")
    save_json(
        {
            "best_model": model_name,
            "confusion_matrix": pretty_confusion_matrix(y_true, y_pred),
        },
        results_dir / "evaluation_summary.json",
    )
    plot_confusion_matrix(
        confusion,
        plots_dir / "confusion_matrix.png",
        labels={0: "Failure", 1: "Success"},
    )
    prediction_probability_curve(
        y_true,
        y_prob,
        plots_dir / "roc_curve.png",
        model_name=model_name,
    )
    importances: list = []
    if hasattr(model, "feature_importances_"):
        importances = list(zip(feature_cols, model.feature_importances_))
    elif hasattr(model, "coef_"):
        coef = np.ravel(model.coef_)
        importances = list(zip(feature_cols, np.abs(coef)))
    feature_importance_bar(
        importances, plots_dir / "feature_importance.png", f"{model_name} Importance"
    )


def train_recovery_model(x_train, y_train):
    reg = GradientBoostingRegressor(random_state=0)
    reg.fit(x_train, y_train)
    return reg


def evaluate_recovery_model(model, x_valid, y_valid) -> Dict[str, float]:
    preds = model.predict(x_valid)
    mse = mean_squared_error(y_valid, preds)
    return {
        "mae": float(mean_absolute_error(y_valid, preds)),
        "rmse": float(np.sqrt(mse)),
        "r2": float(r2_score(y_valid, preds)),
    }


def train_recurrence_model(x_train, y_train):
    clf = RandomForestClassifier(n_estimators=300, max_depth=8, random_state=0)
    clf.fit(x_train, y_train)
    return clf


def main():
    parser = argparse.ArgumentParser(description="Train plantar wart ML models.")
    parser.add_argument("--processed_dir", type=Path, default=Path("data/processed"))
    parser.add_argument("--results_dir", type=Path, default=Path("results"))
    parser.add_argument("--plots_dir", type=Path, default=Path("results/plots"))
    parser.add_argument("--model_dir", type=Path, default=Path("src/models"))
    parser.add_argument("--seed", type=int, default=42)
    args = parser.parse_args()

    set_global_seed(args.seed)
    df = load_featured_dataset(args.processed_dir)

    feature_cols = [col for col in df.columns if col not in TARGET_COLUMNS]
    X = df[feature_cols]
    y_outcome = df[OUTCOME_COL]
    y_recovery = df[RECOVERY_COL]
    y_recurrence = df[RECURRENCE_COL]

    feature_correlation_heatmap(df, args.plots_dir / "heatmap.png")
    risk_index_distribution(df, args.plots_dir / "risk_index.png")

    (
        x_train,
        x_valid,
        y_out_train,
        y_out_valid,
        y_recov_train,
        y_recov_valid,
        y_recur_train,
        y_recur_valid,
    ) = train_test_split(
        X,
        y_outcome,
        y_recovery,
        y_recurrence,
        test_size=0.2,
        random_state=args.seed,
        stratify=y_outcome,
    )

    models = build_model_registry(random_state=args.seed)
    best_name, best_outcome_model, classification_metrics = select_best_model(
        models, x_train, y_out_train, x_valid, y_out_valid
    )

    y_pred = best_outcome_model.predict(x_valid)
    y_prob = best_outcome_model.predict_proba(x_valid)[:, 1]
    cm = confusion_matrix(y_out_valid, y_pred)

    recovery_model = train_recovery_model(x_train, y_recov_train)
    recovery_metrics = evaluate_recovery_model(recovery_model, x_valid, y_recov_valid)

    recurrence_model = train_recurrence_model(x_train, y_recur_train)
    recur_metrics = evaluate_classification(
        y_true=y_recur_valid,
        y_pred=recurrence_model.predict(x_valid),
        y_prob=recurrence_model.predict_proba(x_valid)[:, 1],
    )

    args.results_dir.mkdir(parents=True, exist_ok=True)
    args.plots_dir.mkdir(parents=True, exist_ok=True)
    save_outcome_artifacts(
        best_name,
        best_outcome_model,
        classification_metrics,
        cm,
        y_out_valid.values,
        y_pred,
        y_prob,
        args.plots_dir,
        args.results_dir,
        args.model_dir,
        feature_cols,
    )
    dump_joblib(recovery_model, args.model_dir / "plantar_wart_recovery_model.pkl")
    dump_joblib(recurrence_model, args.model_dir / "plantar_wart_recurrence_model.pkl")
    save_json(
        {
            "outcome": classification_metrics[best_name],
            "recovery": recovery_metrics,
            "recurrence": recur_metrics,
        },
        args.results_dir / "model_metrics.json",
    )

    print("Outcome model:", best_name, json.dumps(classification_metrics[best_name], indent=2))
    print("Recovery metrics:", json.dumps(recovery_metrics, indent=2))
    print("Recurrence metrics:", json.dumps(recur_metrics, indent=2))


if __name__ == "__main__":
    main()


