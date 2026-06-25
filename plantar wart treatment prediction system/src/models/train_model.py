"""
Model training pipeline (Step 4).
Loads featured dataset, trains multiple classifiers,
tracks metrics, selects the best model, and saves it for inference.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Dict, Tuple

import joblib
import numpy as np
import pandas as pd
from sklearn.ensemble import GradientBoostingClassifier, RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, f1_score, roc_auc_score
from sklearn.model_selection import train_test_split

try:
    from xgboost import XGBClassifier
except ModuleNotFoundError:  # pragma: no cover - xgboost optional
    XGBClassifier = None  # type: ignore

from src.utils.helpers import ensure_directory, save_json
from src.utils.visualization import VisualizationSuite

DATA_FILE = Path("data/processed/plantar_wart_dataset_featured.csv")
BEST_MODEL_PATH = Path("src/models/plantar_wart_best_model.pkl")
METRICS_FILE = Path("results/model_metrics.json")


def load_dataset() -> Tuple[pd.DataFrame, pd.Series]:
    if not DATA_FILE.exists():
        raise FileNotFoundError("Featured dataset missing. Run feature_engineering.py first.")
    df = pd.read_csv(DATA_FILE)
    X = df.drop(columns=["Treatment_Success"])
    y = df["Treatment_Success"]
    return X, y


def build_models(random_state: int = 42) -> Dict[str, object]:
    models: Dict[str, object] = {
        "LogisticRegression": LogisticRegression(max_iter=200, class_weight="balanced"),
        "RandomForest": RandomForestClassifier(n_estimators=300, random_state=random_state, class_weight="balanced"),
        "GradientBoosting": GradientBoostingClassifier(random_state=random_state),
    }
    if XGBClassifier:
        models["XGBoost"] = XGBClassifier(
            n_estimators=400,
            learning_rate=0.05,
            max_depth=4,
            subsample=0.9,
            colsample_bytree=0.8,
            random_state=random_state,
            objective="binary:logistic",
            eval_metric="logloss",
        )
    return models


def evaluate_model(model, X_train, X_test, y_train, y_test) -> Dict[str, float]:
    model.fit(X_train, y_train)
    preds = model.predict(X_test)
    probas = model.predict_proba(X_test)[:, 1] if hasattr(model, "predict_proba") else model.decision_function(X_test)
    return {
        "accuracy": accuracy_score(y_test, preds),
        "f1": f1_score(y_test, preds),
        "roc_auc": roc_auc_score(y_test, probas),
    }


def main() -> None:
    X, y = load_dataset()
    X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, stratify=y, random_state=42)

    models = build_models()
    metrics_payload = {}
    best_model_name = None
    best_score = -np.inf
    best_estimator = None

    viz = VisualizationSuite()
    viz.correlation_heatmap(pd.concat([X_train, y_train], axis=1))

    for name, model in models.items():
        metrics = evaluate_model(model, X_train, X_test, y_train, y_test)
        metrics_payload[name] = metrics
        composite_score = metrics["roc_auc"] + metrics["f1"]
        if composite_score > best_score:
            best_score = composite_score
            best_model_name = name
            best_estimator = model

    if best_estimator is None or best_model_name is None:
        raise RuntimeError("No model produced a valid score.")

    ensure_directory(BEST_MODEL_PATH.parent)
    joblib.dump(best_estimator, BEST_MODEL_PATH)

    viz.confusion_matrix(best_estimator, X_test, y_test)
    viz.roc_curve(best_estimator, X_test, y_test)

    if hasattr(best_estimator, "feature_importances_"):
        importances = best_estimator.feature_importances_
        feature_importance = dict(sorted(zip(X.columns, importances), key=lambda x: x[1], reverse=True))
    elif hasattr(best_estimator, "coef_"):
        feature_importance = dict(zip(X.columns, np.abs(best_estimator.coef_[0])))
    else:
        feature_importance = {}

    save_json({"best_model": best_model_name, "metrics": metrics_payload, "feature_importance": feature_importance}, METRICS_FILE)
    print(json.dumps({"best_model": best_model_name, "metrics": metrics_payload}, indent=2))


if __name__ == "__main__":
    main()

