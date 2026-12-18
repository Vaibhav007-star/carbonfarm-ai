import { Leaf, Play, Sparkles, Sprout, Trees, Flame } from "lucide-react";

const PRACTICE_ITEMS = [
  {
    key: "no_till",
    label: "Zero / No-Tillage",
    desc: "Happy Seeder / direct seeding",
    icon: Sprout,
  },
  {
    key: "cover_cropping",
    label: "Cover Cropping",
    desc: "Living roots & mulch retention",
    icon: Leaf,
  },
  {
    key: "agroforestry",
    label: "Bund Agroforestry",
    desc: "Native multipurpose tree rows",
    icon: Trees,
  },
  {
    key: "biochar",
    label: "Biochar Amendment",
    desc: "Stabilized crop-residue carbon",
    icon: Flame,
  },
];

export default function PracticeSimulator({
  farms,
  selectedFarm,
  onSelectFarm,
  practices,
  onChangePractices,
  customArea,
  onChangeCustomArea,
  farmerQuery,
  onChangeFarmerQuery,
  onRunAnalysis,
  isRunning,
}) {
  const togglePractice = (key) => {
    onChangePractices({ ...practices, [key]: !practices[key] });
  };

  return (
    <div className="rounded-2xl border border-slate-800 bg-slate-900/80 p-4 space-y-4 shadow-xl">
      <div className="flex items-center justify-between">
        <div className="flex items-center gap-2">
          <Sparkles className="w-4 h-4 text-emerald-400" />
          <h2 className="text-sm font-semibold text-slate-100">
            Farm & Practice Simulator
          </h2>
        </div>
        {selectedFarm && (
          <span className="text-xs px-2 py-0.5 rounded-full bg-slate-800 text-slate-300 border border-slate-700">
            {selectedFarm.properties.farm_id}
          </span>
        )}
      </div>

      {/* Farm Selector */}
      <div className="space-y-1.5">
        <label className="text-xs font-medium text-slate-400">
          Select Smallholder Farm Parcel
        </label>
        <select
          value={selectedFarm?.properties?.farm_id || ""}
          onChange={(e) => onSelectFarm(e.target.value)}
          className="w-full rounded-xl bg-slate-950 border border-slate-700/80 px-3 py-2 text-sm text-slate-100 focus:outline-none focus:border-emerald-500"
        >
          {(farms?.features || []).map((f) => {
            const p = f.properties;
            return (
              <option key={p.farm_id} value={p.farm_id}>
                {p.name} ({p.district}, {p.state} — {p.area_ha} ha)
                {p.simulated_burn_risk ? " [Burn Alert]" : ""}
              </option>
            );
          })}
        </select>
      </div>

      {/* Soil Baseline Pills */}
      {selectedFarm && (
        <div className="grid grid-cols-4 gap-2 text-center">
          <div className="rounded-xl bg-slate-950/70 border border-slate-800 p-2">
            <div className="text-[11px] text-slate-400">pH</div>
            <div className="text-xs font-semibold text-slate-100">
              {selectedFarm.properties.soil_ph}
            </div>
          </div>
          <div className="rounded-xl bg-slate-950/70 border border-slate-800 p-2">
            <div className="text-[11px] text-slate-400">Clay</div>
            <div className="text-xs font-semibold text-slate-100">
              {selectedFarm.properties.clay_pct}%
            </div>
          </div>
          <div className="rounded-xl bg-slate-950/70 border border-slate-800 p-2">
            <div className="text-[11px] text-slate-400">Base SOC</div>
            <div className="text-xs font-semibold text-slate-100">
              {selectedFarm.properties.baseline_soc_g_kg} g/kg
            </div>
          </div>
          <div className="rounded-xl bg-slate-950/70 border border-slate-800 p-2">
            <div className="text-[11px] text-slate-400">Rain</div>
            <div className="text-xs font-semibold text-slate-100">
              {selectedFarm.properties.annual_rainfall_mm} mm
            </div>
          </div>
        </div>
      )}

      {/* Regenerative Practice Toggles */}
      <div className="space-y-2">
        <div className="text-xs font-medium text-slate-400">
          Proposed Regenerative Practices
        </div>
        <div className="grid grid-cols-2 gap-2">
          {PRACTICE_ITEMS.map(({ key, label, desc, icon: Icon }) => {
            const active = practices[key];
            return (
              <button
                key={key}
                type="button"
                onClick={() => togglePractice(key)}
                className={`flex items-start gap-2.5 p-2.5 rounded-xl border text-left transition ${
                  active
                    ? "bg-emerald-500/15 border-emerald-500/50 text-emerald-100"
                    : "bg-slate-950/60 border-slate-800 text-slate-400 hover:border-slate-700"
                }`}
              >
                <Icon
                  className={`w-4 h-4 mt-0.5 shrink-0 ${
                    active ? "text-emerald-400" : "text-slate-500"
                  }`}
                />
                <div className="min-w-0">
                  <div className="text-xs font-semibold leading-tight">{label}</div>
                  <div className="text-[11px] opacity-75 truncate">{desc}</div>
                </div>
              </button>
            );
          })}
        </div>
      </div>

      {/* Sliders */}
      <div className="space-y-3 pt-1">
        <div>
          <div className="flex justify-between text-xs mb-1">
            <span className="text-slate-400">Farm Area (hectares)</span>
            <span className="font-mono text-emerald-300">{customArea.toFixed(1)} ha</span>
          </div>
          <input
            type="range"
            min="0.5"
            max="10.0"
            step="0.1"
            value={customArea}
            onChange={(e) => onChangeCustomArea(parseFloat(e.target.value))}
            className="w-full accent-emerald-500"
          />
        </div>

        <div>
          <div className="flex justify-between text-xs mb-1">
            <span className="text-slate-400">Carbon Credit Price (USD / tCO2e)</span>
            <span className="font-mono text-emerald-300">
              ${practices.carbon_price_usd}/tCO2e
            </span>
          </div>
          <input
            type="range"
            min="10"
            max="35"
            step="1"
            value={practices.carbon_price_usd}
            onChange={(e) =>
              onChangePractices({
                ...practices,
                carbon_price_usd: parseFloat(e.target.value),
              })
            }
            className="w-full accent-emerald-500"
          />
        </div>

        <div>
          <div className="flex justify-between text-xs mb-1">
            <span className="text-slate-400">Crediting Horizon</span>
            <span className="font-mono text-emerald-300">
              {practices.horizon_years} years
            </span>
          </div>
          <input
            type="range"
            min="3"
            max="10"
            step="1"
            value={practices.horizon_years}
            onChange={(e) =>
              onChangePractices({
                ...practices,
                horizon_years: parseInt(e.target.value, 10),
              })
            }
            className="w-full accent-emerald-500"
          />
        </div>
      </div>

      {/* Farmer Query */}
      <div className="space-y-1.5">
        <label className="text-xs font-medium text-slate-400">
          Farmer Question (Natural Language)
        </label>
        <input
          type="text"
          value={farmerQuery}
          onChange={(e) => onChangeFarmerQuery(e.target.value)}
          placeholder="e.g., How much can I earn if I switch to no-till + cover crops?"
          className="w-full rounded-xl bg-slate-950 border border-slate-700/80 px-3 py-2 text-xs text-slate-100 focus:outline-none focus:border-emerald-500"
        />
      </div>

      {/* Run Button */}
      <button
        type="button"
        disabled={isRunning || !selectedFarm}
        onClick={onRunAnalysis}
        className="w-full flex items-center justify-center gap-2 py-2.5 px-4 rounded-xl bg-gradient-to-r from-emerald-500 to-teal-500 hover:from-emerald-400 hover:to-teal-400 disabled:opacity-50 text-slate-950 font-semibold text-sm shadow-lg shadow-emerald-500/20 transition cursor-pointer"
      >
        <Play className="w-4 h-4 fill-current" />
        {isRunning ? "Running 4-Agent LangGraph..." : "Run CarbonFarm Agents"}
      </button>
    </div>
  );
}
