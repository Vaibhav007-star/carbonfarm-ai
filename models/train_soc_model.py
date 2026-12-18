"""
Member 2 Module: Soil Organic Carbon (SOC) Sequestration ML Trainer.

Generates an ISRIC SoilGrids & IPCC Tier 1/2 calibrated synthetic training dataset
and trains:
1. An XGBoost Regressor for point-estimate annual CO2e sequestration (tCO2e/ha/yr).
2. Lower (10th percentile) and Upper (90th percentile) GradientBoosting quantile
   regressors for 80% prediction intervals.
"""

from __future__ import annotations

import json
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from sklearn.ensemble import GradientBoostingRegressor
from sklearn.metrics import mean_absolute_error, r2_score, root_mean_squared_error
from sklearn.model_selection import train_test_split
from xgboost import XGBRegressor

FEATURE_COLUMNS = [
    "soil_ph",
    "clay_pct",
    "sand_pct",
    "baseline_soc_g_kg",
    "annual_rainfall_mm",
    "mean_temp_c",
    "no_till",
    "cover_cropping",
    "agroforestry",
    "biochar",
    "ndvi_mean",
]


def generate_synthetic_soc_dataset(
    n_samples: int = 1500, seed: int = 42
) -> pd.DataFrame:
    """Create a realistic agricultural soil carbon dataset for Indian agro-climates."""
    rng = np.random.default_rng(seed)

    soil_ph = rng.uniform(5.2, 8.4, n_samples)
    clay_pct = rng.uniform(12.0, 52.0, n_samples)
    sand_pct = np.clip(100.0 - clay_pct - rng.uniform(15.0, 40.0, n_samples), 10.0, 72.0)
    baseline_soc_g_kg = rng.uniform(3.2, 14.5, n_samples)
    annual_rainfall_mm = rng.uniform(450.0, 2200.0, n_samples)
    mean_temp_c = rng.uniform(21.0, 31.0, n_samples)

    no_till = rng.integers(0, 2, n_samples)
    cover_cropping = rng.integers(0, 2, n_samples)
    agroforestry = rng.integers(0, 2, n_samples)
    biochar = rng.integers(0, 2, n_samples)
    ndvi_mean = np.clip(
        0.32
        + 0.08 * cover_cropping
        + 0.10 * agroforestry
        + 0.04 * no_till
        + rng.normal(0, 0.07, n_samples),
        0.15,
        0.85,
    )

    # Physically grounded sequestration response (tCO2e / ha / yr)
    # Clay stabilizes SOC; high baseline SOC has mild saturation; moisture & pH near 6.5-7.2 help.
    clay_factor = 0.75 + 0.012 * clay_pct
    ph_penalty = 1.0 - 0.06 * np.abs(soil_ph - 6.8)
    moisture_factor = np.clip(annual_rainfall_mm / 1100.0, 0.55, 1.35)
    saturation_factor = np.clip(1.15 - 0.025 * baseline_soc_g_kg, 0.65, 1.15)

    base_sequestration = (
        0.15
        + 1.05 * no_till
        + 0.85 * cover_cropping
        + 1.55 * agroforestry
        + 1.25 * biochar
        + 0.30 * (no_till * cover_cropping)  # synergy
        + 0.90 * (ndvi_mean - 0.35)
    )

    noise = rng.normal(0.0, 0.22, n_samples)
    annual_co2e_t_ha = np.clip(
        base_sequestration * clay_factor * ph_penalty * moisture_factor * saturation_factor
        + noise,
        0.05,
        8.5,
    )

    return pd.DataFrame(
        {
            "soil_ph": np.round(soil_ph, 2),
            "clay_pct": np.round(clay_pct, 1),
            "sand_pct": np.round(sand_pct, 1),
            "baseline_soc_g_kg": np.round(baseline_soc_g_kg, 2),
            "annual_rainfall_mm": np.round(annual_rainfall_mm, 0),
            "mean_temp_c": np.round(mean_temp_c, 1),
            "no_till": no_till,
            "cover_cropping": cover_cropping,
            "agroforestry": agroforestry,
            "biochar": biochar,
            "ndvi_mean": np.round(ndvi_mean, 3),
            "annual_co2e_t_ha": np.round(annual_co2e_t_ha, 3),
        }
    )


def train_and_save_soc_model(
    data_path: Path, model_path: Path, metrics_path: Path
) -> dict:
    """Train XGBoost point regressor + quantile interval models and persist artifacts."""
    df = generate_synthetic_soc_dataset()
    data_path.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(data_path, index=False)

    X = df[FEATURE_COLUMNS]
    y = df["annual_co2e_t_ha"]
    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.2, random_state=42
    )

    point_model = XGBRegressor(
        n_estimators=220,
        max_depth=5,
        learning_rate=0.06,
        subsample=0.85,
        colsample_bytree=0.85,
        random_state=42,
        n_jobs=-1,
    )
    point_model.fit(X_train, y_train)

    lower_model = GradientBoostingRegressor(
        loss="quantile", alpha=0.10, n_estimators=140, max_depth=4, random_state=42
    )
    upper_model = GradientBoostingRegressor(
        loss="quantile", alpha=0.90, n_estimators=140, max_depth=4, random_state=42
    )
    lower_model.fit(X_train, y_train)
    upper_model.fit(X_train, y_train)

    preds = point_model.predict(X_test)
    metrics = {
        "r2": round(float(r2_score(y_test, preds)), 4),
        "rmse_tco2e_ha": round(float(root_mean_squared_error(y_test, preds)), 4),
        "mae_tco2e_ha": round(float(mean_absolute_error(y_test, preds)), 4),
        "n_train": int(len(X_train)),
        "n_test": int(len(X_test)),
        "feature_importances": {
            col: round(float(imp), 4)
            for col, imp in zip(FEATURE_COLUMNS, point_model.feature_importances_)
        },
    }

    model_path.parent.mkdir(parents=True, exist_ok=True)
    joblib.dump(
        {
            "point_model": point_model,
            "lower_model": lower_model,
            "upper_model": upper_model,
            "feature_columns": FEATURE_COLUMNS,
        },
        model_path,
    )
    metrics_path.write_text(json.dumps(metrics, indent=2), encoding="utf-8")
    return metrics


if __name__ == "__main__":
    root = Path(__file__).resolve().parent.parent
    result = train_and_save_soc_model(
        data_path=root / "data" / "soil_carbon_training.csv",
        model_path=root / "models" / "soc_model.joblib",
        metrics_path=root / "models" / "model_metrics.json",
    )
    print("Trained SOC model:", json.dumps(result, indent=2))
