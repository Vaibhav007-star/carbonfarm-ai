"""
Shared LangGraph FarmState and Pydantic Structured Output Schemas.
"""

from __future__ import annotations

import operator
from typing import Annotated, Any, Literal, TypedDict

from pydantic import BaseModel, Field


class PracticeConfig(BaseModel):
    no_till: bool = True
    cover_cropping: bool = True
    agroforestry: bool = False
    biochar: bool = False
    horizon_years: int = Field(default=5, ge=1, le=10)
    carbon_price_usd: float = Field(default=18.0, ge=5.0, le=60.0)


class SatelliteAnalysis(BaseModel):
    ndvi_mean: float
    ndwi_mean: float
    vegetation_health_score: float = Field(ge=0.0, le=100.0)
    land_cover_class: Literal[
        "Healthy Cover Crop",
        "Moderate Cropland",
        "Sparse / Bare Soil",
        "Burn Scar / Stubble Burning",
    ]
    crop_burning_detected: bool
    burn_severity: Literal["None", "Low", "High"]
    monthly_ndvi_trend: list[dict[str, Any]]
    data_source: str
    summary: str


class SoilCarbonProjection(BaseModel):
    baseline_annual_tco2e_ha: float
    projected_annual_tco2e_ha: float
    delta_annual_tco2e_ha: float
    total_horizon_tco2e: float
    ci_low_tco2e: float
    ci_high_tco2e: float
    yearly_breakdown: list[dict[str, Any]]
    summary: str


class PolicyAuditResult(BaseModel):
    eligible: bool
    verdict: Literal["PASS", "FAIL"]
    standard_matched: str
    reasons: list[str]
    required_verification_steps: list[str]
    gross_tco2e: float
    buffer_pool_pct: float
    mrv_fee_pct: float
    net_issuable_tco2e: float
    estimated_net_inr: float
    estimated_annual_inr: float
    retrieved_citations: list[dict[str, str]]


class WhatIfScenario(BaseModel):
    scenario_name: str
    practices: dict[str, bool]
    annual_tco2e_ha: float
    net_horizon_inr: float
    eligible: bool


class OrchestratorReport(BaseModel):
    executive_summary: str
    conflict_detected: bool
    conflict_details: str | None = None
    recommended_actions: list[str]
    what_if_scenarios: list[WhatIfScenario]
    llm_provider_used: str


class FarmState(TypedDict, total=False):
    farm_id: str
    farm_geojson: dict[str, Any]
    farm_metadata: dict[str, Any]
    date_range: tuple[str, str]
    proposed_practices: dict[str, Any]
    farmer_query: str

    satellite_result: dict[str, Any]
    soil_ml_result: dict[str, Any]
    policy_audit_result: dict[str, Any]
    orchestrator_report: dict[str, Any]

    eligibility_conflict: bool
    trace_logs: Annotated[list[dict[str, Any]], operator.add]
