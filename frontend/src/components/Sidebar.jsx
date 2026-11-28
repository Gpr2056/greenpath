import React from 'react';
import {
  LayoutDashboard,
  BarChart3,
  GitBranch,
  Boxes,
  PieChart,
  Droplets,
  Sliders,
  ShieldAlert
} from 'lucide-react';

const navItems = [
  { id: 'overview', label: 'Platform Overview', icon: LayoutDashboard },
  { id: 'dora', label: 'Carbon-Water DORA', icon: BarChart3 },
  { id: 'runs', label: 'Pipeline Executions', icon: GitBranch },
  { id: 'services', label: 'Service Catalog', icon: Boxes },
  { id: 'budgets', label: 'Team SLO Budgets', icon: PieChart },
  { id: 'water', label: 'Water Footprint', icon: Droplets, highlight: true },
  { id: 'gate', label: 'Gate Decision Log', icon: ShieldAlert },
  { id: 'settings', label: 'Objective Weights', icon: Sliders },
];

export default function Sidebar({ activeTab, setActiveTab }) {
  return (
    <aside className="w-64 border-r border-border bg-surface/50 backdrop-blur-sm p-4 flex flex-col justify-between shrink-0">
      <div className="space-y-1">
        <div className="px-3 py-2 text-[11px] font-bold uppercase tracking-wider text-slate-400">
          Core Platform
        </div>
        {navItems.map((item) => {
          const Icon = item.icon;
          const isActive = activeTab === item.id;
          return (
            <button
              key={item.id}
              onClick={() => setActiveTab(item.id)}
              className={`w-full flex items-center gap-3 px-3 py-2.5 rounded-xl text-sm font-medium transition-all ${
                isActive
                  ? 'bg-emerald-500/10 text-emerald-400 border border-emerald-500/20 font-semibold shadow-sm'
                  : 'text-slate-400 hover:text-slate-200 hover:bg-surface-hover'
              }`}
            >
              <Icon className={`w-4 h-4 ${isActive ? (item.highlight ? 'text-sky-400' : 'text-emerald-400') : 'text-slate-400'}`} />
              <span>{item.label}</span>
              {item.highlight && (
                <span className="ml-auto text-[9px] font-bold px-1.5 py-0.5 rounded bg-sky-500/10 text-sky-400 border border-sky-500/20">
                  NEW
                </span>
              )}
            </button>
          );
        })}
      </div>

      {/* EC2 Live Status Badge */}
      <div className="p-3.5 rounded-xl bg-gradient-to-br from-surface to-[#0D1524] border border-border space-y-2">
        <div className="flex items-center justify-between text-xs">
          <span className="text-slate-400">AWS Compute</span>
          <span className="text-emerald-400 font-mono text-[11px] font-semibold flex items-center gap-1">
            <span className="w-1.5 h-1.5 rounded-full bg-emerald-400 animate-pulse"></span>
            t3.micro
          </span>
        </div>
        <div className="text-[11px] text-slate-400">
          Memory: <span className="text-slate-200 font-mono">1GB + 2GB Swap</span>
        </div>
        <div className="w-full bg-slate-800 h-1.5 rounded-full overflow-hidden">
          <div className="bg-emerald-500 h-full w-[38%] rounded-full"></div>
        </div>
      </div>
    </aside>
  );
}
