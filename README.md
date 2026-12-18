# CarbonFarm — Multi-Agent AI for Indian Smallholder Soil Carbon Credits

CarbonFarm is a 4-agent LangGraph AI system designed to help smallholder Indian farmers estimate soil organic carbon (SOC) sequestration, verify sustainable practices using Sentinel-2 satellite imagery, audit eligibility against voluntary carbon credit standards (Verra VM0042 & India's Green Credit Programme), and calculate net carbon credit revenue in INR.

## Team Module Ownership (4-Member Capstone)
| Member | Role | Owned Directory / Files |
|---|---|---|
| **Member 1** | Geospatial & Remote Sensing | `agents/satellite_agent.py`, `data/sample_farms.geojson` |
| **Member 2** | Soil Carbon ML Engineer | `models/train_soc_model.py`, `agents/soil_ml_agent.py` |
| **Member 3** | Carbon Policy & RAG Auditor | `rag_docs/`, `agents/policy_rag_agent.py` |
| **Member 4** | Orchestrator, API & Web UI | `agents/orchestrator_agent.py`, `agents/graph.py`, `api/main.py`, `frontend/` |

## Quick Start

1. **Activate virtual environment & configure `.env`**
   ```powershell
   .\.venv\Scripts\Activate.ps1
   # Edit .env to optionally add GROQ_API_KEY (works offline out-of-the-box too!)
   ```

2. **Bootstrap datasets, ML model, and RAG vector store**
   ```powershell
   .\.venv\Scripts\python.exe scripts/setup_data_and_rag.py
   ```

3. **Run the Web Application**
   ```powershell
   # Terminal 1: FastAPI backend (serves API + built frontend)
   .\.venv\Scripts\uvicorn.exe api.main:app --reload --port 8000

   # Terminal 2 (optional dev mode for React hot-reload):
   cd frontend; npm run dev
   ```

4. **Run Automated Tests**
   ```powershell
   .\.venv\Scripts\pytest.exe tests/ -v
   ```
