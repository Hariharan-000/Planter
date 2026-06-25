import argparse
from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, List

import joblib
import pandas as pd
from sklearn.preprocessing import LabelEncoder, StandardScaler


def categorize_duration(duration: float) -> str:
    if duration < 10:
        return "Short-term"
    if duration <= 20:
        return "Medium-term"
    return "Long-term"


def recurrence_risk_label(risk_index: float) -> str:
    if risk_index >= 2:
        return "High"
    if risk_index == 1:
        return "Medium"
    return "Low"


@dataclass
class FeatureEngineer:
    categorical_columns: List[str] = field(
        default_factory=lambda: [
            "Gender",
            "Immune_Status",
            "Wart_Type",
            "Location",
            "Treatment",
            "Duration_Category",
            "Recurrence_Risk_Label",
        ]
    )
    numeric_columns: List[str] = field(
        default_factory=lambda: [
            "Age",
            "Pain_Score",
            "Adherence_Score",
            "Wart_Size_mm",
            "Wart_Count",
            "Duration_Weeks",
            "Athlete",
            "Diabetes",
            "Immunocompromised",
            "Mosaic",
            "Sessions",
            "Risk_Index",
            "Treatment_Intensity_Score",
        ]
    )
    label_encoders: Dict[str, LabelEncoder] = field(default_factory=dict)
    scaler: StandardScaler = field(default_factory=StandardScaler)

    def _create_features(self, df: pd.DataFrame) -> pd.DataFrame:
        df = df.copy()
        df["Duration_Category"] = df["Duration_Weeks"].apply(categorize_duration)

        df["Risk_Index"] = (
            df["Pain_Score"]
            + df["Diabetes"]
            + df["Immunocompromised"]
            + df.get("Mosaic", 0)
        )
        treatment_cols = [
            "Prior_Salicylic",
            "Prior_Cryotherapy",
            "Prior_Laser",
            "Prior_Immunotherapy",
        ]
        df["Treatment_Intensity_Score"] = df[treatment_cols].sum(axis=1)
        df["Recurrence_Risk_Label"] = df["Risk_Index"].apply(recurrence_risk_label)
        return df

    def fit(self, df: pd.DataFrame):
        df = self._create_features(df)
        for column in self.categorical_columns:
            encoder = LabelEncoder()
            encoder.fit(df[column].astype(str))
            self.label_encoders[column] = encoder
        self.scaler.fit(df[self.numeric_columns])
        return self

    def transform(self, df: pd.DataFrame) -> pd.DataFrame:
        df = self._create_features(df)
        for column, encoder in self.label_encoders.items():
            df[column] = encoder.transform(df[column].astype(str))
        df[self.numeric_columns] = self.scaler.transform(df[self.numeric_columns])
        return df

    def fit_transform(self, df: pd.DataFrame) -> pd.DataFrame:
        self.fit(df)
        return self.transform(df)

    def save(self, destination: Path) -> None:
        destination.parent.mkdir(parents=True, exist_ok=True)
        joblib.dump(self, destination)


def main():
    parser = argparse.ArgumentParser(description="Feature engineering pipeline.")
    parser.add_argument("--processed_dir", type=Path, default=Path("data/processed"))
    parser.add_argument("--model_dir", type=Path, default=Path("src/models"))
    args = parser.parse_args()

    preprocessed_path = args.processed_dir / "plantar_wart_dataset_preprocessed.csv"
    if not preprocessed_path.exists():
        raise FileNotFoundError(
            f"{preprocessed_path} not found. Run data_cleaning.py first."
        )

    df = pd.read_csv(preprocessed_path)
    engineer = FeatureEngineer()
    featured_df = engineer.fit_transform(df)

    featured_path = args.processed_dir / "plantar_wart_dataset_featured.csv"
    featured_df.to_csv(featured_path, index=False)

    artifact_path = args.model_dir / "feature_engineer.pkl"
    engineer.save(artifact_path)
    print(f"Saved featured dataset to {featured_path}")
    print(f"Feature engineer artifact stored at {artifact_path}")


if __name__ == "__main__":
    main()

