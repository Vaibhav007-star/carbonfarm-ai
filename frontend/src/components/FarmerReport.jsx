import {
  AlertOctagon,
  BadgeCheck,
  BookOpen,
  CheckCircle,
  IndianRupee,
  ShieldAlert,
} from "lucide-react";

export default function FarmerReport({ policy, orchestrator, satellite }) {
  if (!policy && !orchestrator) return null;

  const isPass = policy?.verdict === "PASS";
  const hasConflict = orchestrator?.conflict_detected;

  return (
    <div className="rounded-2xl border border-slate-800 bg-slate-900/80 p-5 space-y-5 shadow-xl">
      {/* Header Verdict Banner */}
      <div className="flex flex-wrap items-center justify-between gap-3 pb-4 border-b border-slate-800">
        <div className="flex items-center gap-3">
          {isPass ? (
            <div className="p-2.5 rounded-xl bg-emerald-500/15 text-emerald-400 border border-emerald-500/30">
              <BadgeCheck className="w-6 h-6" />
            </div>
          ) : (
            <div className="p-2.5 rounded-xl bg-rose-500/15 text-rose-400 border border-rose-500/30">
              <ShieldAlert className="w-6 h-6" />
            </div>
          )}
          <div>
            <div className="flex items-center gap-2">
              <h2 className="text-base font-bold text-slate-100">
                Carbon Credit Eligibility: {policy?.verdict || "PENDING"}
              </h2>
              <span
                className={`text-[11px] font-semibold px-2 py-0.5 rounded-full ${
                  isPass
                    ? "bg-emerald-500/20 text-emerald-300"
                    : "bg-rose-500/20 text-rose-300"
                }`}
              >
                {policy?.standard_matched}
              </span>
            </div>
            <p className="text-xs text-slate-400 mt-0.5">
              Synthesized by {orchestrator?.llm_provider_used || "CarbonFarm"} • Satellite:{" "}
              {satellite?.data_source}
            </p>
          </div>
        </div>

        <div className="flex items-center gap-2 px-4 py-2 rounded-xl bg-slate-950 border border-slate-800">
          <IndianRupee className="w-5 h-5 text-emerald-400" />
          <div>
            <div className="text-[11px] text-slate-400">Estimated Net Payout</div>
            <div className="text-lg font-bold font-mono text-emerald-300">
              ₹{Number(policy?.estimated_net_inr || 0).toLocaleString("en-IN")}
            </div>
          </div>
        </div>
      </div>

      {/* Conflict Alert */}
      {hasConflict && orchestrator?.conflict_details && (
        <div className="flex items-start gap-3 p-3.5 rounded-xl bg-rose-500/10 border border-rose-500/40 text-rose-200">
          <AlertOctagon className="w-5 h-5 text-rose-400 shrink-0 mt-0.5" />
          <div className="text-xs leading-relaxed">
            <strong className="block text-rose-300 mb-0.5">
              Multi-Agent Conflict Detected & Resolved
            </strong>
            {orchestrator.conflict_details}
          </div>
        </div>
      )}

      {/* Executive Summary */}
      {orchestrator?.executive_summary && (
        <div className="rounded-xl bg-slate-950/70 border border-slate-800 p-4">
          <div className="text-xs font-semibold text-emerald-400 uppercase tracking-wider mb-1.5">
            Agronomist Executive Summary
          </div>
          <p className="text-sm text-slate-200 leading-relaxed">
            {orchestrator.executive_summary}
          </p>
        </div>
      )}

      {/* Payout Breakdown + Recommended Actions */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
        {policy && (
          <div className="rounded-xl bg-slate-950/60 border border-slate-800 p-4 space-y-2.5">
            <div className="text-xs font-semibold text-slate-300">
              Audit & Payout Breakdown
            </div>
            <div className="grid grid-cols-2 gap-2 text-xs">
              <div className="text-slate-400">Gross Sequestration:</div>
              <div className="text-right font-mono text-slate-200">
                {policy.gross_tco2e} tCO2e
              </div>
              <div className="text-slate-400">Buffer Pool Deduction:</div>
              <div className="text-right font-mono text-amber-300">
                -{policy.buffer_pool_pct}%
              </div>
              <div className="text-slate-400">MRV & FPO Fee:</div>
              <div className="text-right font-mono text-amber-300">
                -{policy.mrv_fee_pct}%
              </div>
              <div className="text-slate-400 font-semibold">Net Issuable Credits:</div>
              <div className="text-right font-mono font-semibold text-emerald-300">
                {policy.net_issuable_tco2e} tCO2e
              </div>
            </div>
            <ul className="pt-2 border-t border-slate-800 space-y-1">
              {policy.reasons.map((r, i) => (
                <li key={i} className="text-xs text-slate-300 flex items-start gap-1.5">
                  <span className="text-emerald-400">•</span>
                  <span>{r}</span>
                </li>
              ))}
            </ul>
          </div>
        )}

        {orchestrator?.recommended_actions && (
          <div className="rounded-xl bg-slate-950/60 border border-slate-800 p-4 space-y-2.5">
            <div className="text-xs font-semibold text-slate-300">
              Actionable Next Steps for Farmer
            </div>
            <ul className="space-y-2">
              {orchestrator.recommended_actions.map((act, i) => (
                <li key={i} className="flex items-start gap-2 text-xs text-slate-200">
                  <CheckCircle className="w-4 h-4 text-emerald-400 shrink-0 mt-0.5" />
                  <span>{act}</span>
                </li>
              ))}
            </ul>
          </div>
        )}
      </div>

      {/* RAG Policy Citations */}
      {policy?.retrieved_citations?.length > 0 && (
        <div className="space-y-2">
          <div className="flex items-center gap-1.5 text-xs font-semibold text-slate-400">
            <BookOpen className="w-3.5 h-3.5" />
            Retrieved Policy RAG Citations (ChromaDB)
          </div>
          <div className="grid grid-cols-1 md:grid-cols-3 gap-2.5">
            {policy.retrieved_citations.map((c, idx) => (
              <div
                key={idx}
                className="rounded-xl bg-slate-950/60 border border-slate-800 p-3 text-[11px] text-slate-400"
              >
                <div className="font-mono text-emerald-400 mb-1">{c.source}</div>
                <p className="line-clamp-4 leading-relaxed">{c.excerpt}</p>
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}
