"""
Recommendation logic for treatment selection based on success probability and risk.
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass
class TreatmentRecommendation:
    probability: float
    recommendation: str
    recurrence_risk: str


def recommendation_from_probability(probability: float) -> str:
    if probability > 0.70:
        return "Standard Treatment"
    if probability >= 0.40:
        return "Combination Therapy + Monitoring"
    return "Intensive Treatment (Laser/Immunotherapy)"


def recurrence_label(risk_index: float) -> str:
    if risk_index >= 2:
        return "High"
    if risk_index >= 1:
        return "Medium"
    return "Low"


def build_recommendation(probability: float, risk_index: float) -> TreatmentRecommendation:
    return TreatmentRecommendation(
        probability=probability,
        recommendation=recommendation_from_probability(probability),
        recurrence_risk=recurrence_label(risk_index),
    )

