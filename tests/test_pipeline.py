"""Automated tests for data pipeline, XGBoost SOC model, and ChromaDB RAG store."""

import json
from pathlib import Path

from agents.policy_rag_agent import query_policy_rag
from agents.soil_ml_agent import predict_practice_sequestration

ROOT_DIR = Path(__file__).resolve().parent.parent


def test_sample_farms_geojson_valid():
    path = ROOT_DIR / "data" / "sample_farms.geojson"
    assert path.exists()
    data = json.loads(path.read_text(encoding="utf-8"))
    assert data["type"] == "FeatureCollection"
    assert len(data["features"]) >= 6
    burn_farms = [
        f for f in data["features"] if f["properties"].get("simulated_burn_risk")
    ]
    assert len(burn_farms) >= 1


def test_soc_model_confidence_intervals():
    meta = {
        "soil_ph": 7.2,
        "clay_pct": 32.0,
        "sand_pct": 35.0,
        "baseline_soc_g_kg": 6.0,
        "annual_rainfall_mm": 900,
        "mean_temp_c": 25.0,
    }
    proj = predict_practice_sequestration(
        farm_metadata=meta,
        ndvi_mean=0.50,
        practices={
            "no_till": True,
            "cover_cropping": True,
            "agroforestry": False,
            "biochar": False,
            "horizon_years": 5,
        },
        area_ha=2.5,
    )
    assert proj.delta_annual_tco2e_ha > 0.5
    assert proj.ci_low_tco2e <= proj.total_horizon_tco2e <= proj.ci_high_tco2e
    assert len(proj.yearly_breakdown) == 5


def test_rag_policy_retrieval():
    citations = query_policy_rag("Verra VM0042 residue burning buffer pool", n_results=3)
    assert len(citations) >= 1
    combined = " ".join(c["excerpt"].lower() for c in citations)
    assert "verra" in combined or "buffer" in combined or "burning" in combined
