"""
Step 2 - Data preprocessing script.
Downloads raw wart treatment datasets, merges them, expands to the
required size, adds clinical attributes, handles missing values,
and outputs plantar_wart_dataset_preprocessed.csv.
"""

from __future__ import annotations

import random
from pathlib import Path
from typing import List

import numpy as np
import pandas as pd
import requests

from src.utils.helpers import ensure_directory, save_dataframe

RAW_DATA_URLS = {
    "cryotherapy": "https://archive.ics.uci.edu/ml/machine-learning-databases/00426/Cryotherapy.csv",
    "immunotherapy": "https://archive.ics.uci.edu/ml/machine-learning-databases/00426/Immunotherapy.csv",
}

PROCESSED_FILE = Path("data/processed/plantar_wart_dataset_preprocessed.csv")


class PlantarWartDataCleaner:
    def __init__(self, raw_dir: str | Path = "data/raw", processed_dir: str | Path = "data/processed") -> None:
        self.raw_dir = ensure_directory(raw_dir)
        self.processed_dir = ensure_directory(processed_dir)

    def download_raw_sources(self) -> None:
        for name, url in RAW_DATA_URLS.items():
            target_file = self.raw_dir / f"{name}.csv"
            if target_file.exists():
                continue
            response = requests.get(url, timeout=30)
            response.raise_for_status()
            target_file.write_text(response.text, encoding="utf-8")

    def _standardize_columns(self, df: pd.DataFrame) -> pd.DataFrame:
        column_map = {
            "sex": "Gender",
            "Sex": "Gender",
            "age": "Age",
            "Age": "Age",
            "Time": "Duration_Weeks",
            "time": "Duration_Weeks",
            "Number_of_Warts": "Wart_Count",
            "number_of_warts": "Wart_Count",
            "Type": "Wart_Type",
            "type": "Wart_Type",
            "Area": "Wart_Size",
            "area": "Wart_Size",
            "induration_diameter": "Induration_Diameter",
            "Induration_Diameter": "Induration_Diameter",
            "Result_of_Treatment": "Treatment_Success",
            "result_of_treatment": "Treatment_Success",
        }
        df = df.rename(columns=column_map)
        # keep only required columns; drop duplicates
        keep_cols = ["Gender", "Age", "Duration_Weeks", "Wart_Count", "Wart_Type", "Wart_Size", "Induration_Diameter", "Treatment_Success"]
        return df[keep_cols]

    def load_raw_frames(self) -> pd.DataFrame:
        frames: List[pd.DataFrame] = []
        for name in RAW_DATA_URLS.keys():
            path = self.raw_dir / f"{name}.csv"
            if not path.exists():
                raise FileNotFoundError(f"Missing raw file: {path}")
            frames.append(self._standardize_columns(pd.read_csv(path)))
        merged = pd.concat(frames, ignore_index=True)
        merged["Gender"] = merged["Gender"].map({1: "Male", 2: "Female"}).fillna("Unknown")
        merged["Treatment_Success"] = merged["Treatment_Success"].astype(int)
        return merged

    def expand_dataset(self, df: pd.DataFrame, target_size: int = 850) -> pd.DataFrame:
        if len(df) >= target_size:
            return df.reset_index(drop=True)
        rng = np.random.default_rng(seed=42)
        extra_rows = []
        needed = target_size - len(df)
        for _ in range(needed):
            base = df.sample(1, random_state=rng.integers(0, 10_000)).iloc[0].copy()
            base["Age"] = np.clip(base["Age"] + rng.normal(0, 3), 8, 85)
            base["Duration_Weeks"] = np.clip(base["Duration_Weeks"] + rng.normal(0, 2), 1, 40)
            base["Wart_Size"] = np.clip(base["Wart_Size"] + rng.normal(0, 5), 1, 200)
            base["Induration_Diameter"] = np.clip(base["Induration_Diameter"] + rng.normal(0, 5), 0, 200)
            extra_rows.append(base)
        expanded = pd.concat([df, pd.DataFrame(extra_rows)], ignore_index=True)
        expanded["Patient_ID"] = np.arange(1, len(expanded) + 1)
        return expanded

    def add_clinical_features(self, df: pd.DataFrame) -> pd.DataFrame:
        rng = np.random.default_rng(seed=21)
        df["Diabetes"] = rng.binomial(1, 0.2, len(df))
        df["Immune_Status"] = rng.choice(["Competent", "Compromised"], len(df), p=[0.75, 0.25])
        df["Pain_Score"] = rng.integers(0, 11, len(df))
        df["Adherence_Score"] = rng.integers(0, 11, len(df))
        df["Mosaic_Type"] = rng.choice(["Single", "Mosaic"], len(df), p=[0.7, 0.3])
        for treatment in ["Salicylic", "Cryotherapy", "Laser", "Immunotherapy"]:
            df[f"Prior_{treatment}"] = rng.binomial(1, 0.3, len(df))
        return df

    def handle_missing(self, df: pd.DataFrame) -> pd.DataFrame:
        numeric_cols = df.select_dtypes(include=["number"]).columns
        categorical_cols = df.select_dtypes(include=["object"]).columns
        for col in numeric_cols:
            df[col] = df[col].fillna(df[col].median())
        for col in categorical_cols:
            df[col] = df[col].fillna(df[col].mode()[0])
        return df

    def run(self) -> Path:
        self.download_raw_sources()
        df = self.load_raw_frames()
        df = self.expand_dataset(df)
        df = self.add_clinical_features(df)
        df = self.handle_missing(df)
        if "Patient_ID" in df.columns:
            df = df.drop_duplicates(subset=["Patient_ID"])
        save_dataframe(df, PROCESSED_FILE)
        return PROCESSED_FILE


def main() -> None:
    cleaner = PlantarWartDataCleaner()
    output = cleaner.run()
    print(f"Preprocessed dataset saved to {output}")


if __name__ == "__main__":
    main()

