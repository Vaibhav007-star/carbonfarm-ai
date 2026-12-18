"""End-to-end tests for the 4-agent LangGraph workflow including conflict routing."""

import json
from pathlib import Path

from agents.graph import run_farm_analysis

ROOT_DIR = Path(__file__).resolve().parent.parent


def _load_farm(farm_id: str) -> dict:
    geojson = json.loads(
        (ROOT_DIR / "data" / "sample_farms.geojson").read_text(encoding="utf-8")
    )
    for feat in geojson["features"]:
        if feat["properties"]["farm_id"] == farm_id:
            return feat
    raise AssertionError(f"Missing farm {farm_id}")


def test_eligible_farm_end_to_end(monkeypatch):
    monkeypatch.setenv("LLM_PROVIDER", "offline")
    monkeypatch.setenv("SENTINEL_MODE", "simulator")

    feat = _load_farm("IN-PB-001")
    result = run_farm_analysis(
        {
            "farm_id": "IN-PB-001",
            "farm_geojson": feat["geometry"],
            "farm_metadata": feat["properties"],
            "date_range": ("2025-01-01", "2025-12-31"),
            "proposed_practices": {
                "no_till": True,
                "cover_cropping": True,
                "agroforestry": False,
                "biochar": False,
                "horizon_years": 5,
                "carbon_price_usd": 18.0,
            },
            "farmer_query": "How much can I earn?",
            "trace_logs": [],
        }
    )

    assert len(result["trace_logs"]) == 4
    assert result["satellite_result"]["crop_burning_detected"] is False
    assert result["policy_audit_result"]["verdict"] == "PASS"
    assert result["policy_audit_result"]["estimated_net_inr"] > 0
    assert result["orchestrator_report"]["conflict_detected"] is False


def test_crop_burning_conflict_detection(monkeypatch):
    monkeypatch.setenv("LLM_PROVIDER", "offline")
    monkeypatch.setenv("SENTINEL_MODE", "simulator")

    feat = _load_farm("IN-PB-006")
    result = run_farm_analysis(
        {
            "farm_id": "IN-PB-006",
            "farm_geojson": feat["geometry"],
            "farm_metadata": feat["properties"],
            "date_range": ("2025-01-01", "2025-12-31"),
            "proposed_practices": {
                "no_till": True,
                "cover_cropping": True,
                "agroforestry": True,
                "biochar": False,
                "horizon_years": 5,
                "carbon_price_usd": 18.0,
            },
            "farmer_query": "Am I eligible?",
            "trace_logs": [],
        }
    )

    assert result["satellite_result"]["crop_burning_detected"] is True
    assert result["policy_audit_result"]["verdict"] == "FAIL"
    assert result["policy_audit_result"]["estimated_net_inr"] == 0.0
    assert result["orchestrator_report"]["conflict_detected"] is True
