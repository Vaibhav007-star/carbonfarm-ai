"""FastAPI endpoint & SSE streaming tests."""

from fastapi.testclient import TestClient

from api.main import app

client = TestClient(app)


def test_health_and_farms():
    h = client.get("/api/health")
    assert h.status_code == 200
    assert h.json()["status"] == "ok"

    f = client.get("/api/farms")
    assert f.status_code == 200
    assert len(f.json()["features"]) >= 6


def test_what_if_endpoint():
    resp = client.post(
        "/api/what-if",
        json={
            "farm_id": "IN-MH-002",
            "practices": {
                "no_till": True,
                "cover_cropping": True,
                "agroforestry": True,
                "biochar": False,
                "horizon_years": 5,
                "carbon_price_usd": 20.0,
            },
        },
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["policy_audit_result"]["verdict"] == "PASS"
    assert body["policy_audit_result"]["estimated_net_inr"] > 0


def test_analyze_stream_sse(monkeypatch):
    monkeypatch.setenv("LLM_PROVIDER", "offline")
    monkeypatch.setenv("SENTINEL_MODE", "simulator")

    resp = client.post(
        "/api/analyze/stream",
        json={
            "farm_id": "IN-MP-003",
            "practices": {
                "no_till": True,
                "cover_cropping": True,
                "agroforestry": False,
                "biochar": False,
                "horizon_years": 5,
                "carbon_price_usd": 18.0,
            },
        },
    )
    assert resp.status_code == 200
    text = resp.text
    assert "satellite_agent" in text
    assert "soil_ml_agent" in text
    assert "policy_rag_agent" in text
    assert "orchestrator_agent" in text
