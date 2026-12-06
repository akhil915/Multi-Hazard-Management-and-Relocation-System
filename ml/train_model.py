"""
ML Risk Engine Trainer for SIH26191
Intelligent Hazard-Based Risk Assessment Model
Uses Random Forest Regressor with Feature Scaling & Explainability
"""

import os
import json
import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestRegressor, GradientBoostingRegressor
from sklearn.model_selection import train_test_split
from sklearn.metrics import mean_squared_error, r2_score, mean_absolute_error
from sklearn.preprocessing import StandardScaler
import joblib

FEATURE_NAMES = [
    "rainfall",
    "river_level",
    "slope",
    "distance_to_river",
    "historical_flood_count",
    "historical_landslide_count",
    "elevation",
    "soil_saturation_index"
]

def generate_training_data(n_samples=3000, random_seed=42):
    """
    Generates a physically consistent synthetic training distribution 
    representing Indian mountainous river valleys and floodplains.
    Clearly marked as synthetic/demo reference data.
    """
    np.random.seed(random_seed)
    
    # Feature distributions
    rainfall = np.random.uniform(20.0, 380.0, n_samples)          # mm (24h)
    river_level = np.random.uniform(1.0, 10.0, n_samples)          # meters
    slope = np.random.uniform(0.5, 48.0, n_samples)                # degrees
    distance_to_river = np.random.uniform(0.05, 4.0, n_samples)    # km
    historical_floods = np.random.poisson(lam=4.0, size=n_samples) # count
    historical_landslides = np.random.poisson(lam=3.5, size=n_samples)
    elevation = np.random.uniform(10.0, 3200.0, n_samples)         # meters
    soil_saturation = np.random.uniform(0.2, 1.0, n_samples)       # 0.0 - 1.0
    
    # Physics-informed composite risk formula (non-linear hazard interaction)
    # Flood susceptibility index
    flood_susceptibility = (
        (rainfall / 300.0) * 0.35 +
        (river_level / 8.0) * 0.30 +
        (1.0 / (distance_to_river + 0.2)) * 0.15 +
        (historical_floods / 10.0) * 0.12 +
        (soil_saturation) * 0.08
    )
    
    # Landslide / Debris flow susceptibility index
    landslide_susceptibility = (
        (slope / 45.0) * 0.35 +
        (rainfall / 300.0) * 0.25 +
        (soil_saturation) * 0.20 +
        (historical_landslides / 8.0) * 0.15 +
        (elevation / 3000.0) * 0.05
    )
    
    # Combined Multi-Hazard Score with interaction terms + stochastic environmental noise
    raw_score = 0.55 * flood_susceptibility + 0.45 * landslide_susceptibility
    # Normalize and scale to 0 - 100
    noise = np.random.normal(0, 0.03, n_samples)
    composite_score = np.clip((raw_score + noise) * 85.0 + 5.0, 0.0, 100.0)
    
    df = pd.DataFrame({
        "rainfall": rainfall,
        "river_level": river_level,
        "slope": slope,
        "distance_to_river": distance_to_river,
        "historical_flood_count": historical_floods,
        "historical_landslide_count": historical_landslides,
        "elevation": elevation,
        "soil_saturation_index": soil_saturation,
        "risk_score": composite_score
    })
    
    return df

def train_and_save_model(output_dir="ml"):
    os.makedirs(output_dir, exist_ok=True)
    
    print("Generating physically grounded synthetic dataset (3000 samples)...")
    df = generate_training_data(n_samples=3000)
    
    X = df[FEATURE_NAMES]
    y = df["risk_score"]
    
    X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=42)
    
    scaler = StandardScaler()
    X_train_scaled = scaler.fit_transform(X_train)
    X_test_scaled = scaler.transform(X_test)
    
    print("Training Random Forest Regressor Risk Model...", flush=True)
    model = RandomForestRegressor(
        n_estimators=100,
        max_depth=10,
        min_samples_split=4,
        random_state=42,
        n_jobs=1
    )
    model.fit(X_train_scaled, y_train)
    
    y_pred = model.predict(X_test_scaled)
    r2 = r2_score(y_test, y_pred)
    mae = mean_absolute_error(y_test, y_pred)
    mse = mean_squared_error(y_test, y_pred)
    
    print(f"Model Performance Metrics:", flush=True)
    print(f"  R² Score:  {r2:.4f}", flush=True)
    print(f"  MAE:       {mae:.4f}", flush=True)
    print(f"  RMSE:      {np.sqrt(mse):.4f}", flush=True)
    
    # Extract Feature Importances
    importances = model.feature_importances_
    feat_imp = {feat: float(imp) for feat, imp in zip(FEATURE_NAMES, importances)}
    sorted_feat_imp = dict(sorted(feat_imp.items(), key=lambda item: item[1], reverse=True))
    
    print("\nFeature Importances (Global Explainability):", flush=True)
    for feat, imp in sorted_feat_imp.items():
        print(f"  - {feat:28s}: {imp*100:5.2f}%", flush=True)
        
    model_path = os.path.join(output_dir, "risk_model.joblib")
    scaler_path = os.path.join(output_dir, "feature_scaler.joblib")
    meta_path = os.path.join(output_dir, "model_meta.json")
    
    joblib.dump(model, model_path)
    joblib.dump(scaler, scaler_path)
    
    metadata = {
        "model_name": "Multi-Hazard Random Forest Risk Regressor",
        "features": FEATURE_NAMES,
        "feature_importances": sorted_feat_imp,
        "metrics": {
            "r2_score": round(float(r2), 4),
            "mae": round(float(mae), 4),
            "rmse": round(float(np.sqrt(mse)), 4)
        },
        "score_tiers": {
            "Low": [0, 25],
            "Moderate": [26, 50],
            "High": [51, 75],
            "Critical": [76, 100]
        },
        "data_notice": "DEMO DATA: Trained on physically-grounded synthetic hydrological & geomorphic distribution."
    }
    
    with open(meta_path, "w") as f:
        json.dump(metadata, f, indent=2)
        
    print(f"\nArtifacts saved successfully in '{output_dir}':", flush=True)
    print(f"  - {model_path}", flush=True)
    print(f"  - {scaler_path}", flush=True)
    print(f"  - {meta_path}", flush=True)

if __name__ == "__main__":
    train_and_save_model()
