import json
import random
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, List, Tuple

import joblib
import numpy as np
import pandas as pd
from sklearn.metrics import accuracy_score, confusion_matrix, f1_score, roc_auc_score


def set_global_seed(seed: int = 42) -> None:
    """Seed python, numpy, and random for reproducibility."""
    random.seed(seed)
    np.random.seed(seed)


def ensure_directory(path: Path) -> None:
    """Create parent directory if it does not exist."""
    path.parent.mkdir(parents=True, exist_ok=True)


def save_json(payload: Dict, destination: Path) -> None:
    ensure_directory(destination)
    destination.write_text(json.dumps(payload, indent=2))


def save_dataframe(df: pd.DataFrame, destination: Path) -> None:
    ensure_directory(destination)
    df.to_csv(destination, index=False)


def evaluate_classification(
    y_true: np.ndarray, y_pred: np.ndarray, y_prob: np.ndarray
) -> Dict[str, float]:
    """Return the key metrics for model comparison."""
    return {
        "accuracy": float(accuracy_score(y_true, y_pred)),
        "f1_score": float(f1_score(y_true, y_pred)),
        "roc_auc": float(roc_auc_score(y_true, y_prob)),
    }


def pretty_confusion_matrix(y_true: np.ndarray, y_pred: np.ndarray) -> List[List[int]]:
    """Confusion matrix formatted for JSON serialization."""
    return confusion_matrix(y_true, y_pred).tolist()


def generate_synthetic_dataset(
    n_samples: int = 850, seed: int = 42
) -> pd.DataFrame:
    """Create a realistic plantar wart dataset with rich clinical context."""
    rng = np.random.default_rng(seed)
    genders = ["Male", "Female", "Other"]
    immune_statuses = ["Normal", "Compromised"]
    wart_types = ["Plantar", "Mosaic", "Common", "Other"]
    locations = ["Heel", "Toe", "Forefoot", "Multiple"]
    treatment_types = ["Cryotherapy", "Salicylic Acid", "Laser", "Immunotherapy"]

    rows = []
    for idx in range(1, n_samples + 1):
        age = rng.integers(8, 80)
        gender = rng.choice(genders, p=[0.48, 0.48, 0.04])
        athlete = rng.integers(0, 2)
        diabetes = rng.integers(0, 2)
        immune_status = rng.choice(immune_statuses, p=[0.7, 0.3])
        immunocompromised = 1 if immune_status == "Compromised" else 0

        pain_score = rng.integers(0, 11)
        adherence_score = rng.integers(2, 11)
        wart_type = rng.choice(wart_types, p=[0.5, 0.15, 0.25, 0.1])
        location = rng.choice(locations, p=[0.4, 0.25, 0.2, 0.15])
        wart_size = float(max(1.0, np.round(rng.normal(6, 2), 2)))
        wart_count = int(max(1, rng.poisson(3)))
        duration_weeks = int(max(1, rng.normal(18, 8)))
        mosaic_flag = 1 if wart_type == "Mosaic" else int(rng.random() < 0.1)

        prior_sal = rng.integers(0, 2)
        prior_cryo = rng.integers(0, 2)
        prior_laser = rng.integers(0, 2)
        prior_immuno = rng.integers(0, 2)
        treatment = rng.choice(treatment_types, p=[0.35, 0.35, 0.15, 0.15])
        sessions = int(max(1, rng.normal(4, 1.5)))

        # Latent probability for treatment outcome
        base_prob = 0.58
        base_prob += 0.03 * athlete
        base_prob -= 0.02 * diabetes
        base_prob -= 0.035 * immunocompromised
        base_prob -= 0.015 * (pain_score - 4)
        base_prob += 0.02 * (adherence_score - 5)
        base_prob -= 0.012 * (wart_size - 5)
        base_prob -= 0.006 * (wart_count - 3)
        base_prob -= 0.002 * (duration_weeks - 15)
        base_prob -= 0.03 * mosaic_flag
        base_prob += 0.03 if treatment in ("Laser", "Immunotherapy") else 0
        base_prob += 0.01 * (sessions - 3)
        base_prob = float(min(max(base_prob, 0.05), 0.97))
        outcome = int(rng.random() < base_prob)

        risk_index = (
            pain_score / 4
            + diabetes * 1.2
            + immunocompromised * 1.4
            + mosaic_flag
            + (wart_count > 4)
        )

        recovery_noise = rng.normal(0, 1.5)
        recovery_time = (
            max(
                2,
                (duration_weeks / 4)
                + (10 - adherence_score) * 0.6
                + pain_score * 0.3
                + (wart_size - 5) * 0.4
                - outcome * 2
                + recovery_noise,
            )
        )
        recurrence_prob = min(0.85, 0.1 + 0.12 * risk_index - 0.05 * athlete)
        recurrence = int(rng.random() < recurrence_prob)

        rows.append(
            {
                "Patient_ID": f"P{idx:04d}",
                "Age": int(age),
                "Gender": gender,
                "Athlete": int(athlete),
                "Diabetes": int(diabetes),
                "Immune_Status": immune_status,
                "Immunocompromised": int(immunocompromised),
                "Pain_Score": int(pain_score),
                "Adherence_Score": int(adherence_score),
                "Wart_Type": wart_type,
                "Location": location,
                "Wart_Size_mm": wart_size,
                "Wart_Count": wart_count,
                "Duration_Weeks": duration_weeks,
                "Mosaic": int(mosaic_flag),
                "Prior_Salicylic": int(prior_sal),
                "Prior_Cryotherapy": int(prior_cryo),
                "Prior_Laser": int(prior_laser),
                "Prior_Immunotherapy": int(prior_immuno),
                "Treatment": treatment,
                "Sessions": sessions,
                "Outcome": int(outcome),
                "Recovery_Time_weeks": float(round(recovery_time, 2)),
                "Recurrence": int(recurrence),
            }
        )

    return pd.DataFrame(rows)


@dataclass
class FeatureArtifacts:
    label_encoders: Dict[str, Dict[str, int]]
    scaler_path: Path
    feature_columns: List[str]

    def save(self, destination: Path) -> None:
        ensure_directory(destination)
        payload = {
            "label_encoders": self.label_encoders,
            "scaler_path": str(self.scaler_path),
            "feature_columns": self.feature_columns,
        }
        destination.write_text(json.dumps(payload, indent=2))


def load_joblib(path: Path):
    return joblib.load(path)


def dump_joblib(obj, path: Path) -> None:
    ensure_directory(path)
    joblib.dump(obj, path)

