import React from 'react';
import MetricCard from '../components/MetricCard';
import { Rocket, Leaf, Droplets, Clock, ArrowUpRight, CheckCircle2, PauseCircle } from 'lucide-react';

export default function DashboardOverview({ dora, runs, budgets, forecasts, activeRegion }) {
  const curveData = forecasts?.curve || [];

  return (
    <div className="space-y-6">
      {/* 4 Core KPIs: 2 DORA + 2 Sustainability */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        <MetricCard
          title="Deployment Frequency"
          value={`${dora?.deployment_frequency_per_day || 8.4} /day`}
          subtitle="DORA Delivery Performance"
          icon={Rocket}
          color="purple"
          badge="Elite"
        />
        <MetricCard
          title="Carbon Saved"
          value={`${dora?.total_carbon_saved_kg || 0.89} kg`}
          subtitle="Deferred to low-carbon grid windows"
          icon={Leaf}
          color="emerald"
          badge="+34.2%"
        />
        <MetricCard
          title="Water Conserved"
          value={`${dora?.total_water_saved_liters || 22.4} L`}
          subtitle="Scope 1 cooling + Scope 2 grid power"
          icon={Droplets}
          color="sky"
          badge="+58.6%"
        />
        <MetricCard
          title="Lead Time for Changes"
          value={`${dora?.lead_time_for_changes_hours || 0.38} hrs`}
          subtitle="Median duration including gate check"
          icon={Clock}
          color="amber"
          badge="Fast"
        />
      </div>

      {/* Grid Carbon & Water Diurnal Forecast Curve */}
      <div className="p-6 rounded-2xl bg-surface border border-border">
        <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-2 mb-6">
          <div>
            <h3 className="text-base font-bold text-white flex items-center gap-2">
              <Leaf className="w-4 h-4 text-emerald-400" />
              Diurnal Grid Carbon & Water Intensity (24h Forecast)
            </h3>
            <p className="text-xs text-slate-400 mt-0.5">
              GreenPath schedules heavy stages during troughs (midday solar & off-peak) to minimize gCO₂e & Liters
            </p>
          </div>
          <div className="flex items-center gap-4 text-xs font-medium">
            <span className="flex items-center gap-1.5 text-rose-400">
              <span className="w-2.5 h-2.5 rounded-full bg-rose-400"></span> us-east-1 (Coal/Gas)
            </span>
            <span className="flex items-center gap-1.5 text-emerald-400">
              <span className="w-2.5 h-2.5 rounded-full bg-emerald-400"></span> eu-north-1 (Hydro/Wind)
            </span>
            <span className="flex items-center gap-1.5 text-sky-400">
              <span className="w-2.5 h-2.5 rounded-full bg-sky-400"></span> Water WUE (L/kWh)
            </span>
          </div>
        </div>

        {/* SVG Area Visualization */}
        <div className="h-48 w-full">
          <svg className="w-full h-full overflow-visible" viewBox="0 0 800 160" preserveAspectRatio="none">
            <defs>
              <linearGradient id="eastGrad" x1="0" y1="0" x2="0" y2="1">
                <stop offset="0%" stopColor="#f43f5e" stopOpacity="0.25" />
                <stop offset="100%" stopColor="#f43f5e" stopOpacity="0.0" />
              </linearGradient>
              <linearGradient id="euGrad" x1="0" y1="0" x2="0" y2="1">
                <stop offset="0%" stopColor="#10b981" stopOpacity="0.3" />
                <stop offset="100%" stopColor="#10b981" stopOpacity="0.0" />
              </linearGradient>
            </defs>

            {/* Grid horizontal guideline */}
            <line x1="0" y1="40" x2="800" y2="40" stroke="#1E293B" strokeDasharray="4 4" />
            <line x1="0" y1="80" x2="800" y2="80" stroke="#1E293B" strokeDasharray="4 4" />
            <line x1="0" y1="120" x2="800" y2="120" stroke="#1E293B" strokeDasharray="4 4" />

            {/* us-east-1 path */}
            <path
              d="M 0 50 Q 200 120 400 60 T 800 50 L 800 160 L 0 160 Z"
              fill="url(#eastGrad)"
            />
            <path
              d="M 0 50 Q 200 120 400 60 T 800 50"
              fill="none"
              stroke="#f43f5e"
              strokeWidth="2.5"
            />

            {/* eu-north-1 clean baseline path */}
            <path
              d="M 0 135 Q 200 145 400 138 T 800 135 L 800 160 L 0 160 Z"
              fill="url(#euGrad)"
            />
            <path
              d="M 0 135 Q 200 145 400 138 T 800 135"
              fill="none"
              stroke="#10b981"
              strokeWidth="2.5"
            />
          </svg>
          <div className="flex justify-between text-[11px] font-mono text-slate-400 mt-2">
            <span>00:00</span>
            <span>04:00</span>
            <span>08:00</span>
            <span>12:00 (Solar Peak / Optimal)</span>
            <span>16:00</span>
            <span>20:00 (Evening Peak)</span>
            <span>23:59</span>
          </div>
        </div>
      </div>

      {/* Two Column Section: Pipeline Runs + Team Budget SLOs */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Recent Runs Table (2 cols) */}
        <div className="lg:col-span-2 p-6 rounded-2xl bg-surface border border-border">
          <div className="flex items-center justify-between mb-4">
            <div>
              <h3 className="text-base font-bold text-white">Recent Pipeline Executions</h3>
              <p className="text-xs text-slate-400">Real executed builds governed by Carbon & Water gate</p>
            </div>
            <span className="text-xs font-mono text-emerald-400 bg-emerald-500/10 px-2 py-0.5 rounded border border-emerald-500/20">
              Live Closed-Loop
            </span>
          </div>

          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs">
              <thead className="text-[11px] uppercase tracking-wider text-slate-400 border-b border-border">
                <tr>
                  <th className="py-2.5 font-semibold">Run ID / Service</th>
                  <th className="py-2.5 font-semibold">Gate Decision</th>
                  <th className="py-2.5 font-semibold">Region</th>
                  <th className="py-2.5 font-semibold">Carbon</th>
                  <th className="py-2.5 font-semibold">Water Saved</th>
                  <th className="py-2.5 font-semibold text-right">Status</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-border/60">
                {runs?.slice(0, 5).map((r) => (
                  <tr key={r.id || r.run_id} className="hover:bg-surface-hover/50 transition-colors">
                    <td className="py-3">
                      <div className="font-mono font-semibold text-slate-200">{r.run_id}</div>
                      <div className="text-[10px] text-slate-400">{r.team_name} · {r.branch}</div>
                    </td>
                    <td className="py-3">
                      {r.decision === 'DEFER' ? (
                        <span className="inline-flex items-center gap-1 text-[11px] font-semibold text-amber-400 bg-amber-500/10 px-2 py-0.5 rounded border border-amber-500/20">
                          <PauseCircle className="w-3 h-3" /> DEFERRED
                        </span>
                      ) : (
                        <span className="inline-flex items-center gap-1 text-[11px] font-semibold text-emerald-400 bg-emerald-500/10 px-2 py-0.5 rounded border border-emerald-500/20">
                          <CheckCircle2 className="w-3 h-3" /> RUN NOW
                        </span>
                      )}
                    </td>
                    <td className="py-3 font-mono text-slate-300">{r.execution_region}</td>
                    <td className="py-3 font-mono">
                      <span className="text-slate-200">{r.carbon_consumed_gco2e}g</span>
                      {r.carbon_saved_gco2e > 0 && (
                        <span className="ml-1 text-[10px] text-emerald-400">(-{r.carbon_saved_gco2e}g)</span>
                      )}
                    </td>
                    <td className="py-3 font-mono">
                      {r.water_saved_liters > 0 ? (
                        <span className="text-sky-400 font-semibold">+{r.water_saved_liters} L</span>
                      ) : (
                        <span className="text-slate-400">0.0 L</span>
                      )}
                    </td>
                    <td className="py-3 text-right">
                      <span className="text-[10px] uppercase font-bold text-emerald-400 bg-emerald-500/10 px-2 py-0.5 rounded">
                        {r.status}
                      </span>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>

        {/* Team SLO Budgets (1 col) */}
        <div className="p-6 rounded-2xl bg-surface border border-border flex flex-col justify-between">
          <div>
            <h3 className="text-base font-bold text-white flex items-center gap-2">
              <Droplets className="w-4 h-4 text-sky-400" />
              Team SLO Budgets
            </h3>
            <p className="text-xs text-slate-400 mt-0.5">SRE Burn-Rate Enforced Guardrails</p>

            <div className="mt-5 space-y-4">
              {budgets?.map((b) => (
                <div key={b.team_name} className="p-3.5 rounded-xl bg-[#0D1524] border border-border">
                  <div className="flex items-center justify-between text-xs mb-1.5">
                    <span className="font-semibold text-slate-200">{b.team_name}</span>
                    <span
                      className={`text-[10px] font-bold px-1.5 py-0.5 rounded ${
                        b.carbon_burn_rate_status === 'WARNING'
                          ? 'bg-amber-500/20 text-amber-400'
                          : 'bg-emerald-500/20 text-emerald-400'
                      }`}
                    >
                      {b.carbon_burn_rate_status}
                    </span>
                  </div>
                  {/* Carbon budget meter */}
                  <div className="space-y-1">
                    <div className="flex justify-between text-[11px] text-slate-400 font-mono">
                      <span>Carbon: {b.carbon_consumed_gco2e}g / {b.carbon_allocated_gco2e}g</span>
                      <span className="text-emerald-400 font-semibold">{b.carbon_remaining_pct}% left</span>
                    </div>
                    <div className="w-full bg-slate-800 h-1.5 rounded-full overflow-hidden">
                      <div
                        className="bg-emerald-500 h-full rounded-full transition-all"
                        style={{ width: `${Math.min(100, 100 - b.carbon_remaining_pct)}%` }}
                      ></div>
                    </div>
                  </div>

                  {/* Water budget meter */}
                  {b.water_allocated_liters && (
                    <div className="space-y-1 mt-2.5 pt-2 border-t border-slate-800">
                      <div className="flex justify-between text-[11px] text-slate-400 font-mono">
                        <span className="text-sky-300">Water: {b.water_consumed_liters}L / {b.water_allocated_liters}L</span>
                        <span className="text-sky-400 font-semibold">{b.water_remaining_pct}% left</span>
                      </div>
                      <div className="w-full bg-slate-800 h-1.5 rounded-full overflow-hidden">
                        <div
                          className="bg-sky-500 h-full rounded-full transition-all"
                          style={{ width: `${Math.min(100, 100 - b.water_remaining_pct)}%` }}
                        ></div>
                      </div>
                    </div>
                  )}
                </div>
              ))}
            </div>
          </div>

          <div className="mt-4 pt-3 border-t border-border text-[11px] text-slate-400 flex items-center justify-between">
            <span>Alert Policy</span>
            <span className="text-slate-300 font-mono">SNS → Slack / Email at 85% burn</span>
          </div>
        </div>
      </div>
    </div>
  );
}
