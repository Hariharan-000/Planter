import argparse
from pathlib import Path
from typing import Tuple

import pandas as pd

from src.utils.helpers import generate_synthetic_dataset, save_dataframe


def load_or_create_raw_dataset(
    raw_dir: Path, regenerate: bool = False, n_samples: int = 850
) -> pd.DataFrame:
    dataset_path = raw_dir / "plantar_wart_treatment_dataset.csv"
    if regenerate or not dataset_path.exists():
        df = generate_synthetic_dataset(n_samples=n_samples)
        raw_dir.mkdir(parents=True, exist_ok=True)
        df.to_csv(dataset_path, index=False)
        df[df["Treatment"] == "Cryotherapy"].to_csv(
            raw_dir / "cryotherapy.csv", index=False
        )
        df[df["Treatment"] == "Immunotherapy"].to_csv(
            raw_dir / "immunotherapy.csv", index=False
        )
    else:
        df = pd.read_csv(dataset_path)
    return df


def clean_dataset(df: pd.DataFrame) -> Tuple[pd.DataFrame, pd.Series]:
    """Handle missing values and drop non-learning identifiers."""
    df = df.copy()
    patient_ids = df.pop("Patient_ID")

    numeric_columns = df.select_dtypes(include="number").columns
    categorical_columns = [col for col in df.columns if col not in numeric_columns]

    for column in numeric_columns:
        if df[column].isna().any():
            df[column].fillna(df[column].median(), inplace=True)

    for column in categorical_columns:
        if df[column].isna().any():
            df[column].fillna(df[column].mode().iloc[0], inplace=True)

    df = df.drop_duplicates().reset_index(drop=True)
    return df, patient_ids


def main():
    parser = argparse.ArgumentParser(description="Clean plantar wart raw dataset.")
    parser.add_argument("--raw_dir", type=Path, default=Path("data/raw"))
    parser.add_argument("--processed_dir", type=Path, default=Path("data/processed"))
    parser.add_argument(
        "--regenerate",
        action="store_true",
        help="Regenerate synthetic raw dataset even if files exist.",
    )
    parser.add_argument(
        "--samples",
        type=int,
        default=850,
        help="Number of rows to synthesize if regeneration is enabled.",
    )
    args = parser.parse_args()

    df_raw = load_or_create_raw_dataset(
        args.raw_dir, regenerate=args.regenerate, n_samples=args.samples
    )
    df_clean, patient_ids = clean_dataset(df_raw)

    processed_path = args.processed_dir / "plantar_wart_dataset_preprocessed.csv"
    args.processed_dir.mkdir(parents=True, exist_ok=True)
    df_clean.to_csv(processed_path, index=False)

    id_path = args.processed_dir / "patient_ids.csv"
    save_dataframe(pd.DataFrame({"Patient_ID": patient_ids}), id_path)
    print(f"Saved cleaned dataset to {processed_path}")


if __name__ == "__main__":
    main()

