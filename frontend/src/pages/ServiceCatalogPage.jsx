import React, { useState } from 'react';
import { Boxes, Plus, Check } from 'lucide-react';

export default function ServiceCatalogPage({ services }) {
  const initialForm = {
    name: '',
    team_name: 'payments-svc',
    tier: 'standard',
    deadline_hours: 4.0,
    flexibility_pct: 50.0,
    expected_duration_seconds: 300.0,
    deferrable: true,
    carbon_cap_gco2e: 500.0,
    water_cap_liters: 30.0,
    preferred_region: 'ap-southeast-2'
  };
  const [form, setForm] = useState(initialForm);
  const [editingServiceId, setEditingServiceId] = useState(null);
  const [savedMsg, setSavedMsg] = useState('');

  const handleEdit = (service) => {
    setEditingServiceId(service.id);
    setSavedMsg('');
    setForm({
      ...initialForm,
      name: service.name,
      team_name: service.team_name || 'payments-svc',
      tier: service.tier,
      deadline_hours: service.deadline_hours,
      flexibility_pct: service.flexibility_pct,
      expected_duration_seconds: service.expected_duration_seconds,
      deferrable: service.deferrable,
      carbon_cap_gco2e: service.carbon_cap_gco2e,
      water_cap_liters: service.water_cap_liters,
      preferred_region: service.preferred_region
    });
  };

  const handleTierChange = (tier) => {
    setForm({ ...form, tier, deferrable: tier === 'critical' ? false : form.deferrable });
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    try {
      const response = await fetch('/api/services', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(form)
      });
      if (!response.ok) throw new Error(`Service save failed: ${response.status}`);
      setSavedMsg(editingServiceId === null ? 'registered' : 'updated');
      setTimeout(() => setSavedMsg(''), 3000);
    } catch (err) {
      console.error(err);
    }
  };

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h2 className="text-xl font-bold text-white tracking-tight">Golden-Path Service Catalog</h2>
          <p className="text-xs text-slate-400 mt-1">
            Registered microservices with automated green policy guardrails
          </p>
        </div>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Active Catalog (2 cols) */}
        <div className="lg:col-span-2 space-y-4">
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            {services?.map((s) => (
              <div key={s.id} className="p-5 rounded-2xl bg-surface border border-border hover:border-slate-700 transition-all">
                <div className="flex items-center justify-between">
                  <span className="font-mono font-bold text-slate-200 text-sm">{s.name}</span>
                  <div className="flex items-center gap-2">
                    <button type="button" onClick={() => handleEdit(s)} className="text-[10px] text-sky-300 hover:text-sky-200">Edit</button>
                    <span
                      className={`text-[10px] font-bold px-2 py-0.5 rounded-full uppercase ${
                      s.tier === 'critical'
                        ? 'bg-rose-500/10 text-rose-400 border border-rose-500/20'
                        : s.tier === 'standard'
                        ? 'bg-emerald-500/10 text-emerald-400 border border-emerald-500/20'
                        : 'bg-amber-500/10 text-amber-400 border border-amber-500/20'
                    }`}
                    >
                      {s.tier}
                    </span>
                  </div>
                </div>
                <div className="mt-4 space-y-1.5 text-xs text-slate-400">
                  <div className="flex justify-between">
                    <span>Completion Deadline:</span>
                    <span className="text-slate-200 font-mono">{s.deadline_hours}h</span>
                  </div>
                  <div className="flex justify-between">
                    <span>Expected Duration:</span>
                    <span className="text-slate-200 font-mono">{s.expected_duration_seconds}s</span>
                  </div>
                  <div className="flex justify-between">
                    <span>Deferral Flexibility:</span>
                    <span className="text-slate-200 font-mono">{s.deferrable ? `Yes (${s.flexibility_pct}% window)` : 'No'}</span>
                  </div>
                  <div className="flex justify-between">
                    <span>Carbon Cap:</span>
                    <span className="text-emerald-400 font-mono">{s.carbon_cap_gco2e} gCO2e</span>
                  </div>
                  <div className="flex justify-between">
                    <span>Water Cap:</span>
                    <span className="text-sky-400 font-mono">{s.water_cap_liters ?? 'Not set'}{s.water_cap_liters != null ? ' Liters' : ''}</span>
                  </div>
                  <div className="flex justify-between">
                    <span>Preferred Region:</span>
                    <span className="text-slate-200 font-mono">{s.preferred_region}</span>
                  </div>
                </div>
              </div>
            ))}
          </div>
        </div>

        {/* Register New Service Form (1 col) */}
        <div className="p-6 rounded-2xl bg-surface border border-border">
          <h3 className="font-bold text-white text-base mb-1">{editingServiceId === null ? 'Register New Service' : 'Edit Service'}</h3>
          <p className="text-xs text-slate-400 mb-4">Configure workload priority, runtime, deadline, region and flexibility</p>

          <form onSubmit={handleSubmit} className="space-y-3 text-xs">
            <div>
              <label className="text-slate-400 block mb-1">Service Name</label>
              <input
                type="text"
                required
                readOnly={editingServiceId !== null}
                value={form.name}
                onChange={(e) => setForm({ ...form, name: e.target.value })}
                placeholder="e.g. auth-gateway"
                className="w-full px-3 py-2 rounded-xl bg-[#0D1524] border border-border text-slate-200 focus:outline-none focus:border-emerald-500"
              />
            </div>

            <div>
              <label className="text-slate-400 block mb-1">Team</label>
              <select
                value={form.team_name}
                onChange={(e) => setForm({ ...form, team_name: e.target.value })}
                className="w-full px-3 py-2 rounded-xl bg-[#0D1524] border border-border text-slate-200 focus:outline-none"
              >
                <option value="payments-svc">payments-svc</option>
                <option value="platform-core">platform-core</option>
                <option value="analytics-ml">analytics-ml</option>
              </select>
            </div>

            <div>
              <label className="text-slate-400 block mb-1">Priority</label>
              <select
                value={form.tier}
                onChange={(e) => handleTierChange(e.target.value)}
                className="w-full px-3 py-2 rounded-xl bg-[#0D1524] border border-border text-slate-200 focus:outline-none"
              >
                <option value="critical">Critical</option>
                <option value="standard">Standard</option>
                <option value="batch">Batch</option>
              </select>
            </div>

            <div>
              <label className="text-slate-400 block mb-1">Preferred AWS Region</label>
              <select
                value={form.preferred_region}
                onChange={(e) => setForm({ ...form, preferred_region: e.target.value })}
                className="w-full px-3 py-2 rounded-xl bg-[#0D1524] border border-border text-slate-200 focus:outline-none"
              >
                <option value="us-east-1">us-east-1 (N. Virginia)</option>
                <option value="us-west-2">us-west-2 (Oregon)</option>
                <option value="eu-north-1">eu-north-1 (Stockholm)</option>
                <option value="ap-south-1">ap-south-1 (Mumbai)</option>
                <option value="ap-southeast-2">ap-southeast-2 (Sydney)</option>
              </select>
            </div>

            <div className="grid grid-cols-2 gap-2">
              <div>
                <label className="text-slate-400 block mb-1">Expected Duration (seconds)</label>
                <input
                  type="number"
                  min="1"
                  required
                  value={form.expected_duration_seconds}
                  onChange={(e) => setForm({ ...form, expected_duration_seconds: Number(e.target.value) })}
                  className="w-full px-3 py-2 rounded-xl bg-[#0D1524] border border-border text-slate-200 focus:outline-none"
                />
              </div>
              <div>
                <label className="text-slate-400 block mb-1">Completion Deadline (hours)</label>
                <input
                  type="number"
                  min="0"
                  step="0.25"
                  required
                  value={form.deadline_hours}
                  onChange={(e) => setForm({ ...form, deadline_hours: Number(e.target.value) })}
                  className="w-full px-3 py-2 rounded-xl bg-[#0D1524] border border-border text-slate-200 focus:outline-none"
                />
              </div>
            </div>

            <div>
              <label className="text-slate-400 block mb-1">Deferral Flexibility</label>
              <select
                value={form.deferrable ? 'yes' : 'no'}
                disabled={form.tier === 'critical'}
                onChange={(e) => setForm({ ...form, deferrable: e.target.value === 'yes' })}
                className="w-full px-3 py-2 rounded-xl bg-[#0D1524] border border-border text-slate-200 focus:outline-none disabled:opacity-60"
              >
                <option value="yes">Yes</option>
                <option value="no">No</option>
              </select>
            </div>

            <div className="grid grid-cols-2 gap-2">
              <div>
                <label className="text-slate-400 block mb-1">Carbon Cap (g)</label>
                <input
                  type="number"
                  value={form.carbon_cap_gco2e}
                  onChange={(e) => setForm({ ...form, carbon_cap_gco2e: Number(e.target.value) })}
                  className="w-full px-3 py-2 rounded-xl bg-[#0D1524] border border-border text-slate-200 focus:outline-none"
                />
              </div>
              <div>
                <label className="text-slate-400 block mb-1">Water Cap (L)</label>
                <input
                  type="number"
                  value={form.water_cap_liters ?? ''}
                  onChange={(e) => setForm({ ...form, water_cap_liters: e.target.value === '' ? null : Number(e.target.value) })}
                  className="w-full px-3 py-2 rounded-xl bg-[#0D1524] border border-border text-slate-200 focus:outline-none"
                />
              </div>
            </div>

            <button
              type="submit"
              className="w-full mt-4 py-2.5 rounded-xl bg-emerald-500 hover:bg-emerald-600 text-slate-950 font-bold transition-colors flex items-center justify-center gap-2"
            >
              {savedMsg ? <Check className="w-4 h-4" /> : editingServiceId === null ? <Plus className="w-4 h-4" /> : null}
              {savedMsg === 'registered' ? 'Registered!' : savedMsg === 'updated' ? 'Updated!' : editingServiceId === null ? 'Register Service' : 'Save Changes'}
            </button>
          </form>
        </div>
      </div>
    </div>
  );
}
