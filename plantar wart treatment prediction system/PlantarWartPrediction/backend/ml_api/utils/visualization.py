from pathlib import Path
from typing import Dict, List, Tuple

import matplotlib.pyplot as plt
import pandas as pd
import seaborn as sns
from sklearn.metrics import roc_curve

from .helpers import ensure_directory


def save_plot(fig, destination: Path) -> None:
    ensure_directory(destination)
    fig.tight_layout()
    fig.savefig(destination, dpi=300)
    plt.close(fig)


def feature_correlation_heatmap(df: pd.DataFrame, destination: Path) -> None:
    corr = df.corr(numeric_only=True)
    fig, ax = plt.subplots(figsize=(10, 8))
    sns.heatmap(corr, ax=ax, cmap="coolwarm", annot=False)
    ax.set_title("Feature Correlation Heatmap")
    save_plot(fig, destination)


def risk_index_distribution(df: pd.DataFrame, destination: Path) -> None:
    fig, ax = plt.subplots(figsize=(8, 5))
    sns.histplot(df["Risk_Index"], kde=True, ax=ax)
    ax.set_title("Risk Index Distribution")
    ax.set_xlabel("Risk Index")
    save_plot(fig, destination)


def prediction_probability_curve(
    y_true, y_proba, destination: Path, model_name: str
) -> None:
    fpr, tpr, _ = roc_curve(y_true, y_proba)
    fig, ax = plt.subplots(figsize=(6, 6))
    ax.plot(fpr, tpr, label=f"{model_name}")
    ax.plot([0, 1], [0, 1], linestyle="--", color="grey")
    ax.set_xlabel("False Positive Rate")
    ax.set_ylabel("True Positive Rate")
    ax.set_title("Prediction Probability Curve (ROC)")
    ax.legend()
    save_plot(fig, destination)


def plot_confusion_matrix(cm, destination: Path, labels: Dict[int, str]) -> None:
    fig, ax = plt.subplots(figsize=(5, 4))
    sns.heatmap(
        cm,
        annot=True,
        fmt="d",
        cmap="Blues",
        xticklabels=[labels[0], labels[1]],
        yticklabels=[labels[0], labels[1]],
        ax=ax,
    )
    ax.set_xlabel("Predicted")
    ax.set_ylabel("Actual")
    ax.set_title("Confusion Matrix")
    save_plot(fig, destination)


def feature_importance_bar(
    importances: List[Tuple[str, float]], destination: Path, title: str
) -> None:
    if not importances:
        return
    sorted_items = sorted(importances, key=lambda item: item[1], reverse=True)
    features, values = zip(*sorted_items)
    fig, ax = plt.subplots(figsize=(8, 6))
    ax.barh(features, values, color="teal")
    ax.invert_yaxis()
    ax.set_xlabel("Importance")
    ax.set_title(title)
    save_plot(fig, destination)

