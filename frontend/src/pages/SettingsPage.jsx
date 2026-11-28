import React, { useState } from 'react';
import { Sliders, Save, Check } from 'lucide-react';

export default function SettingsPage() {
  const [weights, setWeights] = useState({
    carbon: 0.5,
    water: 0.3,
    delay: 0.2
  });
  const [saved, setSaved] = useState(false);

  const handleSave = () => {
    setSaved(true);
    setTimeout(() => setSaved(false), 2500);
  };

  return (
    <div className="space-y-6 max-w-3xl">
      <div>
        <h2 className="text-xl font-bold text-white tracking-tight flex items-center gap-2">
          <Sliders className="w-5 h-5 text-emerald-400" />
          Multi-Objective Scheduling Weights
        </h2>
        <p className="text-xs text-slate-400 mt-1">
          Tune the composite scoring function: NormalizedScore = w_c(CI) + w_w(WUE) + w_d(delay).
        </p>
      </div>

      <div className="p-6 rounded-2xl bg-surface border border-border space-y-6">
        <div>
          <div className="flex justify-between text-sm font-semibold mb-2">
            <span className="text-emerald-400">Carbon Intensity Weight (w_c):</span>
            <span className="font-mono text-white">{weights.carbon}</span>
          </div>
          <input
            type="range"
            min="0"
            max="1"
            step="0.05"
            value={weights.carbon}
            onChange={(e) => setWeights({ ...weights, carbon: parseFloat(e.target.value) })}
            className="w-full accent-emerald-500 cursor-pointer"
          />
        </div>

        <div>
          <div className="flex justify-between text-sm font-semibold mb-2">
            <span className="text-sky-400">Water Intensity Weight (w_w):</span>
            <span className="font-mono text-white">{weights.water}</span>
          </div>
          <input
            type="range"
            min="0"
            max="1"
            step="0.05"
            value={weights.water}
            onChange={(e) => setWeights({ ...weights, water: parseFloat(e.target.value) })}
            className="w-full accent-sky-500 cursor-pointer"
          />
        </div>

        <div>
          <div className="flex justify-between text-sm font-semibold mb-2">
            <span className="text-amber-400">Queue Latency Penalty (w_d):</span>
            <span className="font-mono text-white">{weights.delay}</span>
          </div>
          <input
            type="range"
            min="0"
            max="1"
            step="0.05"
            value={weights.delay}
            onChange={(e) => setWeights({ ...weights, delay: parseFloat(e.target.value) })}
            className="w-full accent-amber-500 cursor-pointer"
          />
        </div>

        <div className="pt-4 border-t border-border flex items-center justify-between">
          <div className="text-xs text-slate-400">
            Total Weight: <span className="font-mono text-slate-200">{(weights.carbon + weights.water + weights.delay).toFixed(2)}</span>
          </div>
          <button
            onClick={handleSave}
            className="px-5 py-2 rounded-xl bg-emerald-500 hover:bg-emerald-600 text-slate-950 font-bold text-xs transition-colors flex items-center gap-2"
          >
            {saved ? <Check className="w-4 h-4" /> : <Save className="w-4 h-4" />}
            {saved ? 'Saved Successfully' : 'Save Weights'}
          </button>
        </div>
      </div>
    </div>
  );
}
