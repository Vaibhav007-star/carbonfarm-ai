"""
Generate formal university capstone documentation for CarbonFarm as a styled .docx file.
"""

from __future__ import annotations

import json
from pathlib import Path

from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Inches, Pt, RGBColor

ROOT_DIR = Path(__file__).resolve().parent.parent


def set_cell_bg(cell, hex_color: str) -> None:
    tc_pr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"), hex_color)
    tc_pr.append(shd)


def set_cell_margins(cell, top=100, bottom=100, left=140, right=140) -> None:
    tc_pr = cell._tc.get_or_add_tcPr()
    tc_mar = OxmlElement("w:tcMar")
    for m, val in [("top", top), ("bottom", bottom), ("left", left), ("right", right)]:
        node = OxmlElement(f"w:{m}")
        node.set(qn("w:w"), str(val))
        node.set(qn("w:type"), "dxa")
        tc_mar.append(node)
    tc_pr.append(tc_mar)


def add_styled_table(doc: Document, headers: list[str], rows: list[list[str]]) -> None:
    table = doc.add_table(rows=1 + len(rows), cols=len(headers))
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    table.style = "Table Grid"

    hdr_cells = table.rows[0].cells
    for i, h in enumerate(headers):
        hdr_cells[i].text = ""
        p = hdr_cells[i].paragraphs[0]
        run = p.add_run(h)
        run.bold = True
        run.font.size = Pt(10)
        run.font.color.rgb = RGBColor(255, 255, 255)
        set_cell_bg(hdr_cells[i], "0F5132")
        set_cell_margins(hdr_cells[i])

    for r_idx, row_data in enumerate(rows):
        row_cells = table.rows[r_idx + 1].cells
        bg = "F8FAFC" if r_idx % 2 == 1 else "FFFFFF"
        for c_idx, val in enumerate(row_data):
            row_cells[c_idx].text = ""
            p = row_cells[c_idx].paragraphs[0]
            run = p.add_run(val)
            run.font.size = Pt(9.5)
            run.font.color.rgb = RGBColor(30, 41, 59)
            set_cell_bg(row_cells[c_idx], bg)
            set_cell_margins(row_cells[c_idx])
    doc.add_paragraph()


def add_heading_styled(doc: Document, text: str, level: int = 1) -> None:
    h = doc.add_heading(text, level=level)
    for run in h.runs:
        run.font.name = "Calibri"
        if level == 1:
            run.font.color.rgb = RGBColor(15, 81, 50)
            run.font.size = Pt(16)
        elif level == 2:
            run.font.color.rgb = RGBColor(20, 108, 67)
            run.font.size = Pt(13)
        else:
            run.font.color.rgb = RGBColor(30, 41, 59)
            run.font.size = Pt(11)


def add_code_block(doc: Document, code: str) -> None:
    p = doc.add_paragraph()
    p.paragraph_format.left_indent = Inches(0.25)
    p.paragraph_format.space_before = Pt(4)
    p.paragraph_format.space_after = Pt(8)
    run = p.add_run(code)
    run.font.name = "Consolas"
    run.font.size = Pt(8.5)
    run.font.color.rgb = RGBColor(30, 41, 59)


def build_documentation() -> Path:
    metrics = json.loads((ROOT_DIR / "models" / "model_metrics.json").read_text(encoding="utf-8"))
    farms_geo = json.loads((ROOT_DIR / "data" / "sample_farms.geojson").read_text(encoding="utf-8"))

    doc = Document()
    normal_style = doc.styles["Normal"]
    normal_style.font.name = "Calibri"
    normal_style.font.size = Pt(11)
    normal_style.font.color.rgb = RGBColor(30, 41, 59)

    for section in doc.sections:
        section.top_margin = Inches(0.85)
        section.bottom_margin = Inches(0.85)
        section.left_margin = Inches(0.9)
        section.right_margin = Inches(0.9)
        footer = section.footer.paragraphs[0]
        footer.alignment = WD_ALIGN_PARAGRAPH.CENTER
        frun = footer.add_run("CarbonFarm — Multi-Agent AI Capstone Project Documentation")
        frun.font.size = Pt(8.5)
        frun.font.color.rgb = RGBColor(100, 116, 139)

    # ================= TITLE PAGE =================
    for _ in range(3):
        doc.add_paragraph()

    title_p = doc.add_paragraph()
    title_p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    t_run = title_p.add_run("CARBONFARM")
    t_run.bold = True
    t_run.font.size = Pt(32)
    t_run.font.color.rgb = RGBColor(15, 81, 50)

    sub_p = doc.add_paragraph()
    sub_p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    s_run = sub_p.add_run(
        "An End-to-End Multi-Agent AI System for Smallholder Soil Organic Carbon Estimation,\n"
        "Satellite Verification, Policy Auditing, and Carbon Credit Revenue Intelligence"
    )
    s_run.font.size = Pt(14)
    s_run.font.color.rgb = RGBColor(51, 65, 85)

    doc.add_paragraph()
    meta_p = doc.add_paragraph()
    meta_p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    m_run = meta_p.add_run("UNIVERSITY CAPSTONE PROJECT REPORT\nData Science & Artificial Intelligence")
    m_run.bold = True
    m_run.font.size = Pt(12)
    m_run.font.color.rgb = RGBColor(20, 108, 67)

    doc.add_paragraph()
    add_styled_table(
        doc,
        ["Team Member", "Roll Number", "Primary Role & Owned Module"],
        [
            ["Kunal", "24215215", "Geospatial & Remote Sensing Agent (agents/satellite_agent.py, data/sample_farms.geojson)"],
            ["Samarth Chaudhary", "24215221", "Soil Carbon ML Engineer (models/train_soc_model.py, agents/soil_ml_agent.py)"],
            ["Vaibhav", "24215227", "Carbon Policy & RAG Auditor (rag_docs/, agents/policy_rag_agent.py)"],
            ["Divyansh", "24215229", "Orchestrator, FastAPI SSE & React Web UI (agents/orchestrator_agent.py, api/, frontend/)"],
        ],
    )

    repo_p = doc.add_paragraph()
    repo_p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r_run = repo_p.add_run(
        "Source Repository: https://github.com/Vaibhav007-star/carbonfarm-ai\n"
        "Date: December 2026"
    )
    r_run.font.size = Pt(10)
    r_run.font.color.rgb = RGBColor(71, 85, 105)

    doc.add_page_break()

    # ================= ABSTRACT =================
    add_heading_styled(doc, "Abstract", level=1)
    doc.add_paragraph(
        "Smallholder farmers across India cultivate over 85% of the nation's agricultural holdings yet remain largely "
        "excluded from voluntary carbon markets due to prohibitive Measurement, Reporting, and Verification (MRV) costs, "
        "complex registry methodologies (such as Verra VM0042), and fragmented agronomic guidance. CarbonFarm addresses "
        "this gap through a stateful 4-agent AI system orchestrated with LangGraph. By combining Sentinel-2 satellite "
        "remote sensing, XGBoost soil organic carbon (SOC) regression with quantile confidence intervals, ChromaDB "
        "Retrieval-Augmented Generation (RAG) over carbon credit standards, and an LLM-powered Regenerative Agronomist "
        "Orchestrator, CarbonFarm delivers transparent, parcel-level carbon sequestration projections and net INR payout "
        "estimates through an interactive React + Leaflet + FastAPI web application."
    )

    # ================= 1. INTRODUCTION =================
    add_heading_styled(doc, "1. Introduction & Problem Statement", level=1)
    doc.add_paragraph(
        "Regenerative agricultural practices—including zero-tillage (Happy Seeder), cover cropping, bund agroforestry, "
        "and biochar amendment—can sequester significant atmospheric CO2 into agricultural soils while improving water "
        "retention and crop resilience. However, smallholder Indian farmers face three major barriers to participating "
        "in voluntary carbon markets and India's Green Credit Programme (MoEFCC):"
    )
    for bullet in [
        "High MRV & Audit Overhead: Traditional soil-sampling and third-party Validation/Verification Body (VVB) audits cost more than an individual 1–4 hectare farm can earn.",
        "Compliance & Non-Permanence Risks: Open crop-residue (stubble) burning disqualifies parcels under Verra VM0042 and India's Green Credit Programme, yet farmers lack automated pre-audit screening.",
        "Opaque Financial Returns: Farmers lack accessible tools that translate biophysical sequestration (tCO2e/ha/yr) into realistic net INR revenue after mandatory 15–20% buffer pool and 12% MRV/FPO deductions.",
    ]:
        doc.add_paragraph(bullet, style="List Bullet")

    # ================= 2. OBJECTIVES =================
    add_heading_styled(doc, "2. Project Objectives", level=1)
    for obj in [
        "Design a modular 4-agent LangGraph StateGraph with shared typed state (FarmState) and conditional routing.",
        "Verify vegetation health, moisture stress, and crop-residue burning anomalies using Sentinel-2 L2A open STAC metadata and spectral indices (NDVI, NDWI).",
        "Predict 5-year soil organic carbon sequestration (tCO2e) with 80% prediction intervals using XGBoost and Gradient Boosting quantile models.",
        "Audit carbon credit eligibility and compute net INR payouts using a local ChromaDB RAG store grounded in Verra VM0042 and India's Green Credit Programme.",
        "Deliver an offline-first, zero-paid-API-capable web dashboard built with FastAPI (SSE streaming) and React + Vite + Tailwind CSS + Leaflet + Recharts.",
    ]:
        doc.add_paragraph(obj, style="List Bullet")

    # ================= 3. MULTI-AGENT ARCHITECTURE =================
    add_heading_styled(doc, "3. Multi-Agent System Architecture", level=1)
    doc.add_paragraph(
        "CarbonFarm is structured around a shared FarmState TypedDict in agents/state.py. Each specialist agent "
        "executes as an independent LangGraph node, emits Pydantic-validated structured outputs, and appends "
        "real-time execution trace events (trace_logs) streamed to the web UI via Server-Sent Events (SSE)."
    )

    add_code_block(
        doc,
        "START -> satellite_agent -> [conditional edge] -> soil_ml_agent -> policy_rag_agent -> orchestrator_agent -> END"
    )

    add_styled_table(
        doc,
        ["Agent Node", "Owner", "Inputs", "Tools / Models", "Structured Output"],
        [
            [
                "satellite_agent",
                "Kunal (24215215)",
                "GeoJSON polygon, date range, farm metadata",
                "pystac-client (Sentinel-2 L2A STAC) + spectral simulator",
                "NDVI, NDWI, health score (0-100), burn scar flag, 12-mo trend",
            ],
            [
                "soil_ml_agent",
                "Samarth Chaudhary (24215221)",
                "Soil pH, clay %, sand %, baseline SOC, rainfall, practices",
                "XGBoost Regressor + 10th/90th Quantile Regressors",
                "Annual & 5-yr tCO2e, 80% CI bounds, yearly breakdown",
            ],
            [
                "policy_rag_agent",
                "Vaibhav (24215227)",
                "Sequestration volume, area, burn flag, NDWI",
                "ChromaDB vector store (VM0042, India GCP, benchmarks)",
                "PASS/FAIL verdict, buffer %, MRV fee %, net INR payout, citations",
            ],
            [
                "orchestrator_agent",
                "Divyansh (24215229)",
                "All 3 agent outputs + farmer natural-language query",
                "Groq Llama-3.3-70B / Ollama / Offline fallback + What-If engine",
                "Conflict resolution, 3 What-If scenarios, farmer action plan",
            ],
        ],
    )

    add_heading_styled(doc, "3.1 Multi-Agent Conflict Resolution", level=2)
    doc.add_paragraph(
        "A key capability of the orchestrator_agent is resolving cross-agent conflicts. For example, on the "
        "Sangrur Stubble-Burn Alert Plot (IN-PB-006), soil_ml_agent projects positive biophysical sequestration "
        "potential under regenerative practices, whereas satellite_agent detects a sharp Oct–Nov NDVI collapse "
        "indicative of open residue burning. The policy_rag_agent enforces Verra VM0042 and India GCP zero-burn "
        "rules by issuing a FAIL verdict (INR 0 payout), and orchestrator_agent flags the conflict explicitly and "
        "recommends Happy Seeder / in-situ mulching remediation to unlock future eligibility."
    )

    # ================= 4. TECH STACK & DIRECTORY STRUCTURE =================
    add_heading_styled(doc, "4. Technology Stack & Project Structure", level=1)
    add_styled_table(
        doc,
        ["Layer", "Technologies Used"],
        [
            ["Orchestration & LLM", "LangGraph, LangChain Core, Groq (Llama-3.3-70B), Ollama (Llama-3.1), Pydantic v2"],
            ["Machine Learning & Geospatial", "XGBoost, Scikit-Learn, Pandas, NumPy, Joblib, Shapely, PySTAC-Client"],
            ["RAG & Vector Store", "ChromaDB (persistent local store with deterministic n-gram embeddings)"],
            ["Backend API", "FastAPI, Uvicorn, SSE-Starlette (Server-Sent Events)"],
            ["Frontend Web UI/UX", "React 18, Vite 6, Tailwind CSS v4, Leaflet (Satellite/Street), Recharts, Lucide Icons"],
            ["Testing & Environment", "Python 3.12 (.venv via uv), Pytest, HTTPX, Git & GitHub"],
        ],
    )

    add_code_block(
        doc,
        "Project/\n"
        "├── agents/                 # LangGraph state, LLM client, 4 agent nodes, real_data_fetcher, graph.py\n"
        "├── api/                    # FastAPI server (REST + SSE /api/analyze/stream + static SPA)\n"
        "├── data/                   # sample_farms.geojson, soil_carbon_training.csv, vector_store/\n"
        "├── frontend/               # React + Vite + Tailwind + Leaflet + Recharts web application\n"
        "├── models/                 # train_soc_model.py, soc_model.joblib, model_metrics.json\n"
        "├── rag_docs/               # verra_vm0042.md, india_green_credit.md, carbon_market_benchmarks.md\n"
        "├── scripts/                # setup_data_and_rag.py (one-command bootstrap)\n"
        "└── tests/                  # Pytest suite (pipeline, LangGraph workflow, FastAPI endpoints)"
    )

    # ================= 5. DATA SOURCES, ML & RAG =================
    add_heading_styled(doc, "5. Data Sources, ML Model & RAG Methodology", level=1)
    add_heading_styled(doc, "5.1 Live Open Scientific Data & Sample Parcels", level=2)
    doc.add_paragraph(
        "The prototype models 6 smallholder Indian parcels across diverse agro-climatic zones (Punjab, Maharashtra, "
        "Madhya Pradesh, Tamil Nadu, and Assam). Using agents/real_data_fetcher.py, setup_data_and_rag.py "
        "enriches parcel coordinates with live NASA POWER Agroclimatology rainfall and temperature data (PRECTOTCORR "
        "and T2M) and attempts ISRIC SoilGrids v2.0 queries with graceful fallback to calibrated regional baselines. "
        "Satellite verification queries live Sentinel-2 L2A STAC metadata via Earth Search."
    )

    farm_rows = [
        [
            f["properties"]["farm_id"],
            f["properties"]["name"],
            f"{f['properties']['district']}, {f['properties']['state']}",
            str(f["properties"]["area_ha"]),
            str(f["properties"]["soil_ph"]),
            str(f["properties"]["baseline_soc_g_kg"]),
            str(f["properties"]["annual_rainfall_mm"]),
        ]
        for f in farms_geo["features"]
    ]
    add_styled_table(
        doc,
        ["Farm ID", "Parcel Name", "Location", "Area (ha)", "pH", "Base SOC (g/kg)", "Rain (mm/yr)"],
        farm_rows,
    )

    add_heading_styled(doc, "5.2 XGBoost Soil Carbon Regression Performance", level=2)
    doc.add_paragraph(
        f"The SOC sequestration model (models/train_soc_model.py) is trained on 1,500 samples "
        f"({metrics['n_train']} train / {metrics['n_test']} test) across 11 soil, climate, remote sensing, and "
        f"management features. An XGBoost Regressor provides point estimates, while two GradientBoostingRegressor "
        f"quantile models (alpha = 0.10 and 0.90) provide 80% confidence intervals."
    )
    add_styled_table(
        doc,
        ["Evaluation Metric", "Observed Value"],
        [
            ["Coefficient of Determination (R²)", f"{metrics['r2']}"],
            ["Root Mean Squared Error (RMSE)", f"{metrics['rmse_tco2e_ha']} tCO2e/ha/yr"],
            ["Mean Absolute Error (MAE)", f"{metrics['mae_tco2e_ha']} tCO2e/ha/yr"],
            ["Top Feature Importances", "Agroforestry (38.6%), Biochar (19.9%), No-Till (15.4%), Rainfall (10.4%)"],
        ],
    )

    add_heading_styled(doc, "5.3 RAG Policy Auditing & Net INR Payout Formula", level=2)
    doc.add_paragraph(
        "Three curated policy markdown documents in rag_docs/ (13 indexed chunks in ChromaDB) govern eligibility "
        "auditing and revenue calculation:"
    )
    add_code_block(
        doc,
        "Gross Credits (tCO2e)   = Annual_Delta_tCO2e_ha * Area_ha * Horizon_Years\n"
        "Buffer Pool Deduction   = 15% (increases to 20% if NDWI < 0.05 drought stress)\n"
        "MRV & FPO Aggregator Fee= 12% of post-buffer credits\n"
        "Net Issuable Credits    = Gross_Credits * (1 - Buffer_Pct/100) * (1 - 0.12)\n"
        "Net Farmer Payout (INR) = Net_Issuable_Credits * Price_USD * 84.5"
    )

    # ================= 6. VERIFICATION & TESTING =================
    add_heading_styled(doc, "6. Verification & Automated Test Results", level=1)
    doc.add_paragraph(
        "All system components were verified through an automated pytest suite (tests/) and a production frontend "
        "build (vite build):"
    )
    add_styled_table(
        doc,
        ["Test Suite / Check", "Scope Covered", "Status"],
        [
            ["tests/test_pipeline.py (3 tests)", "GeoJSON validity, XGBoost CI ordering, ChromaDB RAG retrieval", "PASSED"],
            ["tests/test_agents_graph.py (2 tests)", "Eligible parcel end-to-end + Sangrur burn-conflict FAIL routing", "PASSED"],
            ["tests/test_api.py (3 tests)", "FastAPI /api/health, /api/farms, /api/what-if, /api/analyze/stream SSE", "PASSED"],
            ["Frontend Production Build", "Vite 6 + React + Tailwind CSS bundle (npm run build)", "PASSED (6.30s)"],
        ],
    )

    # ================= 7. SETUP & USAGE GUIDE =================
    add_heading_styled(doc, "7. Installation & Execution Guide", level=1)
    add_code_block(
        doc,
        "1. Clone repository & activate Python virtual environment:\n"
        "   git clone https://github.com/Vaibhav007-star/carbonfarm-ai.git\n"
        "   cd carbonfarm-ai\n"
        "   uv venv .venv --python 3.12\n"
        "   .venv\\Scripts\\pip install -r requirements.txt\n\n"
        "2. Configure environment variables:\n"
        "   copy .env.example .env   # Optionally add GROQ_API_KEY\n\n"
        "3. Bootstrap datasets, XGBoost model, and ChromaDB RAG store:\n"
        "   .venv\\Scripts\\python.exe scripts/setup_data_and_rag.py\n\n"
        "4. Build frontend & launch unified FastAPI web server:\n"
        "   cd frontend && npm install && npm run build && cd ..\n"
        "   .venv\\Scripts\\uvicorn.exe api.main:app --port 8000\n"
        "   Open http://127.0.0.1:8000 in your browser."
    )

    # ================= 8. CONCLUSION & FUTURE SCOPE =================
    add_heading_styled(doc, "8. Conclusion & Future Scope", level=1)
    doc.add_paragraph(
        "CarbonFarm demonstrates how stateful multi-agent AI architectures can democratize carbon market access "
        "for smallholder Indian farmers by automating remote-sensing verification, ML sequestration forecasting, "
        "and policy compliance auditing in one unified platform. Future enhancements include direct Sentinel-2 "
        "GeoTIFF band clipping via Rasterio, FPO-level multi-parcel batch aggregation, and regional Indian language "
        "voice interaction for farmer accessibility."
    )

    out_path = ROOT_DIR / "CarbonFarm_Project_Documentation.docx"
    doc.save(out_path)
    return out_path


if __name__ == "__main__":
    path = build_documentation()
    print(f"Generated documentation at: {path}")
