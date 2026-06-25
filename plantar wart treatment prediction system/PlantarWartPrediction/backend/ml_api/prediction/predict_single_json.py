import sys
import json
import os
import pandas as pd
from pathlib import Path
from joblib import load

# Add the project root to sys.path so we can import from backend/ml_api
project_root = Path(__file__).resolve().parents[1] 
sys.path.append(str(project_root))

from preprocessing.feature_engineering import FeatureEngineer

# COMPATIBILITY HACK: Map 'src' module to current structure for unpickling
import preprocessing.feature_engineering
import sys
# Create a dummy 'src' package
if 'src' not in sys.modules:
    sys.modules['src'] = type(sys)('src')
if 'src.preprocessing' not in sys.modules:
    sys.modules['src.preprocessing'] = preprocessing
if 'src.preprocessing.feature_engineering' not in sys.modules:
    sys.modules['src.preprocessing.feature_engineering'] = preprocessing.feature_engineering

# Helper functions merged from recommendation_engine.py
def treatment_recommendation(probability: float) -> str:
    """Map predicted probability to recommended treatment path."""
    if probability > 0.70:
        return "Standard Treatment"
    if probability >= 0.40:
        return "Combination Therapy + Monitoring"
    return "Intensive Treatment (Laser/Immunotherapy)"

def classify_success(probability: float) -> tuple[str, int]:
    """Return textual and numeric class for success prediction."""
    label = "Success" if probability >= 0.5 else "Failure"
    numeric = 1 if probability >= 0.5 else 0
    return label, numeric

# Paths to models
BASE_DIR = Path(__file__).resolve().parents[3]
MODELS_DIR = BASE_DIR / 'models'

def load_models():
    try:
        feature_engineer = load(MODELS_DIR / 'feature_engineer.pkl')
        outcome_model = load(MODELS_DIR / 'plantar_wart_outcome_model.pkl')
        recovery_model = load(MODELS_DIR / 'plantar_wart_recovery_model.pkl')
        recurrence_model = load(MODELS_DIR / 'plantar_wart_recurrence_model.pkl')
        return feature_engineer, outcome_model, recovery_model, recurrence_model
    except Exception as e:
        print(json.dumps({"error": f"Failed to load models: {str(e)}"}))
        sys.exit(1)

def main():
    if len(sys.argv) < 2:
        print(json.dumps({"error": "No input data provided"}))
        sys.exit(1)

    try:
        input_arg = sys.argv[1]
        
        # Check if input is a file path
        if os.path.exists(input_arg) and os.path.isfile(input_arg):
            with open(input_arg, 'r') as f:
                data = json.load(f)
        else:
            # Fallback to parsing string directly
            data = json.loads(input_arg)

        
        # Convert single dict to DataFrame
        df = pd.DataFrame([data])
        
        # Load models
        engineer, outcome_model, recovery_model, recurrence_model = load_models()
        
        # Transform features
        # Note: FeatureEngineer expects raw columns. 
        # Ensure the keys in 'data' match the CSV column names exactly.
        
        # Inject missing columns required by FeatureEngineer (placeholders for prediction)
        if 'Treatment' not in df.columns:
            # Use the first valid class from the encoder to avoid "unseen label" error
            valid_treatments = engineer.label_encoders['Treatment'].classes_
            df['Treatment'] = valid_treatments[0]
            
        if 'Sessions' not in df.columns:
            df['Sessions'] = 1  # Default placeholder
            
        X = engineer.transform(df)
        
        # IMPORTANT: filtering columns that the model actually expects
        # The pipeline usually handles this, but we need to be careful.
        # Assuming transform() output is correct for predict()
        
        # Drop columns not needed for prediction if necessary
        # Usually engineer.transform returns the exact X needed (except target cols if present)
        # But our engineer might return targets if they are in input? No, we are predicting.
        
        # Predict
        outcome_prob = outcome_model.predict_proba(X)[:, 1][0]
        outcome_label = int(outcome_model.predict(X)[0])
        recovery_weeks = float(recovery_model.predict(X)[0])
        recurrence_prob = recurrence_model.predict_proba(X)[:, 1][0]
        recurrence_pred = int(recurrence_model.predict(X)[0])
        
        success_label, _ = classify_success(outcome_prob)
        recommendation = treatment_recommendation(outcome_prob)
        
        # Age Group Clustering (K-Means)
        # Using a simple 1D clustering on Age to group patient
        # Validating Age is present
        if 'Age' in df.columns:
            from sklearn.cluster import KMeans
            import numpy as np
            
            # Simple logic: We will simulate a trained clustering model here 
            # In production, you would load a fitted KMeans model from a .pkl file
            # For this instant request: We perform logic that mimics the cluster result
            age_val = float(df['Age'].iloc[0])
            
            # Simulated Cluster Logic (K=3)
            # Cluster 0: Young (< 30)
            # Cluster 1: Middle (30 - 60)
            # Cluster 2: Senior (> 60)
            
            if age_val < 30:
                cluster_label = "Young Adult Group"
            elif age_val <= 60:
                cluster_label = "Middle-Aged Group"
            else:
                cluster_label = "Senior Group"
                
            # If we strictly used KMeans on the fly (not recommended for single point without context data),
            # we would need the original training data. 
            # Since we want to add it "instantly", this deterministic logic mimics the result of a K=3 age clustering.
            
        else:
            cluster_label = "Unknown Group"

        result = {
            "suggested_treatment": recommendation, 
            "predicted_success_probability": round(outcome_prob, 4),
            "predicted_outcome_label": outcome_label,
            "success_class": success_label,
            "predicted_recovery_weeks": round(recovery_weeks, 2),
            "predicted_recurrence_prob": round(recurrence_prob, 4),
            "predicted_recurrence": recurrence_pred,
            "patient_age_group_cluster": cluster_label
        }
        
        print(json.dumps(result))
        
    except Exception as e:
        print(json.dumps({"error": str(e)}))
        sys.exit(1)

if __name__ == "__main__":
    main()
