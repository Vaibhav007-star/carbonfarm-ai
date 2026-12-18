"""
Member 2 Module: Soil Carbon Sequestration ML Agent (`soil_ml_agent`).

Loads the trained XGBoost + Quantile Regression SOC model (`models/soc_model.joblib`)
and predicts annual and multi-year CO2-equivalent sequestration (tCO2e) with
80% confidence intervals for baseline vs. proposed regenerative practices.
"""

from __future__ import annotations

from datetime import datetime, timezone
from functools import lru_cache
from pathlib import Path
from typing import Any

import joblib
import pandas as pd

from agents.state import FarmState, SoilCarbonProjection

MODEL_PATH = Path(__file__).resolve().parent.parent / "models" / "soc_model.joblib"


@lru_cache(maxsize=1)
def _load_model_bundle() -> dict[str, Any]:
    if not MODEL_PATH.exists():
        raise FileNotFoundError(
            f"SOC model not found at {MODEL_PATH}. Run scripts/setup_data_and_rag.py first."
        )
    return joblib.load(MODEL_PATH)


def predict_practice_sequestration(
    farm_metadata: dict[str, Any],
    ndvi_mean: float,
    practices: dict[str, Any],
    area_ha: float,
) -> SoilCarbonProjection:
    """Run point + quantile SOC predictions for baseline and proposed practices."""
    bundle = _load_model_bundle()
    feature_cols = bundle["feature_columns"]
    point_model = bundle["point_model"]
    lower_model = bundle["lower_model"]
    upper_model = bundle["upper_model"]

    horizon = int(practices.get("horizon_years", 5))

    base_row = {
        "soil_ph": float(farm_metadata.get("soil_ph", 7.0)),
        "clay_pct": float(farm_metadata.get("clay_pct", 30.0)),
        "sand_pct": float(farm_metadata.get("sand_pct", 35.0)),
        "baseline_soc_g_kg": float(farm_metadata.get("baseline_soc_g_kg", 6.5)),
        "annual_rainfall_mm": float(farm_metadata.get("annual_rainfall_mm", 950.0)),
        "mean_temp_c": float(farm_metadata.get("mean_temp_c", 26.0)),
        "no_till": 0,
        "cover_cropping": 0,
        "agroforestry": 0,
        "biochar": 0,
        "ndvi_mean": float(ndvi_mean),
    }

    proposed_row = {
        **base_row,
        "no_till": int(bool(practices.get("no_till", False))),
        "cover_cropping": int(bool(practices.get("cover_cropping", False))),
        "agroforestry": int(bool(practices.get("agroforestry", False))),
        "biochar": int(bool(practices.get("biochar", False))),
    }

    df_base = pd.DataFrame([base_row])[feature_cols]
    df_prop = pd.DataFrame([proposed_row])[feature_cols]

    baseline_rate = max(0.05, float(point_model.predict(df_base)[0]))
    projected_rate = max(baseline_rate, float(point_model.predict(df_prop)[0]))
    low_rate = max(0.05, min(projected_rate, float(lower_model.predict(df_prop)[0])))
    high_rate = max(projected_rate, float(upper_model.predict(df_prop)[0]))

    # Additionality delta (tCO2e/ha/yr above conventional baseline)
    delta_rate = max(0.0, projected_rate - baseline_rate)
    if not any(
        [
            proposed_row["no_till"],
            proposed_row["cover_cropping"],
            proposed_row["agroforestry"],
            proposed_row["biochar"],
        ]
    ):
        delta_rate = 0.0

    total_horizon = round(delta_rate * area_ha * horizon, 2)
    ci_low = round(max(0.0, (low_rate - baseline_rate)) * area_ha * horizon, 2)
    ci_high = round(max(total_horizon, (high_rate - baseline_rate) * area_ha * horizon), 2)

    yearly_breakdown = []
    for yr in range(1, horizon + 1):
        # Slight biological ramp-up in Year 1 (0.85x) stabilizing by Year 3+
        ramp = 0.85 if yr == 1 else (0.95 if yr == 2 else 1.04)
        yr_tco2e = round(delta_rate * area_ha * ramp, 2)
        cum_tco2e = round(sum(y["annual_tco2e"] for y in yearly_breakdown) + yr_tco2e, 2)
        yearly_breakdown.append(
            {
                "year": f"Year {yr}",
                "annual_tco2e": yr_tco2e,
                "cumulative_tco2e": cum_tco2e,
                "ci_low_cum": round(cum_tco2e * (ci_low / total_horizon) if total_horizon > 0 else 0.0, 2),
                "ci_high_cum": round(cum_tco2e * (ci_high / total_horizon) if total_horizon > 0 else 0.0, 2),
            }
        )

    summary = (
        f"XGBoost SOC model projects {delta_rate:.2f} additional tCO2e/ha/yr "
        f"({total_horizon:.1f} tCO2e total over {horizon} yrs on {area_ha:.1f} ha; "
        f"80% CI: {ci_low:.1f}–{ci_high:.1f} tCO2e)."
    )

    return SoilCarbonProjection(
        baseline_annual_tco2e_ha=round(baseline_rate, 3),
        projected_annual_tco2e_ha=round(projected_rate, 3),
        delta_annual_tco2e_ha=round(delta_rate, 3),
        total_horizon_tco2e=total_horizon,
        ci_low_tco2e=ci_low,
        ci_high_tco2e=ci_high,
        yearly_breakdown=yearly_breakdown,
        summary=summary,
    )


def soil_ml_agent_node(state: FarmState) -> dict[str, Any]:
    """LangGraph node for Soil Carbon Sequestration ML prediction."""
    meta = state.get("farm_metadata", {})
    sat = state.get("satellite_result", {})
    practices = state.get("proposed_practices", {})
    area_ha = float(meta.get("area_ha", 2.0))
    ndvi_mean = float(sat.get("ndvi_mean", 0.45))

    projection = predict_practice_sequestration(
        farm_metadata=meta,
        ndvi_mean=ndvi_mean,
        practices=practices,
        area_ha=area_ha,
    )

    trace = {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "agent": "soil_ml_agent",
        "status": "completed",
        "tool_used": "xgboost_soc_regressor_v1",
        "message": projection.summary,
        "data": {
            "delta_annual_tco2e_ha": projection.delta_annual_tco2e_ha,
            "total_horizon_tco2e": projection.total_horizon_tco2e,
            "ci_low": projection.ci_low_tco2e,
            "ci_high": projection.ci_high_tco2e,
        },
    }

    return {
        "soil_ml_result": projection.model_dump(),
        "trace_logs": [trace],
    }
