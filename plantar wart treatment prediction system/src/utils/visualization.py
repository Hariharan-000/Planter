from pathlib import Path
from typing import List, Optional

import matplotlib.pyplot as plt
import pandas as pd
import seaborn as sns
from sklearn.metrics import ConfusionMatrixDisplay, RocCurveDisplay

from src.utils.helpers import ensure_directory


class VisualizationSuite:
    def __init__(self, output_dir: str | Path = "results/plots") -> None:
        self.output_dir = ensure_directory(output_dir)

    def correlation_heatmap(self, df: pd.DataFrame, numeric_cols: Optional[List[str]] = None) -> Path:
        corr_df = df[numeric_cols] if numeric_cols else df.select_dtypes(include="number")
        plt.figure(figsize=(10, 8))
        sns.heatmap(corr_df.corr(), annot=False, cmap="coolwarm")
        output_path = self.output_dir / "heatmap.png"
        plt.title("Feature Correlation Heatmap")
        plt.tight_layout()
        plt.savefig(output_path)
        plt.close()
        return output_path

    def risk_index_distribution(self, df: pd.DataFrame, risk_col: str = "Risk_Index") -> Path:
        plt.figure(figsize=(8, 5))
        sns.countplot(x=risk_col, data=df)
        plt.title("Risk Index Distribution")
        output_path = self.output_dir / "risk_distribution.png"
        plt.tight_layout()
        plt.savefig(output_path)
        plt.close()
        return output_path

    def plot_probability_curve(self, probabilities, title: str = "Prediction Probability Curve") -> Path:
        plt.figure(figsize=(8, 5))
        plt.plot(sorted(probabilities), marker="o")
        plt.ylabel("Probability of Success")
        plt.xlabel("Patient (sorted)")
        plt.title(title)
        output_path = self.output_dir / "probability_curve.png"
        plt.tight_layout()
        plt.savefig(output_path)
        plt.close()
        return output_path

    def confusion_matrix(self, estimator, X_test, y_test) -> Path:
        disp = ConfusionMatrixDisplay.from_estimator(estimator, X_test, y_test, cmap="Blues")
        disp.ax_.set_title("Confusion Matrix")
        output_path = self.output_dir / "confusion_matrix.png"
        plt.tight_layout()
        plt.savefig(output_path)
        plt.close()
        return output_path

    def roc_curve(self, estimator, X_test, y_test) -> Path:
        RocCurveDisplay.from_estimator(estimator, X_test, y_test)
        plt.title("ROC Curve")
        output_path = self.output_dir / "roc_curve.png"
        plt.tight_layout()
        plt.savefig(output_path)
        plt.close()
        return output_path

