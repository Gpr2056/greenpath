import React from 'react';
import MetricCard from '../components/MetricCard';
import { Rocket, Leaf, Droplets, Clock, ArrowUpRight, CheckCircle2, PauseCircle, XCircle } from 'lucide-react';
import { getDecisionOrResultLabel, getTaskStatusLabel } from '../utils/runLabels';
import { budgetUsage } from '../utils/budgetDisplay';

export default function DashboardOverview({ dora, runs, budgets, forecasts, activeRegion }) {
  const regionForecast = forecasts?.[activeRegion] || [];
  const maxCarbon = Math.max(1, ...regionForecast.map((slot) => slot.carbon_intensity_gco2e_per_kwh || 0));
  const forecastSources = [...new Set(regionForecast.flatMap((slot) => [
    `carbon:${slot.carbon_data_source || slot.mode || 'unknown'}`,
    `water:${slot.water_data_source || 'unknown'}`,
  ]))];

  return (
    <div className="space-y-6">
      {/* 4 Core KPIs: 2 DORA + 2 Sustainability */}
      <p className="text-[10px] font-semibold tracking-wider text-amber-400">DEMO DORA METRICS · SAMPLE EXECUTIONS ARE MARKED DEMO</p>
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        <MetricCard
          title="Deployment Frequency"
          value={`${dora?.deployment_frequency_per_day ?? 0}/day`}
          subtitle="DORA Delivery Performance"
          icon={Rocket}
          color="purple"
        />
        <MetricCard
          title="Carbon Saved"
          value={`${dora?.total_carbon_saved_kg ?? 0} kg`}
          subtitle="70 gCO₂e estimated avoided"
          icon={Leaf}
          color="emerald"
        />
        <MetricCard
          title="Water Conserved"
          value={`${dora?.total_water_saved_liters ?? 0} L`}
          subtitle="50 mL estimated avoided"
          icon={Droplets}
          color="sky"
        />
        <MetricCard
          title="Lead Time for Changes"
          value={dora?.lead_time_for_changes_hours == null ? '—' : `${dora.lead_time_for_changes_hours} hrs`}
          subtitle="Not measured yet"
          icon={Clock}
          color="amber"
        />
      </div>

      {/* Grid Carbon & Water Diurnal Forecast Curve */}
      <div className="p-6 rounded-2xl bg-surface border border-border">
        <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-2 mb-6">
          <div>
            <h3 className="text-base font-bold text-white flex items-center gap-2">
              <Leaf className="w-4 h-4 text-emerald-400" />
              {activeRegion} Grid Carbon & Water Intensity (24h Forecast)
            </h3>
            <p className="text-xs text-slate-400 mt-0.5">
              Electricity Maps data when available; clearly marked static or synthetic fallback otherwise.
            </p>
          </div>
          <div className="text-xs font-mono text-slate-400">Source: {forecastSources.join(', ') || 'NO_DATA'}</div>
        </div>

        <div className="h-48 w-full flex items-end gap-1 border-b border-border pb-7 relative">
          {regionForecast.length ? regionForecast.map((slot, index) => {
            const source = slot.carbon_data_source || slot.mode || 'unknown';
            const barColor = source === 'electricity_maps_live' ? 'bg-emerald-400' : source === 'synthetic_demo' ? 'bg-amber-400' : 'bg-slate-500';
            const height = Math.max(3, ((slot.carbon_intensity_gco2e_per_kwh || 0) / maxCarbon) * 140);
            return (
              <div key={`${slot.timestamp}-${index}`} className="flex-1 h-full flex items-end group" title={`${slot.timestamp}: ${slot.carbon_intensity_gco2e_per_kwh} gCO₂e/kWh · WUE ${slot.wue_source_l_per_kwh} L/kWh · ${source}`}>
                <div className={`w-full rounded-t ${barColor}`} style={{ height: `${height}px` }} />
              </div>
            );
          }) : <div className="absolute inset-0 flex items-center justify-center text-sm text-slate-500">Intensity data unavailable</div>}
          <div className="absolute bottom-1 left-0 right-0 flex justify-between text-[10px] font-mono text-slate-500">
            <span>Now</span><span>+6h</span><span>+12h</span><span>+18h</span><span>+24h</span>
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
              <p className="text-xs text-slate-400">GitHub Actions and EC2 samples; footprints are modeled estimates</p>
            </div>
            <span className="text-xs font-mono text-emerald-400 bg-emerald-500/10 px-2 py-0.5 rounded border border-emerald-500/20">
              {dora?.data_mode === 'DEMO' ? 'DEMO DORA AND EXECUTION SAMPLES' : `App ${dora?.data_mode || 'NO DATA'}`}
            </span>
          </div>

          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs">
              <thead className="text-[11px] uppercase tracking-wider text-slate-400 border-b border-border">
                <tr>
                  <th className="py-2.5 font-semibold">Run ID / Service</th>
                  <th className="py-2.5 font-semibold">Gate / Task State</th>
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
                      <div className="font-mono font-semibold text-slate-200">{r.run_id}{r.demo_case && <span className="ml-1 text-[9px] text-amber-400">DEMO</span>}</div>
                      <div className="text-[10px] text-slate-400">{r.team_name} · {r.branch}</div>
                    </td>
                    <td className="py-3">
                      {getDecisionOrResultLabel(r) === 'DEFER' ? (
                        <span className="inline-flex items-center gap-1 text-[11px] font-semibold text-amber-400 bg-amber-500/10 px-2 py-0.5 rounded border border-amber-500/20">
                          <PauseCircle className="w-3 h-3" /> DEFER
                        </span>
                      ) : getDecisionOrResultLabel(r) === 'RUN NOW' ? (
                        <span className="inline-flex items-center gap-1 text-[11px] font-semibold text-emerald-400 bg-emerald-500/10 px-2 py-0.5 rounded border border-emerald-500/20">
                          <CheckCircle2 className="w-3 h-3" /> RUN NOW
                        </span>
                      ) : getDecisionOrResultLabel(r) === 'DENIED' ? (
                        <span className="inline-flex items-center gap-1 text-[11px] font-semibold text-rose-400 bg-rose-500/10 px-2 py-0.5 rounded border border-rose-500/20">
                          <XCircle className="w-3 h-3" /> DENIED
                        </span>
                      ) : (
                        <span className="inline-flex items-center gap-1 text-[11px] font-semibold text-slate-400 bg-slate-500/10 px-2 py-0.5 rounded border border-slate-500/20">
                          {getDecisionOrResultLabel(r)}
                        </span>
                      )}
                    </td>
                    <td className="py-3 font-mono text-slate-300">
                      {r.execution_region}
                      {r.deployment_target_region && r.deployment_target_region !== 'unknown' && (
                        <div className="text-[10px] text-slate-500">Target: {r.deployment_target_region}</div>
                      )}
                    </td>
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
                        {getTaskStatusLabel(r.status)}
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
              {budgets?.map((b) => {
                const carbon = budgetUsage(b.carbon_consumed_gco2e, b.carbon_allocated_gco2e);
                const water = budgetUsage(b.water_consumed_liters, b.water_allocated_liters);
                const carbonSpent = Number(b.carbon_consumed_gco2e || 0);
                const waterSpent = Number(b.water_consumed_liters || 0);
                return (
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
                      <span className="text-emerald-400 font-semibold">{carbon.remainingPct.toFixed(3)}% left</span>
                    </div>
                    <div className="w-full bg-slate-800 h-1.5 rounded-full overflow-hidden">
                      <div
                        className="bg-emerald-500 h-full rounded-full transition-all"
                        style={{ width: `${carbon.usedPct}%`, minWidth: carbonSpent > 0 ? '2px' : '0' }}
                      ></div>
                    </div>
                  </div>

                  {/* Water budget meter */}
                  {b.water_allocated_liters && (
                    <div className="space-y-1 mt-2.5 pt-2 border-t border-slate-800">
                      <div className="flex justify-between text-[11px] text-slate-400 font-mono">
                        <span className="text-sky-300">Water: {b.water_consumed_liters}L / {b.water_allocated_liters}L</span>
                        <span className="text-sky-400 font-semibold">{water.remainingPct.toFixed(3)}% left</span>
                      </div>
                      <div className="w-full bg-slate-800 h-1.5 rounded-full overflow-hidden">
                        <div
                          className="bg-sky-500 h-full rounded-full transition-all"
                          style={{ width: `${water.usedPct}%`, minWidth: waterSpent > 0 ? '2px' : '0' }}
                        ></div>
                      </div>
                    </div>
                  )}
                </div>
              );})}
            </div>
          </div>

          <div className="mt-4 pt-3 border-t border-border text-[11px] text-slate-400 flex items-center justify-between">
            <span>Live budget totals · DEMO rows excluded</span>
            <span className="text-slate-300 font-mono">SNS → Slack / Email at 85% burn</span>
          </div>
        </div>
      </div>
    </div>
  );
}
