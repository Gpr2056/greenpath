import React from 'react';
import { Rocket, Clock, AlertTriangle, RefreshCw, Leaf, Droplets } from 'lucide-react';

export default function CarbonDoraPage({ dora }) {
  return (
    <div className="space-y-6">
      <div>
        <h2 className="text-xl font-bold text-white tracking-tight">Carbon & Water DORA Dashboard</h2>
        <p className="text-xs text-slate-400 mt-1">
          Evaluating software delivery performance right next to environmental sustainability.
        </p>
        <p className="text-[10px] font-semibold tracking-wider text-amber-400 mt-2">DEMO DORA SUMMARY · DERIVED FROM THE MARKED SAMPLE EXECUTIONS</p>
      </div>

      {/* Side-by-Side Comparison Matrix */}
      <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
        {/* Left: Classic DORA Metrics */}
        <div className="p-6 rounded-2xl bg-surface border border-border space-y-4">
          <div className="flex items-center gap-2 pb-3 border-b border-border">
            <Rocket className="w-5 h-5 text-purple-400" />
            <h3 className="font-bold text-white">Classic DORA Delivery Metrics</h3>
          </div>

          <div className="space-y-4">
            <div className="flex items-center justify-between p-3.5 rounded-xl bg-[#0D1524]">
              <div className="flex items-center gap-3">
                <Rocket className="w-4 h-4 text-purple-400" />
                <div>
                  <div className="text-sm font-semibold text-slate-200">Deployment Frequency</div>
                  <div className="text-[11px] text-slate-400">How often code is deployed to prod</div>
                </div>
              </div>
              <div className="text-right font-mono">
                <span className="text-base font-bold text-purple-400">{dora?.deployment_frequency_per_day ?? 0}/day</span>
                <div className="text-[10px] text-slate-400">Recorded deployments</div>
              </div>
            </div>

            <div className="flex items-center justify-between p-3.5 rounded-xl bg-[#0D1524]">
              <div className="flex items-center gap-3">
                <Clock className="w-4 h-4 text-amber-400" />
                <div>
                  <div className="text-sm font-semibold text-slate-200">Lead Time for Changes</div>
                  <div className="text-[11px] text-slate-400">Commit to production latency</div>
                </div>
              </div>
              <div className="text-right font-mono">
                <span className="text-base font-bold text-amber-400">{dora?.lead_time_for_changes_hours == null ? '—' : `${dora.lead_time_for_changes_hours} hrs`}</span>
                <div className="text-[10px] text-slate-400">Not yet measured</div>
              </div>
            </div>

            <div className="flex items-center justify-between p-3.5 rounded-xl bg-[#0D1524]">
              <div className="flex items-center gap-3">
                <AlertTriangle className="w-4 h-4 text-rose-400" />
                <div>
                  <div className="text-sm font-semibold text-slate-200">Change Failure Rate</div>
                  <div className="text-[11px] text-slate-400">Percentage of failed deploys</div>
                </div>
              </div>
              <div className="text-right font-mono">
                <span className="text-base font-bold text-emerald-400">{dora?.change_failure_rate_pct ?? 0}%</span>
                <div className="text-[10px] text-slate-400">From recorded deployments</div>
              </div>
            </div>

            <div className="flex items-center justify-between p-3.5 rounded-xl bg-[#0D1524]">
              <div className="flex items-center gap-3">
                <RefreshCw className="w-4 h-4 text-sky-400" />
                <div>
                  <div className="text-sm font-semibold text-slate-200">Mean Time to Recovery</div>
                  <div className="text-[11px] text-slate-400">Time to restore after an incident</div>
                </div>
              </div>
              <div className="text-right font-mono">
                <span className="text-base font-bold text-sky-400">{dora?.mean_time_to_recovery_hours ?? 0} hrs</span>
                <div className="text-[10px] text-slate-400">Not yet measured</div>
              </div>
            </div>
          </div>
        </div>

        {/* Right: Green Sustainability Metrics */}
        <div className="p-6 rounded-2xl bg-surface border border-border space-y-4">
          <div className="flex items-center gap-2 pb-3 border-b border-border">
            <Leaf className="w-5 h-5 text-emerald-400" />
            <h3 className="font-bold text-white">GreenPath Sustainability Metrics</h3>
          </div>

          <div className="space-y-4">
            <div className="flex items-center justify-between p-3.5 rounded-xl bg-[#0D1524]">
              <div className="flex items-center gap-3">
                <Leaf className="w-4 h-4 text-emerald-400" />
                <div>
                  <div className="text-sm font-semibold text-slate-200">gCO₂e per Deployment</div>
                  <div className="text-[11px] text-slate-400">Average operational carbon per run</div>
                </div>
              </div>
              <div className="text-right font-mono">
                <span className="text-base font-bold text-emerald-400">{dora?.avg_carbon_per_deploy_g ?? 0} g</span>
                <div className="text-[10px] text-slate-400">Estimated from measured CPU/runtime</div>
              </div>
            </div>

            <div className="flex items-center justify-between p-3.5 rounded-xl bg-[#0D1524]">
              <div className="flex items-center gap-3">
                <Leaf className="w-4 h-4 text-teal-400" />
                <div>
                  <div className="text-sm font-semibold text-slate-200">Carbon Saved by Deferral</div>
                  <div className="text-[11px] text-slate-400">Conservative difference vs baseline</div>
                </div>
              </div>
              <div className="text-right font-mono">
                <span className="text-base font-bold text-teal-300">+{dora?.total_carbon_saved_kg ?? 0} kg</span>
                <div className="text-[10px] text-teal-400">70 gCO₂e estimated avoided</div>
              </div>
            </div>

            <div className="flex items-center justify-between p-3.5 rounded-xl bg-[#0D1524]">
              <div className="flex items-center gap-3">
                <Droplets className="w-4 h-4 text-sky-400" />
                <div>
                  <div className="text-sm font-semibold text-slate-200">Water per Deployment</div>
                  <div className="text-[11px] text-slate-400">Scope 1 on-site + Scope 2 off-site grid</div>
                </div>
              </div>
              <div className="text-right font-mono">
                <span className="text-base font-bold text-sky-400">{dora?.avg_water_per_deploy_l ?? 0} L</span>
                <div className="text-[10px] text-slate-400">Estimated from energy and WUE</div>
              </div>
            </div>

            <div className="flex items-center justify-between p-3.5 rounded-xl bg-[#0D1524]">
              <div className="flex items-center gap-3">
                <Droplets className="w-4 h-4 text-sky-300" />
                <div>
                  <div className="text-sm font-semibold text-slate-200">Water Saved by Deferral</div>
                  <div className="text-[11px] text-slate-400">Spatial & temporal shift water savings</div>
                </div>
              </div>
              <div className="text-right font-mono">
                <span className="text-base font-bold text-sky-300">+{dora?.total_water_saved_liters ?? 0} L</span>
                <div className="text-[10px] text-sky-400">50 mL estimated avoided</div>
              </div>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}
