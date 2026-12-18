"""
CarbonFarm FastAPI Backend with Server-Sent Events (SSE) for live LangGraph streaming.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field
from sse_starlette.sse import EventSourceResponse

from agents.graph import run_farm_analysis, stream_farm_analysis
from agents.llm_client import get_llm_status
from agents.policy_rag_agent import evaluate_policy_and_payout
from agents.soil_ml_agent import predict_practice_sequestration
from agents.state import PracticeConfig

ROOT_DIR = Path(__file__).resolve().parent.parent
FARMS_GEOJSON_PATH = ROOT_DIR / "data" / "sample_farms.geojson"
METRICS_PATH = ROOT_DIR / "models" / "model_metrics.json"
FRONTEND_DIST_DIR = ROOT_DIR / "frontend" / "dist"

app = FastAPI(
    title="CarbonFarm Multi-Agent AI API",
    description="LangGraph 4-Agent Soil Carbon & Revenue Intelligence for Indian Smallholders",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


class AnalyzeRequest(BaseModel):
    farm_id: str
    practices: PracticeConfig = Field(default_factory=PracticeConfig)
    farmer_query: str = "How much carbon credit revenue can I earn over 5 years?"
    date_range: tuple[str, str] = ("2025-01-01", "2025-12-31")
    custom_area_ha: float | None = Field(default=None, ge=0.2, le=50.0)


class WhatIfRequest(BaseModel):
    farm_id: str
    practices: PracticeConfig
    ndvi_mean: float = 0.45
    crop_burning_detected: bool = False
    ndwi_mean: float = 0.10
    custom_area_ha: float | None = None


def _load_farms_geojson() -> dict[str, Any]:
    if not FARMS_GEOJSON_PATH.exists():
        raise HTTPException(
            status_code=500,
            detail="sample_farms.geojson not found. Run scripts/setup_data_and_rag.py.",
        )
    return json.loads(FARMS_GEOJSON_PATH.read_text(encoding="utf-8"))


def _get_farm_feature(farm_id: str) -> dict[str, Any]:
    geojson = _load_farms_geojson()
    for feature in geojson.get("features", []):
        if feature.get("properties", {}).get("farm_id") == farm_id:
            return feature
    raise HTTPException(status_code=404, detail=f"Farm '{farm_id}' not found.")


def _build_initial_state(req: AnalyzeRequest) -> dict[str, Any]:
    feature = _get_farm_feature(req.farm_id)
    props = dict(feature["properties"])
    if req.custom_area_ha is not None:
        props["area_ha"] = req.custom_area_ha

    return {
        "farm_id": req.farm_id,
        "farm_geojson": feature["geometry"],
        "farm_metadata": props,
        "date_range": req.date_range,
        "proposed_practices": req.practices.model_dump(),
        "farmer_query": req.farmer_query,
        "trace_logs": [],
    }


@app.get("/api/health")
def health() -> dict[str, Any]:
    metrics = {}
    if METRICS_PATH.exists():
        metrics = json.loads(METRICS_PATH.read_text(encoding="utf-8"))
    return {
        "status": "ok",
        "llm_provider": get_llm_status(),
        "model_metrics": metrics,
    }


@app.get("/api/farms")
def list_farms() -> dict[str, Any]:
    return _load_farms_geojson()


@app.post("/api/analyze")
def analyze_farm(req: AnalyzeRequest) -> dict[str, Any]:
    initial_state = _build_initial_state(req)
    return run_farm_analysis(initial_state)


@app.post("/api/analyze/stream")
async def analyze_farm_stream(req: AnalyzeRequest) -> EventSourceResponse:
    initial_state = _build_initial_state(req)

    async def event_generator():
        yield {
            "event": "start",
            "data": json.dumps({"farm_id": req.farm_id, "status": "started"}),
        }
        for update in stream_farm_analysis(initial_state):
            for node_name, node_payload in update.items():
                yield {
                    "event": "node_update",
                    "data": json.dumps({"node": node_name, "payload": node_payload}),
                }
        yield {"event": "done", "data": json.dumps({"status": "completed"})}

    return EventSourceResponse(event_generator())


@app.post("/api/what-if")
def simulate_what_if(req: WhatIfRequest) -> dict[str, Any]:
    feature = _get_farm_feature(req.farm_id)
    props = dict(feature["properties"])
    area_ha = req.custom_area_ha if req.custom_area_ha is not None else float(props["area_ha"])
    practices_dict = req.practices.model_dump()

    soil_proj = predict_practice_sequestration(
        farm_metadata=props,
        ndvi_mean=req.ndvi_mean,
        practices=practices_dict,
        area_ha=area_ha,
    )
    audit = evaluate_policy_and_payout(
        farm_metadata=props,
        satellite_result={
            "crop_burning_detected": req.crop_burning_detected,
            "ndwi_mean": req.ndwi_mean,
        },
        soil_ml_result=soil_proj.model_dump(),
        practices=practices_dict,
    )
    return {
        "soil_ml_result": soil_proj.model_dump(),
        "policy_audit_result": audit.model_dump(),
    }


if FRONTEND_DIST_DIR.exists():
    assets_dir = FRONTEND_DIST_DIR / "assets"
    if assets_dir.exists():
        app.mount("/assets", StaticFiles(directory=assets_dir), name="assets")

    @app.get("/{full_path:path}")
    def serve_spa(full_path: str):
        candidate = FRONTEND_DIST_DIR / full_path
        if full_path and candidate.exists() and candidate.is_file():
            return FileResponse(candidate)
        return FileResponse(FRONTEND_DIST_DIR / "index.html")
