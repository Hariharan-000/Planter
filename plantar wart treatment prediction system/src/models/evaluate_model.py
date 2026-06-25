"""
Utility script to load the persisted best model and report evaluation metrics on a hold-out dataset.
"""

from __future__ import annotations

from pathlib import Path

import joblib
import pandas as pd
from sklearn.metrics import classification_report
from sklearn.model_selection import train_test_split

DATA_FILE = Path("data/processed/plantar_wart_dataset_featured.csv")
MODEL_FILE = Path("src/models/plantar_wart_best_model.pkl")


def main() -> None:
    if not MODEL_FILE.exists():
        raise FileNotFoundError("Best model not found. Run train_model.py first.")
    if not DATA_FILE.exists():
        raise FileNotFoundError("Featured dataset missing.")

    df = pd.read_csv(DATA_FILE)
    X = df.drop(columns=["Treatment_Success"])
    y = df["Treatment_Success"]
    _, X_test, _, y_test = train_test_split(X, y, test_size=0.2, stratify=y, random_state=42)

    model = joblib.load(MODEL_FILE)
    preds = model.predict(X_test)
    print(classification_report(y_test, preds))


if __name__ == "__main__":
    main()

