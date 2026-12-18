import { useCallback, useEffect, useMemo, useState } from "react";
import { Cpu, IndianRupee, Leaf, Satellite, Sprout } from "lucide-react";
import FarmMap from "./components/FarmMap.jsx";
import PracticeSimulator from "./components/PracticeSimulator.jsx";
import AgentTraceLog from "./components/AgentTraceLog.jsx";
import CarbonCharts from "./components/CarbonCharts.jsx";
import FarmerReport from "./components/FarmerReport.jsx";

export default function App() {
  const [farms, setFarms] = useState(null);
  const [selectedFarmId, setSelectedFarmId] = useState("");
  const [healthInfo, setHealthInfo] = useState(null);

  const [practices, setPractices] = useState({
    no_till: true,
    cover_cropping: true,
    agroforestry: false,
    biochar: false,
    horizon_years: 5,
    carbon_price_usd: 18,
  });
  const [customArea, setCustomArea] = useState(2.4);
  const [farmerQuery, setFarmerQuery] = useState(
    "How much carbon credit revenue can I earn over 5 years?"
  );

  const [isRunning, setIsRunning] = useState(false);
  const [activeNode, setActiveNode] = useState("");
  const [traceLogs, setTraceLogs] = useState([]);
  const [satelliteResult, setSatelliteResult] = useState(null);
  const [soilResult, setSoilResult] = useState(null);
  const [policyResult, setPolicyResult] = useState(null);
  const [orchestratorResult, setOrchestratorResult] = useState(null);

  useEffect(() => {
    fetch("/api/farms")
      .then((r) => r.json())
      .then((data) => {
        setFarms(data);
        if (data?.features?.length > 0) {
          const first = data.features[0].properties;
          setSelectedFarmId(first.farm_id);
          setCustomArea(first.area_ha);
        }
      })
      .catch(console.error);

    fetch("/api/health")
      .then((r) => r.json())
      .then(setHealthInfo)
      .catch(console.error);
  }, []);

  const selectedFarm = useMemo(() => {
    return farms?.features?.find((f) => f.properties.farm_id === selectedFarmId) || null;
  }, [farms, selectedFarmId]);

  const handleSelectFarm = useCallback(
    (farmId) => {
      setSelectedFarmId(farmId);
      const found = farms?.features?.find((f) => f.properties.farm_id === farmId);
      if (found) {
        setCustomArea(found.properties.area_ha);
      }
    },
    [farms]
  );

  const handleRunAnalysis = async () => {
    if (!selectedFarmId) return;
    setIsRunning(true);
    setActiveNode("satellite_agent");
    setTraceLogs([]);
    setSatelliteResult(null);
    setSoilResult(null);
    setPolicyResult(null);
    setOrchestratorResult(null);

    try {
      const response = await fetch("/api/analyze/stream", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          farm_id: selectedFarmId,
          practices,
          farmer_query: farmerQuery,
          custom_area_ha: customArea,
        }),
      });

      if (!response.ok || !response.body) {
        throw new Error(`Server returned HTTP ${response.status}`);
      }

      const reader = response.body.getReader();
      const decoder = new TextDecoder();
      let buffer = "";

      while (true) {
        const { done, value } = await reader.read();
        if (done) break;
        buffer += decoder.decode(value, { stream: true }).replace(/\r\n/g, "\n");

        const blocks = buffer.split("\n\n");
        buffer = blocks.pop() || "";

        for (const block of blocks) {
          const dataLines = block
            .split("\n")
            .filter((line) => line.startsWith("data:"))
            .map((line) => line.slice(5).trim());
          if (!dataLines.length) continue;
          const payload = JSON.parse(dataLines.join("\n"));
          if (payload.node && payload.payload) {
            setActiveNode(payload.node);
            const p = payload.payload;
            if (p.satellite_result) setSatelliteResult(p.satellite_result);
            if (p.soil_ml_result) setSoilResult(p.soil_ml_result);
            if (p.policy_audit_result) setPolicyResult(p.policy_audit_result);
            if (p.orchestrator_report) setOrchestratorResult(p.orchestrator_report);
            if (Array.isArray(p.trace_logs)) {
              setTraceLogs((prev) => [...prev, ...p.trace_logs]);
            }
          }
        }
      }
    } catch (err) {
      console.error("Analysis stream failed:", err);
    } finally {
      setIsRunning(false);
      setActiveNode("");
    }
  };

  return (
    <div className="min-h-screen bg-slate-950 text-slate-100">
      {/* Top Navbar */}
      <header className="sticky top-0 z-30 border-b border-slate-800/80 bg-slate-950/85 backdrop-blur-md">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 py-3 flex flex-wrap items-center justify-between gap-3">
          <div className="flex items-center gap-3">
            <div className="p-2 rounded-xl bg-gradient-to-br from-emerald-500 to-teal-600 text-slate-950 shadow-lg shadow-emerald-500/20">
              <Sprout className="w-5 h-5" />
            </div>
            <div>
              <h1 className="text-base font-bold tracking-tight text-slate-100">
                CarbonFarm AI
              </h1>
              <p className="text-[11px] text-slate-400">
                4-Agent LangGraph MRV & Carbon Revenue Platform for Indian Smallholders
              </p>
            </div>
          </div>

          <div className="flex items-center gap-2 text-xs">
            <span className="px-2.5 py-1 rounded-full bg-slate-900 border border-slate-800 text-slate-300 flex items-center gap-1.5">
              <Cpu className="w-3.5 h-3.5 text-emerald-400" />
              LLM: {healthInfo?.llm_provider || "offline"}
            </span>
            {healthInfo?.model_metrics?.r2 && (
              <span className="hidden sm:inline-flex px-2.5 py-1 rounded-full bg-slate-900 border border-slate-800 text-slate-300">
                XGBoost R²: {healthInfo.model_metrics.r2}
              </span>
            )}
          </div>
        </div>
      </header>

      {/* Main Content */}
      <main className="max-w-7xl mx-auto px-4 sm:px-6 py-6 space-y-6">
        {/* KPI Summary Strip */}
        <div className="grid grid-cols-2 lg:grid-cols-4 gap-3">
          <div className="rounded-2xl border border-slate-800 bg-slate-900/70 p-4">
            <div className="flex items-center justify-between text-xs text-slate-400">
              <span>Vegetation Health</span>
              <Satellite className="w-4 h-4 text-sky-400" />
            </div>
            <div className="text-xl font-bold mt-1 text-slate-100">
              {satelliteResult ? `${satelliteResult.vegetation_health_score}/100` : "—"}
            </div>
            <div className="text-[11px] text-slate-400 mt-0.5 truncate">
              {satelliteResult?.land_cover_class || "Run analysis to verify"}
            </div>
          </div>

          <div className="rounded-2xl border border-slate-800 bg-slate-900/70 p-4">
            <div className="flex items-center justify-between text-xs text-slate-400">
              <span>Sequestration Rate</span>
              <Leaf className="w-4 h-4 text-emerald-400" />
            </div>
            <div className="text-xl font-bold mt-1 text-emerald-300">
              {soilResult ? `${soilResult.delta_annual_tco2e_ha} tCO2e/ha/yr` : "—"}
            </div>
            <div className="text-[11px] text-slate-400 mt-0.5">
              {soilResult
                ? `${soilResult.total_horizon_tco2e} tCO2e total (${practices.horizon_years} yrs)`
                : "XGBoost SOC projection"}
            </div>
          </div>

          <div className="rounded-2xl border border-slate-800 bg-slate-900/70 p-4">
            <div className="flex items-center justify-between text-xs text-slate-400">
              <span>Policy Verdict</span>
              <Cpu className="w-4 h-4 text-amber-400" />
            </div>
            <div
              className={`text-xl font-bold mt-1 ${
                policyResult?.verdict === "PASS"
                  ? "text-emerald-400"
                  : policyResult?.verdict === "FAIL"
                  ? "text-rose-400"
                  : "text-slate-100"
              }`}
            >
              {policyResult ? policyResult.verdict : "—"}
            </div>
            <div className="text-[11px] text-slate-400 mt-0.5">
              Verra VM0042 + India GCP
            </div>
          </div>

          <div className="rounded-2xl border border-slate-800 bg-slate-900/70 p-4">
            <div className="flex items-center justify-between text-xs text-slate-400">
              <span>Net Farmer Revenue</span>
              <IndianRupee className="w-4 h-4 text-emerald-400" />
            </div>
            <div className="text-xl font-bold mt-1 font-mono text-emerald-300">
              {policyResult
                ? `₹${Number(policyResult.estimated_net_inr).toLocaleString("en-IN")}`
                : "—"}
            </div>
            <div className="text-[11px] text-slate-400 mt-0.5">
              {policyResult
                ? `₹${Number(policyResult.estimated_annual_inr).toLocaleString("en-IN")}/yr net`
                : "After buffer & MRV fees"}
            </div>
          </div>
        </div>

        {/* Two-Column Workspace */}
        <div className="grid grid-cols-1 lg:grid-cols-12 gap-6 items-start">
          {/* Left Column: Simulator */}
          <div className="lg:col-span-4 space-y-6">
            <PracticeSimulator
              farms={farms}
              selectedFarm={selectedFarm}
              onSelectFarm={handleSelectFarm}
              practices={practices}
              onChangePractices={setPractices}
              customArea={customArea}
              onChangeCustomArea={setCustomArea}
              farmerQuery={farmerQuery}
              onChangeFarmerQuery={setFarmerQuery}
              onRunAnalysis={handleRunAnalysis}
              isRunning={isRunning}
            />
          </div>

          {/* Right Column: Map, Trace & Charts */}
          <div className="lg:col-span-8 space-y-6">
            <FarmMap
              farms={farms}
              selectedFarmId={selectedFarmId}
              onSelectFarm={handleSelectFarm}
            />

            <AgentTraceLog
              traceLogs={traceLogs}
              isRunning={isRunning}
              activeNode={activeNode}
            />

            <CarbonCharts
              satellite={satelliteResult}
              soil={soilResult}
              orchestrator={orchestratorResult}
            />
          </div>
        </div>

        {/* Full-Width Farmer Report */}
        <FarmerReport
          policy={policyResult}
          orchestrator={orchestratorResult}
          satellite={satelliteResult}
        />
      </main>
    </div>
  );
}
