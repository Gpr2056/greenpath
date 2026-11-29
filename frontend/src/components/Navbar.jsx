import React from 'react';
import { Leaf, Droplets, Cloud, ShieldCheck, Activity } from 'lucide-react';

export default function Navbar({ activeRegion, setActiveRegion }) {
  return (
    <header className="h-16 border-b border-border bg-surface/80 backdrop-blur-md px-6 flex items-center justify-between sticky top-0 z-40">
      <div className="flex items-center gap-3">
        <div className="w-10 h-10 rounded-xl bg-gradient-to-tr from-emerald-600 to-teal-400 flex items-center justify-center shadow-lg shadow-emerald-500/20">
          <Leaf className="w-5 h-5 text-white stroke-[2.5]" />
        </div>
        <div>
          <div className="flex items-center gap-2">
            <span className="font-extrabold text-lg tracking-tight bg-gradient-to-r from-emerald-400 via-teal-300 to-sky-400 bg-clip-text text-transparent">
              GreenPath IDP
            </span>
            <span className="text-[10px] uppercase font-bold tracking-wider px-2 py-0.5 rounded-full bg-emerald-500/10 text-emerald-400 border border-emerald-500/20">
              AWS Cloud
            </span>
          </div>
          <p className="text-xs text-slate-400 font-medium">Carbon & Water Aware Platform Engineering</p>
        </div>
      </div>

      <div className="flex items-center gap-4">
        {/* Live Grid Status */}
        <div className="hidden md:flex items-center gap-3 px-3.5 py-1.5 rounded-lg bg-surface border border-border text-xs">
          <div className="flex items-center gap-1.5 text-emerald-400">
            <span className="w-2 h-2 rounded-full bg-emerald-400 animate-pulse"></span>
            <span className="font-semibold">Electricity Maps v3</span>
          </div>
          <span className="text-slate-600">|</span>
          <div className="flex items-center gap-1 text-slate-300">
            <Cloud className="w-3.5 h-3.5 text-sky-400" />
            <span>Region:</span>
            <select
              value={activeRegion}
              onChange={(e) => setActiveRegion(e.target.value)}
              className="bg-transparent text-emerald-400 font-medium focus:outline-none cursor-pointer"
            >
              <option value="us-east-1" className="bg-surface text-slate-200">us-east-1 (N. Virginia)</option>
              <option value="us-west-2" className="bg-surface text-slate-200">us-west-2 (Oregon)</option>
              <option value="eu-north-1" className="bg-surface text-slate-200">eu-north-1 (Stockholm)</option>
              <option value="ap-south-1" className="bg-surface text-slate-200">ap-south-1 (Mumbai)</option>
              <option value="ap-southeast-2" className="bg-surface text-slate-200">ap-southeast-2 (Sydney)</option>
            </select>
          </div>
        </div>

        {/* User profile badge */}
        <div className="flex items-center gap-2.5 pl-3 border-l border-border">
          <div className="w-8 h-8 rounded-full bg-emerald-500/20 border border-emerald-500/40 flex items-center justify-center text-xs font-bold text-emerald-300">
            GP
          </div>
          <div className="hidden sm:block text-left">
            <div className="text-xs font-semibold text-slate-200">Platform Engineer</div>
            <div className="text-[10px] text-emerald-400 font-mono">Team 12</div>
          </div>
        </div>
      </div>
    </header>
  );
}
