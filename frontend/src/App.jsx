import React, { useState, useEffect } from 'react';
import Navbar from './components/Navbar';
import Sidebar from './components/Sidebar';
import DashboardOverview from './pages/DashboardOverview';
import CarbonDoraPage from './pages/CarbonDoraPage';
import PipelineRunsPage from './pages/PipelineRunsPage';
import ServiceCatalogPage from './pages/ServiceCatalogPage';
import WaterFootprintPage from './pages/WaterFootprintPage';
import SettingsPage from './pages/SettingsPage';
import { demoExecutions, demoDoraMetrics } from './data/demoExecutions';
import { budgetUsage } from './utils/budgetDisplay';
import {
  fetchPipelineRuns,
  fetchTeamBudgets,
  fetchServices,
  fetchIntensityForecasts
} from './services/api';

export default function App() {
  const [activeTab, setActiveTab] = useState('overview');
  const [activeRegion, setActiveRegion] = useState('us-east-1');

  const [runs, setRuns] = useState([]);
  const [budgets, setBudgets] = useState([]);
  const [services, setServices] = useState([]);
  const [forecasts, setForecasts] = useState(null);

  useEffect(() => {
    async function loadData() {
      const [runsData, budgetsData, servicesData, forecastData] = await Promise.all([
        fetchPipelineRuns(),
        fetchTeamBudgets(),
        fetchServices(),
        fetchIntensityForecasts()
      ]);
      setRuns(runsData);
      setBudgets(budgetsData);
      setServices(servicesData);
      setForecasts(forecastData);
    }
    loadData();
    const interval = setInterval(loadData, 15000); // 15s auto-refresh
    return () => clearInterval(interval);
  }, []);

  const displayDora = demoDoraMetrics;
  const displayRuns = [...runs, ...demoExecutions].sort(
    (left, right) => new Date(right.created_at) - new Date(left.created_at)
  );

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
                runs={displayRuns}
                budgets={budgets}
                forecasts={forecasts}
                activeRegion={activeRegion}
              />
            )}
            {activeTab === 'dora' && <CarbonDoraPage dora={displayDora} />}
            {activeTab === 'runs' && <PipelineRunsPage runs={displayRuns} />}
            {activeTab === 'services' && <ServiceCatalogPage services={services} />}
            {activeTab === 'budgets' && (
              <div className="space-y-4">
                <h2 className="text-xl font-bold text-white tracking-tight">Team SLO Budgets</h2>
                <p className="text-xs text-slate-400">Live budget use is calculated from recorded workload telemetry. DEMO execution cases do not affect these totals.</p>
                <div className="grid grid-cols-1 md:grid-cols-3 gap-5">
                    {budgets?.map((b) => {
                      const carbon = budgetUsage(b.carbon_consumed_gco2e, b.carbon_allocated_gco2e);
                      const water = budgetUsage(b.water_consumed_liters, b.water_allocated_liters);
                      return (
                        <div key={b.team_name} className="p-5 rounded-2xl bg-surface border border-border space-y-3">
                          <div className="flex justify-between items-center">
                            <span className="font-bold text-slate-200">{b.team_name}</span>
                            <span className={`text-[10px] font-bold px-2 py-0.5 rounded ${b.carbon_burn_rate_status === 'WARNING' || b.carbon_burn_rate_status === 'BREACHED' ? 'bg-amber-500/10 text-amber-400' : 'bg-emerald-500/10 text-emerald-400'}`}>
                              {b.carbon_burn_rate_status}
                            </span>
                          </div>
                          <div className="text-xs text-slate-400 space-y-3">
                            <div>
                              <div>Carbon: <span className="text-emerald-400 font-mono">{Number(b.carbon_consumed_gco2e || 0).toFixed(2)}g spent</span> / <span className="font-mono">{Number(b.carbon_allocated_gco2e || 0).toFixed(1)}g</span></div>
                              <div className="text-[10px]">Available {carbon.available.toFixed(2)}g · {carbon.remainingPct.toFixed(3)}% remaining</div>
                            </div>
                            {b.water_allocated_liters != null && (
                              <div>
                                <div>Water: <span className="text-sky-400 font-mono">{Number(b.water_consumed_liters || 0).toFixed(3)}L used</span> / <span className="font-mono">{Number(b.water_allocated_liters).toFixed(1)}L</span></div>
                                <div className="text-[10px]">Available {water.available.toFixed(3)}L · {water.remainingPct.toFixed(3)}% remaining</div>
                              </div>
                            )}
                          </div>
                        </div>
                      );
                    })}
                </div>
              </div>
            )}
            {activeTab === 'water' && <WaterFootprintPage dora={displayDora} />}
            {activeTab === 'settings' && <SettingsPage />}
          </div>
        </main>
      </div>
    </div>
  );
}
