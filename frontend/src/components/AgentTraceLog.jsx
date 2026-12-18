import { Activity, AlertTriangle, CheckCircle2, Loader2, Terminal } from "lucide-react";

const AGENT_META = {
  satellite_agent: {
    label: "1. Geospatial & Remote Sensing Agent",
    color: "text-sky-400",
    bg: "bg-sky-500/10 border-sky-500/30",
  },
  soil_ml_agent: {
    label: "2. Soil Carbon ML Agent (XGBoost)",
    color: "text-emerald-400",
    bg: "bg-emerald-500/10 border-emerald-500/30",
  },
  policy_rag_agent: {
    label: "3. Carbon Policy RAG Auditor",
    color: "text-amber-400",
    bg: "bg-amber-500/10 border-amber-500/30",
  },
  orchestrator_agent: {
    label: "4. Agronomist Orchestrator Agent",
    color: "text-violet-400",
    bg: "bg-violet-500/10 border-violet-500/30",
  },
};

export default function AgentTraceLog({ traceLogs, isRunning, activeNode }) {
  return (
    <div className="rounded-2xl border border-slate-800 bg-slate-900/80 p-4 space-y-3 shadow-xl">
      <div className="flex items-center justify-between">
        <div className="flex items-center gap-2">
          <Terminal className="w-4 h-4 text-emerald-400" />
          <h2 className="text-sm font-semibold text-slate-100">
            Live LangGraph Execution Trace
          </h2>
        </div>
        {isRunning ? (
          <span className="flex items-center gap-1.5 text-xs text-emerald-400 font-medium">
            <Loader2 className="w-3.5 h-3.5 animate-spin" />
            {activeNode ? `Running ${activeNode}...` : "Initializing graph..."}
          </span>
        ) : (
          <span className="flex items-center gap-1 text-xs text-slate-400">
            <Activity className="w-3.5 h-3.5" />
            {traceLogs.length} steps logged
          </span>
        )}
      </div>

      {traceLogs.length === 0 ? (
        <div className="rounded-xl border border-dashed border-slate-800 p-6 text-center text-xs text-slate-500">
          Select a farm parcel and click <strong>Run CarbonFarm Agents</strong> to watch the 4-agent pipeline execute in real time.
        </div>
      ) : (
        <div className="space-y-2.5 max-h-[300px] overflow-y-auto pr-1">
          {traceLogs.map((log, idx) => {
            const meta = AGENT_META[log.agent] || {
              label: log.agent,
              color: "text-slate-300",
              bg: "bg-slate-800 border-slate-700",
            };
            const isWarning = log.status === "warning";
            return (
              <div
                key={`${log.agent}-${idx}`}
                className={`rounded-xl border p-3 ${meta.bg} transition-all`}
              >
                <div className="flex items-center justify-between gap-2 mb-1">
                  <div className="flex items-center gap-2">
                    {isWarning ? (
                      <AlertTriangle className="w-4 h-4 text-rose-400 shrink-0" />
                    ) : (
                      <CheckCircle2 className="w-4 h-4 text-emerald-400 shrink-0" />
                    )}
                    <span className={`text-xs font-semibold ${meta.color}`}>
                      {meta.label}
                    </span>
                  </div>
                  <span className="text-[10px] font-mono px-1.5 py-0.5 rounded bg-slate-950/60 text-slate-400">
                    {log.tool_used}
                  </span>
                </div>
                <p className="text-xs text-slate-200 leading-relaxed pl-6">
                  {log.message}
                </p>
              </div>
            );
          })}
        </div>
      )}
    </div>
  );
}
