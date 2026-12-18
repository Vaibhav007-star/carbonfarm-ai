"""
Member 3 Module: Carbon Market & Policy Auditor Agent (`policy_rag_agent`).

Queries the local ChromaDB vector store (`data/vector_store/`) containing Verra VM0042,
India Green Credit Programme guidelines, and voluntary carbon pricing benchmarks,
then evaluates eligibility and computes net farmer payout in INR.
"""

from __future__ import annotations

import os
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import chromadb

from agents.state import FarmState, PolicyAuditResult
from scripts.setup_data_and_rag import DeterministicNgramEmbedding

VECTOR_STORE_DIR = Path(__file__).resolve().parent.parent / "data" / "vector_store"


def query_policy_rag(query_text: str, n_results: int = 3) -> list[dict[str, str]]:
    """Retrieve relevant policy excerpts from the local ChromaDB store."""
    if not VECTOR_STORE_DIR.exists():
        return [
            {
                "source": "fallback_policy",
                "excerpt": "Verra VM0042 requires additionality, zero residue burning, and a 15-20% buffer pool.",
            }
        ]
    client = chromadb.PersistentClient(path=str(VECTOR_STORE_DIR))
    collection = client.get_collection(
        name="carbon_policy_docs",
        embedding_function=DeterministicNgramEmbedding(),
    )
    results = collection.query(query_texts=[query_text], n_results=n_results)
    docs = results.get("documents", [[]])[0]
    metas = results.get("metadatas", [[]])[0]
    return [
        {
            "source": str(m.get("source", "policy_doc")),
            "excerpt": d[:320].strip() + ("..." if len(d) > 320 else ""),
        }
        for d, m in zip(docs, metas)
    ]


def evaluate_policy_and_payout(
    farm_metadata: dict[str, Any],
    satellite_result: dict[str, Any],
    soil_ml_result: dict[str, Any],
    practices: dict[str, Any],
) -> PolicyAuditResult:
    """Audit carbon credit eligibility and compute net INR revenue after buffer & MRV fees."""
    area_ha = float(farm_metadata.get("area_ha", 2.0))
    horizon = int(practices.get("horizon_years", 5))
    price_usd = float(practices.get("carbon_price_usd", os.getenv("DEFAULT_CARBON_PRICE_USD", 18.0)))
    usd_to_inr = float(os.getenv("USD_TO_INR", 84.5))

    burn_detected = bool(satellite_result.get("crop_burning_detected", False))
    ndwi_mean = float(satellite_result.get("ndwi_mean", 0.10))
    gross_tco2e = float(soil_ml_result.get("total_horizon_tco2e", 0.0))

    active_practices = [
        name
        for key, name in [
            ("no_till", "No-Till"),
            ("cover_cropping", "Cover Cropping"),
            ("agroforestry", "Agroforestry"),
            ("biochar", "Biochar"),
        ]
        if practices.get(key, False)
    ]

    rag_query = (
        f"Verra VM0042 eligibility {' '.join(active_practices)} "
        f"{'stubble burning disqualification' if burn_detected else ''} buffer pool INR payout"
    )
    citations = query_policy_rag(rag_query, n_results=3)

    reasons: list[str] = []
    eligible = True

    if burn_detected:
        eligible = False
        reasons.append(
            "DISQUALIFIED (VM0042 & India GCP): Sentinel-2 detected open crop residue burning / burn scar."
        )
    if not active_practices:
        eligible = False
        reasons.append(
            "FAILS ADDITIONALITY: At least one new regenerative practice (No-Till, Cover Crop, Agroforestry, or Biochar) is required."
        )
    if horizon < 5:
        eligible = False
        reasons.append(
            f"PERMANENCE GAP: Selected horizon ({horizon} yrs) is below VM0042 5-year minimum crediting commitment."
        )
    if gross_tco2e <= 0.5:
        eligible = False
        reasons.append("INSUFFICIENT VOLUME: Projected sequestration is too low to cover MRV costs.")

    if eligible:
        reasons.append(
            f"PASSES ADDITIONALITY: Adopting {', '.join(active_practices)} above conventional baseline."
        )
        reasons.append("NO BURN ANOMALY: Clean Sentinel-2 optical verification over 12-month window.")
        if area_ha < 5.0:
            reasons.append(
                f"SMALLHOLDER AGGREGATION: {area_ha:.1f} ha parcel qualifies via FPO / KVK group enrollment."
            )

    # Buffer pool: 15% standard, 20% if NDWI indicates drought/water stress
    buffer_pct = 20.0 if ndwi_mean < 0.05 else float(os.getenv("DEFAULT_BUFFER_POOL_PCT", 15.0))
    mrv_fee_pct = 12.0

    net_issuable = round(
        gross_tco2e * (1.0 - buffer_pct / 100.0) * (1.0 - mrv_fee_pct / 100.0), 2
    )
    estimated_net_inr = round(net_issuable * price_usd * usd_to_inr, 0) if eligible else 0.0
    estimated_annual_inr = round(estimated_net_inr / max(1, horizon), 0)

    verification_steps = [
        "Enroll parcel GeoJSON polygon with local FPO / Verra VM0042 aggregator.",
        "Collect Year-0 composite soil cores (0-30 cm) for lab SOC baseline validation.",
        "Maintain annual Sentinel-2 zero-burn & cover-crop compliance logs.",
    ]
    if burn_detected:
        verification_steps.insert(
            0,
            "REMEDIATION REQUIRED: Complete 1 full residue-mulching cropping cycle without burning before re-audit.",
        )

    return PolicyAuditResult(
        eligible=eligible,
        verdict="PASS" if eligible else "FAIL",
        standard_matched="Verra VM0042 v2.0 + India Green Credit Programme (MoEFCC)",
        reasons=reasons,
        required_verification_steps=verification_steps,
        gross_tco2e=round(gross_tco2e, 2),
        buffer_pool_pct=buffer_pct,
        mrv_fee_pct=mrv_fee_pct,
        net_issuable_tco2e=net_issuable if eligible else 0.0,
        estimated_net_inr=estimated_net_inr,
        estimated_annual_inr=estimated_annual_inr,
        retrieved_citations=citations,
    )


def policy_rag_agent_node(state: FarmState) -> dict[str, Any]:
    """LangGraph node for Carbon Market & Policy RAG Audit."""
    meta = state.get("farm_metadata", {})
    sat = state.get("satellite_result", {})
    soil = state.get("soil_ml_result", {})
    practices = state.get("proposed_practices", {})

    audit = evaluate_policy_and_payout(
        farm_metadata=meta,
        satellite_result=sat,
        soil_ml_result=soil,
        practices=practices,
    )

    trace = {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "agent": "policy_rag_agent",
        "status": "completed" if audit.eligible else "warning",
        "tool_used": "chromadb_rag_auditor",
        "message": (
            f"Verdict: {audit.verdict} | Net Credits: {audit.net_issuable_tco2e} tCO2e | "
            f"Est. Payout: INR {audit.estimated_net_inr:,.0f}"
        ),
        "data": {
            "verdict": audit.verdict,
            "net_issuable_tco2e": audit.net_issuable_tco2e,
            "estimated_net_inr": audit.estimated_net_inr,
            "buffer_pool_pct": audit.buffer_pool_pct,
        },
    }

    return {
        "policy_audit_result": audit.model_dump(),
        "trace_logs": [trace],
    }
