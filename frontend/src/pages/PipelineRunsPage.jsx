import React, { useState } from 'react';
import { GitBranch, PauseCircle, CheckCircle2, Search, XCircle } from 'lucide-react';
import { getDecisionOrResultLabel, getTaskStatusLabel } from '../utils/runLabels';

export default function PipelineRunsPage({ runs }) {
  const [filter, setFilter] = useState('ALL');
  const [search, setSearch] = useState('');

  const filtered = (runs || []).filter((r) => {
    const matchesFilter =
      filter === 'ALL' ||
      (filter === 'DEFERRED' && r.decision === 'DEFER') ||
      (filter === 'IMMEDIATE' && r.decision === 'RUN_NOW');
    const matchesSearch =
      r.run_id?.toLowerCase().includes(search.toLowerCase()) ||
      r.team_name?.toLowerCase().includes(search.toLowerCase());
    return matchesFilter && matchesSearch;
  });

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <h2 className="text-xl font-bold text-white tracking-tight">Pipeline Executions</h2>
          <p className="text-xs text-slate-400 mt-1">Live telemetry and marked DEMO cases. Demo rows do not affect persisted runs or budgets.</p>
        </div>

        <div className="flex items-center gap-3">
          <div className="relative">
            <Search className="w-4 h-4 text-slate-400 absolute left-3 top-2.5" />
            <input
              type="text"
              placeholder="Search run ID or team..."
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              className="pl-9 pr-3 py-1.5 rounded-xl bg-surface border border-border text-xs text-slate-200 placeholder:text-slate-500 focus:outline-none focus:border-emerald-500"
            />
          </div>

          <div className="flex rounded-xl bg-surface border border-border p-1 text-xs">
            {['ALL', 'DEFERRED', 'IMMEDIATE'].map((f) => (
              <button
                key={f}
                onClick={() => setFilter(f)}
                className={`px-3 py-1 rounded-lg font-medium transition-all ${
                  filter === f
                    ? 'bg-emerald-500/10 text-emerald-400 font-semibold border border-emerald-500/20'
                    : 'text-slate-400 hover:text-slate-200'
                }`}
              >
                {f}
              </button>
            ))}
          </div>
        </div>
      </div>

      <div className="p-6 rounded-2xl bg-surface border border-border overflow-x-auto">
        <table className="w-full text-left text-xs">
          <thead className="text-[11px] uppercase tracking-wider text-slate-400 border-b border-border">
            <tr>
              <th className="py-3 font-semibold">Run ID</th>
              <th className="py-3 font-semibold">Team & Branch</th>
              <th className="py-3 font-semibold">Gate / Task State</th>
              <th className="py-3 font-semibold">Region</th>
              <th className="py-3 font-semibold">Duration</th>
              <th className="py-3 font-semibold">Carbon Consumed</th>
              <th className="py-3 font-semibold">Water Consumed</th>
              <th className="py-3 font-semibold text-right">Status</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-border/60">
            {filtered.map((r) => (
              <tr key={r.id || r.run_id} className="hover:bg-surface-hover/50 transition-colors">
                <td className="py-3.5 font-mono font-bold text-slate-200">
                  {r.run_id}{r.demo_case && <span className="ml-1 text-[9px] text-amber-400">DEMO</span>}
                  <div className="mt-1 text-[9px] uppercase tracking-wide text-slate-400">{r.workload_type} · {r.measurement_status}</div>
                  {Object.entries(r.container_metrics?.containers || {}).map(([name, metrics]) => (
                    <div key={name} className="mt-1 text-[9px] normal-case text-slate-500">
                      {name}: CPU {metrics.cpu_percent_snapshot}% · uptime {metrics.runtime_seconds ?? 'unknown'}s
                    </div>
                  ))}
                </td>
                <td className="py-3.5">
                  <div className="font-semibold text-slate-300">{r.team_name}</div>
                  <div className="text-[10px] text-slate-500 font-mono">{r.branch} @ {r.commit_sha}</div>
                </td>
                <td className="py-3.5">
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
                <td className="py-3.5 font-mono text-slate-300">
                  {r.execution_region}
                  {r.deployment_target_region && r.deployment_target_region !== 'unknown' && (
                    <div className="text-[10px] text-slate-500">Target: {r.deployment_target_region}</div>
                  )}
                </td>
                <td className="py-3.5 font-mono text-slate-300">
                  {r.duration_seconds}s
                  {r.pipeline_wall_duration_seconds ? <div className="text-[10px] text-slate-500">Pipeline wall {r.pipeline_wall_duration_seconds}s</div> : null}
                  <div className="text-[10px] text-slate-500">CPU {r.cpu_utilization_pct}%{r.cpu_count ? ` / ${r.cpu_count} cores` : ''} · {r.measurement_source}</div>
                </td>
                <td className="py-3.5 font-mono">
                  <div className="text-slate-200">~{r.carbon_consumed_gco2e} gCO2e</div>
                  <div className="text-[10px] text-slate-500">{r.carbon_status} · intensity {r.carbon_intensity_source}</div>
                  {r.carbon_saved_gco2e > 0 && (
                    <div className="text-[10px] text-emerald-400">Saved {r.carbon_saved_gco2e}g ({r.carbon_savings_pct}%)</div>
                  )}
                </td>
                <td className="py-3.5 font-mono">
                  <div className="text-sky-300">~{r.water_total_liters} L</div>
                  <div className="text-[10px] text-slate-500">{r.water_status} · {r.water_data_source}</div>
                  {r.water_saved_liters > 0 && (
                    <div className="text-[10px] text-sky-400">Saved {r.water_saved_liters}L ({r.water_savings_pct}%)</div>
                  )}
                </td>
                <td className={`py-3.5 text-right font-bold ${r.status === 'FAILED' || r.status === 'CANCELLED' ? 'text-rose-400' : 'text-emerald-400'}`}>
                  <span className={`px-2 py-0.5 rounded text-[10px] ${r.status === 'FAILED' || r.status === 'CANCELLED' ? 'bg-rose-500/10' : 'bg-emerald-500/10'}`}>{getTaskStatusLabel(r.status)}</span>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}
