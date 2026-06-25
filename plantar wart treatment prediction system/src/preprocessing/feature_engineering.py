"""
Step 3 - Feature engineering script.
Loads the preprocessed dataset, adds engineered attributes,
encodes categoricals, scales numerics, and exports the
plantar_wart_dataset_featured.csv file alongside encoder metadata.
"""

from __future__ import annotations

from pathlib import Path
from typing import Dict, List

import joblib
import numpy as np
import pandas as pd
from sklearn.preprocessing import LabelEncoder, StandardScaler

from src.utils.helpers import ensure_directory, save_dataframe

INPUT_FILE = Path("data/processed/plantar_wart_dataset_preprocessed.csv")
FEATURED_FILE = Path("data/processed/plantar_wart_dataset_featured.csv")
UNSCALED_FILE = Path("data/processed/plantar_wart_dataset_featured_unscaled.csv")
METADATA_DIR = Path("src/models/artifacts")


class FeatureEngineer:
    def __init__(self, input_path: Path = INPUT_FILE):
        if not input_path.exists():
            raise FileNotFoundError("Preprocessed dataset missing. Run data_cleaning.py first.")
        self.df = pd.read_csv(input_path)
        self.label_encoders: Dict[str, LabelEncoder] = {}
        self.scaler = StandardScaler()
        self.numeric_columns: List[str] = []

    def duration_category(self) -> None:
        bins = [0, 10, 20, np.inf]
        labels = ["Short-term", "Medium-term", "Long-term"]
        self.df["Duration_Category"] = pd.cut(self.df["Duration_Weeks"], bins=bins, labels=labels, include_lowest=True)

    def risk_index(self) -> None:
        immune_flag = self.df["Immune_Status"].apply(lambda x: 1 if x == "Compromised" else 0)
        self.df["Risk_Index"] = self.df["Pain_Score"] + self.df["Diabetes"] + immune_flag
        self.df["Recurrence_Risk_Label"] = self.df["Risk_Index"].apply(self._risk_bucket)

    @staticmethod
    def _risk_bucket(value: int) -> str:
        if value >= 2:
            return "High"
        if value == 1:
            return "Medium"
        return "Low"

    def treatment_intensity_score(self) -> None:
        prior_cols = [col for col in self.df.columns if col.startswith("Prior_")]
        self.df["Treatment_Intensity_Score"] = self.df[prior_cols].sum(axis=1)

    def encode_categoricals(self) -> None:
        categorical_cols = self.df.select_dtypes(include="object").columns
        for col in categorical_cols:
            encoder = LabelEncoder()
            self.df[col] = encoder.fit_transform(self.df[col])
            self.label_encoders[col] = encoder

    def scale_numerics(self) -> None:
        numeric_cols = self.df.select_dtypes(include=["int64", "float64"]).columns
        # Keep target column untouched
        numeric_cols = [col for col in numeric_cols if col != "Treatment_Success"]
        self.numeric_columns = numeric_cols
        self.df[numeric_cols] = self.scaler.fit_transform(self.df[numeric_cols])

    def persist_metadata(self) -> None:
        ensure_directory(METADATA_DIR)
        joblib.dump(self.label_encoders, METADATA_DIR / "label_encoders.pkl")
        joblib.dump({"scaler": self.scaler, "numeric_columns": self.numeric_columns}, METADATA_DIR / "scaler.pkl")
        feature_list = {"features": [col for col in self.df.columns if col != "Treatment_Success"]}
        joblib.dump(feature_list, METADATA_DIR / "feature_list.pkl")

    def run(self) -> Path:
        self.duration_category()
        self.risk_index()
        self.treatment_intensity_score()
        self.encode_categoricals()
        save_dataframe(self.df.copy(), UNSCALED_FILE)
        self.scale_numerics()
        save_dataframe(self.df, FEATURED_FILE)
        self.persist_metadata()
        return FEATURED_FILE


def main() -> None:
    engineer = FeatureEngineer()
    output = engineer.run()
    print(f"Featured dataset saved to {output}")


if __name__ == "__main__":
    main()

