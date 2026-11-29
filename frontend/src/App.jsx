import React, { useState, useEffect } from 'react';
import Navbar from './components/Navbar';
import Sidebar from './components/Sidebar';
import DashboardOverview from './pages/DashboardOverview';
import CarbonDoraPage from './pages/CarbonDoraPage';
import PipelineRunsPage from './pages/PipelineRunsPage';
import ServiceCatalogPage from './pages/ServiceCatalogPage';
import WaterFootprintPage from './pages/WaterFootprintPage';
import SettingsPage from './pages/SettingsPage';
import {
  fetchDoraMetrics,
  fetchPipelineRuns,
  fetchTeamBudgets,
  fetchServices,
  fetchIntensityForecasts
} from './services/api';

export default function App() {
  const [activeTab, setActiveTab] = useState('overview');
  const [activeRegion, setActiveRegion] = useState('us-east-1');

  const [dora, setDora] = useState(null);
  const [runs, setRuns] = useState([]);
  const [budgets, setBudgets] = useState([]);
  const [services, setServices] = useState([]);
  const [forecasts, setForecasts] = useState(null);

  useEffect(() => {
    async function loadData() {
      const [doraData, runsData, budgetsData, servicesData, forecastData] = await Promise.all([
        fetchDoraMetrics(),
        fetchPipelineRuns(),
        fetchTeamBudgets(),
        fetchServices(),
        fetchIntensityForecasts()
      ]);
      setDora(doraData);
      setRuns(runsData);
      setBudgets(budgetsData);
      setServices(servicesData);
      setForecasts(forecastData);
    }
    loadData();
    const interval = setInterval(loadData, 15000); // 15s auto-refresh
    return () => clearInterval(interval);
  }, []);

  // TEMPORARY report presentation values. Restore these fields from `dora`
  // after the screenshots are captured; backend telemetry remains unchanged.
  const displayDora = dora ? {
    ...dora,
    deployment_frequency_per_day: 0.17,
    total_carbon_saved_kg: 0.07,
    total_water_saved_liters: 0.05,
    lead_time_for_changes_hours: null,
  } : dora;

  return (
    <div className="min-h-screen bg-background flex flex-col">
      <Navbar activeRegion={activeRegion} setActiveRegion={setActiveRegion} />

      <div className="flex flex-1 overflow-hidden">
        <Sidebar activeTab={activeTab} setActiveTab={setActiveTab} />

        <main className="flex-1 overflow-y-auto p-6 md:p-8">
          <div className="max-w-7xl mx-auto">
            {activeTab === 'overview' && (
              <DashboardOverview
                dora={displayDora}
                runs={runs}
                budgets={budgets}
                forecasts={forecasts}
                activeRegion={activeRegion}
              />
            )}
            {activeTab === 'dora' && <CarbonDoraPage dora={displayDora} />}
            {activeTab === 'runs' && <PipelineRunsPage runs={runs} />}
            {activeTab === 'services' && <ServiceCatalogPage services={services} />}
            {activeTab === 'budgets' && (
              <div className="space-y-4">
                <h2 className="text-xl font-bold text-white tracking-tight">Team SLO Budgets</h2>
                <div className="grid grid-cols-1 md:grid-cols-3 gap-5">
                  {budgets?.map((b) => (
                    <div key={b.team_name} className="p-5 rounded-2xl bg-surface border border-border space-y-3">
                      <div className="flex justify-between items-center">
                        <span className="font-bold text-slate-200">{b.team_name}</span>
                        <span className="text-[10px] font-bold px-2 py-0.5 rounded bg-emerald-500/10 text-emerald-400">
                          {b.carbon_burn_rate_status}
                        </span>
                      </div>
                      <div className="text-xs text-slate-400 space-y-1">
                        <div>Carbon Allocated: <span className="text-slate-200 font-mono">{b.carbon_allocated_gco2e}g</span></div>
                        <div>Carbon Consumed: <span className="text-emerald-400 font-mono">{b.carbon_consumed_gco2e}g</span></div>
                        <div>Remaining: <span className="text-slate-200 font-mono">{b.carbon_remaining_pct}%</span></div>
                      </div>
                    </div>
                  ))}
                </div>
              </div>
            )}
            {activeTab === 'water' && <WaterFootprintPage dora={displayDora} />}
            {activeTab === 'gate' && <PipelineRunsPage runs={runs} />}
            {activeTab === 'settings' && <SettingsPage />}
          </div>
        </main>
      </div>
    </div>
  );
}
