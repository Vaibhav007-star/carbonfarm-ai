import {
  Area,
  AreaChart,
  Bar,
  BarChart,
  CartesianGrid,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { BarChart3 } from "lucide-react";

export default function CarbonCharts({ satellite, soil, orchestrator }) {
  if (!satellite && !soil) {
    return (
      <div className="rounded-2xl border border-slate-800 bg-slate-900/80 p-8 text-center text-xs text-slate-500">
        Charts will appear here once satellite and soil ML agents complete.
      </div>
    );
  }

  const yearlyData = soil?.yearly_breakdown || [];
  const ndviData = satellite?.monthly_ndvi_trend || [];
  const scenarios = orchestrator?.what_if_scenarios || [];

  return (
    <div className="grid grid-cols-1 xl:grid-cols-2 gap-4">
      {/* 5-Year Cumulative Carbon Sequestration */}
      <div className="rounded-2xl border border-slate-800 bg-slate-900/80 p-4 shadow-xl">
        <div className="flex items-center justify-between mb-3">
          <div className="flex items-center gap-2">
            <BarChart3 className="w-4 h-4 text-emerald-400" />
            <h3 className="text-xs font-semibold text-slate-100">
              Cumulative CO2e Sequestration (80% CI)
            </h3>
          </div>
          {soil && (
            <span className="text-[11px] font-mono text-emerald-300">
              {soil.total_horizon_tco2e} tCO2e total
            </span>
          )}
        </div>
        <div className="h-52 w-full">
          <ResponsiveContainer width="100%" height="100%">
            <AreaChart data={yearlyData}>
              <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" />
              <XAxis dataKey="year" tick={{ fill: "#94a3b8", fontSize: 11 }} />
              <YAxis tick={{ fill: "#94a3b8", fontSize: 11 }} />
              <Tooltip
                contentStyle={{
                  backgroundColor: "#0f172a",
                  borderColor: "#334155",
                  borderRadius: "0.75rem",
                  fontSize: "12px",
                }}
              />
              <Area
                type="monotone"
                dataKey="ci_high_cum"
                stroke="none"
                fill="#10b981"
                fillOpacity={0.12}
                name="Upper 90% CI (tCO2e)"
              />
              <Area
                type="monotone"
                dataKey="cumulative_tco2e"
                stroke="#10b981"
                strokeWidth={2.5}
                fill="#10b981"
                fillOpacity={0.28}
                name="Projected (tCO2e)"
              />
              <Area
                type="monotone"
                dataKey="ci_low_cum"
                stroke="none"
                fill="#0f172a"
                fillOpacity={0.5}
                name="Lower 10% CI (tCO2e)"
              />
            </AreaChart>
          </ResponsiveContainer>
        </div>
      </div>

      {/* 12-Month Sentinel-2 NDVI & NDWI */}
      <div className="rounded-2xl border border-slate-800 bg-slate-900/80 p-4 shadow-xl">
        <div className="flex items-center justify-between mb-3">
          <h3 className="text-xs font-semibold text-slate-100">
            Sentinel-2 12-Month NDVI & NDWI Trend
          </h3>
          {satellite && (
            <span className="text-[11px] font-mono text-sky-300">
              NDVI {satellite.ndvi_mean} • NDWI {satellite.ndwi_mean}
            </span>
          )}
        </div>
        <div className="h-52 w-full">
          <ResponsiveContainer width="100%" height="100%">
            <LineChart data={ndviData}>
              <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" />
              <XAxis dataKey="month" tick={{ fill: "#94a3b8", fontSize: 11 }} />
              <YAxis domain={[-0.3, 0.95]} tick={{ fill: "#94a3b8", fontSize: 11 }} />
              <Tooltip
                contentStyle={{
                  backgroundColor: "#0f172a",
                  borderColor: "#334155",
                  borderRadius: "0.75rem",
                  fontSize: "12px",
                }}
              />
              <Line
                type="monotone"
                dataKey="ndvi"
                stroke="#34d399"
                strokeWidth={2.5}
                dot={{ r: 3 }}
                name="NDVI (Vegetation)"
              />
              <Line
                type="monotone"
                dataKey="ndwi"
                stroke="#38bdf8"
                strokeWidth={2}
                dot={false}
                name="NDWI (Moisture)"
              />
            </LineChart>
          </ResponsiveContainer>
        </div>
      </div>

      {/* What-If INR Comparison */}
      {scenarios.length > 0 && (
        <div className="xl:col-span-2 rounded-2xl border border-slate-800 bg-slate-900/80 p-4 shadow-xl">
          <div className="flex items-center justify-between mb-3">
            <h3 className="text-xs font-semibold text-slate-100">
              What-If Practice Pathways — Net Farmer Payout (INR)
            </h3>
            <span className="text-[11px] text-slate-400">
              After 15–20% Buffer Pool & 12% MRV Fee
            </span>
          </div>
          <div className="h-44 w-full">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={scenarios} layout="vertical" margin={{ left: 20 }}>
                <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" />
                <XAxis type="number" tick={{ fill: "#94a3b8", fontSize: 11 }} />
                <YAxis
                  type="category"
                  dataKey="scenario_name"
                  width={185}
                  tick={{ fill: "#cbd5e1", fontSize: 11 }}
                />
                <Tooltip
                  formatter={(val) => [`₹${Number(val).toLocaleString("en-IN")}`, "Net INR"]}
                  contentStyle={{
                    backgroundColor: "#0f172a",
                    borderColor: "#334155",
                    borderRadius: "0.75rem",
                    fontSize: "12px",
                  }}
                />
                <Bar dataKey="net_horizon_inr" fill="#10b981" radius={[0, 8, 8, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>
      )}
    </div>
  );
}
