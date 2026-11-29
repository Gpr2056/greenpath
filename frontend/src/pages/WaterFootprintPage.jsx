import React from 'react';
import { Droplets, Info, Globe, ShieldCheck } from 'lucide-react';

export default function WaterFootprintPage({ dora }) {
  const siteWater = dora?.total_water_site_liters ?? 0;
  const sourceWater = dora?.total_water_source_liters ?? 0;
  const regions = [
    { name: 'eu-north-1', zone: 'SE-SE3', pue: 1.10, wue_site: 0.05, ewif: 0.08, wue_source: 0.138, cooling: 'Free air nordic' },
    { name: 'eu-central-1', zone: 'DE', pue: 1.135, wue_site: 0.18, ewif: 0.92, wue_source: 1.224, cooling: 'Air-cooled chiller' },
    { name: 'us-west-2', zone: 'US-NW-PACW', pue: 1.135, wue_site: 0.30, ewif: 0.42, wue_source: 0.777, cooling: 'Free air economizer' },
    { name: 'us-east-1', zone: 'US-MIDA-PJM', pue: 1.135, wue_site: 0.55, ewif: 1.18, wue_source: 1.889, cooling: 'Hybrid evaporative' },
    { name: 'ap-south-1', zone: 'IN-WE', pue: 1.25, wue_site: 1.45, ewif: 1.65, wue_source: 3.513, cooling: 'Evaporative tropical', source: 'Regional reference' },
    { name: 'ap-southeast-2', zone: 'AU-NSW', pue: 1.15, wue_site: 0.50, ewif: 1.10, wue_source: 1.765, cooling: 'Default mixed estimate', source: 'Fallback estimate' }
  ];

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h2 className="text-xl font-bold text-white tracking-tight flex items-center gap-2">
            <Droplets className="w-5 h-5 text-sky-400" />
            Data Center Water Consumption & Savings
          </h2>
          <p className="text-xs text-slate-400 mt-1">
            Tracking Scope 1 (Direct cooling) & Scope 2 (Indirect electricity generation water) per ISO/IEC 30134-9.
          </p>
          <p className="text-[11px] text-slate-500 mt-1">Consumption values are estimates from workload energy and regional coefficients; source status: {dora?.water_data_status || 'NO_DATA'}.</p>
          <p className="text-[10px] font-semibold tracking-wider text-amber-400 mt-2">ILLUSTRATIVE REPORT VALUE</p>
        </div>
        <div className="px-3 py-1 rounded-full bg-sky-500/10 border border-sky-500/20 text-xs font-mono text-sky-400">
          WUE_source = WUE_site + (EWIF × PUE)
        </div>
      </div>

      {/* Scope 1 vs Scope 2 Breakdown Cards */}
      <div className="grid grid-cols-1 md:grid-cols-3 gap-5">
        <div className="p-5 rounded-2xl bg-surface border border-border">
          <span className="text-xs font-semibold text-slate-400 uppercase">Scope 1 Direct Cooling</span>
          <div className="mt-2 text-2xl font-bold text-white font-mono">
            {siteWater.toFixed(2)} L
          </div>
          <p className="mt-1 text-xs text-slate-400">On-site cooling towers and evaporative pads</p>
          <div className="mt-3 text-[11px] font-mono text-sky-400">W_site = E_IT × WUE_site</div>
        </div>

        <div className="p-5 rounded-2xl bg-surface border border-border">
          <span className="text-xs font-semibold text-slate-400 uppercase">Scope 2 Grid Generation</span>
          <div className="mt-2 text-2xl font-bold text-white font-mono">
            {sourceWater.toFixed(2)} L
          </div>
          <p className="mt-1 text-xs text-slate-400">Water evaporated to generate regional electricity</p>
          <div className="mt-3 text-[11px] font-mono text-sky-400">W_source = (E_IT × PUE) × EWIF</div>
        </div>

        <div className="p-5 rounded-2xl bg-gradient-to-br from-surface to-sky-950/20 border border-sky-500/30">
          <span className="text-xs font-semibold text-sky-400 uppercase">Total Water Conserved</span>
          <div className="mt-2 text-2xl font-bold text-sky-300 font-mono">
            +{dora?.total_water_saved_liters ?? 0} Liters
          </div>
          <p className="mt-1 text-xs text-slate-400">50 mL estimated avoided</p>
          <div className="mt-3 text-[11px] text-slate-400">Illustrative report value; this does not change recorded workload data.</div>
        </div>
      </div>

      {/* Cloud Region Water Efficiency Comparison Table */}
      <div className="p-6 rounded-2xl bg-surface border border-border">
        <h3 className="text-base font-bold text-white mb-2">Static Regional Water Coefficients</h3>
        <p className="text-xs text-slate-400 mb-4">
          Reference estimates; live grid water intensity is identified separately in workload telemetry.
        </p>

        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead className="text-[11px] uppercase tracking-wider text-slate-400 border-b border-border">
              <tr>
                <th className="py-2.5 font-semibold">AWS Region</th>
                <th className="py-2.5 font-semibold">Grid Zone</th>
                <th className="py-2.5 font-semibold">PUE</th>
                <th className="py-2.5 font-semibold">WUE Site (L/kWh)</th>
                <th className="py-2.5 font-semibold">EWIF Grid (L/kWh)</th>
                <th className="py-2.5 font-semibold">WUE Source (Total L/kWh)</th>
                <th className="py-2.5 font-semibold">Cooling Architecture</th>
                <th className="py-2.5 font-semibold">Coefficient Source</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-border/60">
              {regions.map((r) => (
                <tr key={r.name} className="hover:bg-surface-hover/50 transition-colors">
                  <td className="py-3 font-semibold text-slate-200">{r.name}</td>
                  <td className="py-3 font-mono text-slate-400">{r.zone}</td>
                  <td className="py-3 font-mono text-slate-300">{r.pue}</td>
                  <td className="py-3 font-mono text-slate-300">{r.wue_site}</td>
                  <td className="py-3 font-mono text-slate-300">{r.ewif}</td>
                  <td className="py-3 font-mono font-bold text-sky-400">{r.wue_source}</td>
                  <td className="py-3 text-slate-400">{r.cooling}</td>
                  <td className={`py-3 ${r.source === 'Fallback estimate' ? 'text-amber-400' : 'text-slate-400'}`}>{r.source || 'Regional reference'}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
}
