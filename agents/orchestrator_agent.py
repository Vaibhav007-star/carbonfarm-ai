"""
Member 4 Module: Regenerative Agronomist & Orchestrator Agent (`orchestrator_agent`).

Synthesizes outputs from satellite_agent, soil_ml_agent, and policy_rag_agent,
resolves conflicts (e.g., crop burning vs. carbon credit eligibility), runs
"what-if" comparison scenarios, and generates a structured farmer report via
Groq/Ollama or deterministic offline synthesis.
"""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

from pydantic import BaseModel

from agents.llm_client import invoke_structured_or_fallback
from agents.policy_rag_agent import evaluate_policy_and_payout
from agents.soil_ml_agent import predict_practice_sequestration
from agents.state import FarmState, OrchestratorReport, WhatIfScenario


class _LLMNarrative(BaseModel):
    executive_summary: str
    recommended_actions: list[str]


def _run_what_if_scenarios(
    farm_metadata: dict[str, Any],
    satellite_result: dict[str, Any],
    current_practices: dict[str, Any],
) -> list[WhatIfScenario]:
    """Compare 3 standardized regenerative pathways against the farmer's current selection."""
    area_ha = float(farm_metadata.get("area_ha", 2.0))
    ndvi_mean = float(satellite_result.get("ndvi_mean", 0.45))
    horizon = int(current_practices.get("horizon_years", 5))
    price_usd = float(current_practices.get("carbon_price_usd", 18.0))

    configs = [
        (
            "Selected Practices",
            {
                "no_till": bool(current_practices.get("no_till", False)),
                "cover_cropping": bool(current_practices.get("cover_cropping", False)),
                "agroforestry": bool(current_practices.get("agroforestry", False)),
                "biochar": bool(current_practices.get("biochar", False)),
            },
        ),
        (
            "No-Till + Cover Crop",
            {
                "no_till": True,
                "cover_cropping": True,
                "agroforestry": False,
                "biochar": False,
            },
        ),
        (
            "Full Stack (+Agroforestry & Biochar)",
            {
                "no_till": True,
                "cover_cropping": True,
                "agroforestry": True,
                "biochar": True,
            },
        ),
    ]

    scenarios: list[WhatIfScenario] = []
    for label, prac in configs:
        merged = {**prac, "horizon_years": horizon, "carbon_price_usd": price_usd}
        soil_proj = predict_practice_sequestration(farm_metadata, ndvi_mean, merged, area_ha)
        audit = evaluate_policy_and_payout(
            farm_metadata, satellite_result, soil_proj.model_dump(), merged
        )
        scenarios.append(
            WhatIfScenario(
                scenario_name=label,
                practices=prac,
                annual_tco2e_ha=soil_proj.delta_annual_tco2e_ha,
                net_horizon_inr=audit.estimated_net_inr,
                eligible=audit.eligible,
            )
        )
    return scenarios


def orchestrator_agent_node(state: FarmState) -> dict[str, Any]:
    """LangGraph node for final synthesis, conflict resolution, and farmer report."""
    meta = state.get("farm_metadata", {})
    sat = state.get("satellite_result", {})
    soil = state.get("soil_ml_result", {})
    audit = state.get("policy_audit_result", {})
    practices = state.get("proposed_practices", {})
    farmer_query = state.get("farmer_query", "How much carbon revenue can my farm earn?")

    conflict_detected = bool(state.get("eligibility_conflict", False)) or bool(
        sat.get("crop_burning_detected", False)
    )
    conflict_details = None
    if conflict_detected:
        conflict_details = (
            "CONFLICT RESOLVED: Soil ML model projects positive sequestration potential, "
            "but Satellite Agent detected open crop residue burning. Per Verra VM0042 & "
            "India Green Credit Programme rules, eligibility is blocked until 1 clean "
            "no-burn cropping cycle is verified."
        )

    scenarios = _run_what_if_scenarios(meta, sat, practices)

    # Deterministic fallback narrative
    farm_name = meta.get("name", "Smallholder Farm")
    area_ha = meta.get("area_ha", 2.0)
    verdict = audit.get("verdict", "FAIL")
    net_inr = audit.get("estimated_net_inr", 0.0)
    delta_rate = soil.get("delta_annual_tco2e_ha", 0.0)

    if conflict_detected:
        fallback_summary = (
            f"{farm_name} ({area_ha} ha) has strong biophysical sequestration potential "
            f"({delta_rate:.2f} tCO2e/ha/yr), but is currently INELIGIBLE due to satellite-detected "
            f"residue burning. Switching to Happy Seeder / in-situ mulching unlocks an estimated "
            f"INR {scenarios[-1].net_horizon_inr:,.0f} under full regenerative practices."
        )
        fallback_actions = [
            "Stop open stubble burning immediately and adopt Happy Seeder / in-situ residue mulching.",
            "Enroll with a local FPO / KVK aggregator to establish a clean Year-0 baseline.",
            "Add winter cover crops (berseem/moong) to raise NDVI above 0.50 and reduce soil erosion.",
        ]
    else:
        fallback_summary = (
            f"{farm_name} ({area_ha} ha) achieves a {verdict} eligibility verdict under Verra VM0042 "
            f"& India's Green Credit Programme, sequestering {delta_rate:.2f} additional tCO2e/ha/yr "
            f"for an estimated net farmer payout of INR {net_inr:,.0f}."
        )
        fallback_actions = [
            "Register parcel GeoJSON boundary with an FPO aggregator for VM0042 / Green Credit enrollment.",
            "Complete Year-0 composite soil sampling (0-30 cm) to lock in baseline SOC.",
            f"Consider adding Agroforestry & Biochar to boost 5-year payout up to INR {scenarios[-1].net_horizon_inr:,.0f}.",
        ]

    prompt = (
        f"You are an expert Indian Regenerative Agronomist advising smallholder farmer "
        f"{meta.get('farmer_name', 'Farmer')} on {farm_name} ({area_ha} ha in {meta.get('state', 'India')}).\n"
        f"Farmer Question: {farmer_query}\n"
        f"Satellite: {sat.get('summary')}\n"
        f"Soil ML: {soil.get('summary')}\n"
        f"Policy Audit: Verdict={verdict}, Net INR={net_inr}, Reasons={audit.get('reasons')}\n"
        f"Conflict: {conflict_details or 'None'}\n"
        f"Write a concise 2-3 sentence executive_summary and 3 practical recommended_actions."
    )

    narrative, provider_used = invoke_structured_or_fallback(
        prompt=prompt,
        schema=_LLMNarrative,
        fallback_obj=_LLMNarrative(
            executive_summary=fallback_summary,
            recommended_actions=fallback_actions,
        ),
    )

    report = OrchestratorReport(
        executive_summary=narrative.executive_summary,
        conflict_detected=conflict_detected,
        conflict_details=conflict_details,
        recommended_actions=narrative.recommended_actions,
        what_if_scenarios=scenarios,
        llm_provider_used=provider_used,
    )

    trace = {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "agent": "orchestrator_agent",
        "status": "completed",
        "tool_used": f"what_if_simulator + {provider_used}",
        "message": (
            f"Synthesized report ({len(scenarios)} what-if scenarios). "
            f"Conflict detected: {conflict_detected}."
        ),
        "data": {
            "conflict_detected": conflict_detected,
            "llm_provider": provider_used,
        },
    }

    return {
        "orchestrator_report": report.model_dump(),
        "trace_logs": [trace],
    }
