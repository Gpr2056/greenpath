// API client with seamless fallback to demo data if backend is offline
const API_BASE = '/api';

export async function fetchDoraMetrics() {
  try {
    const res = await fetch(`${API_BASE}/metrics/dora-carbon-water`);
    if (res.ok) return await res.json();
  } catch (err) {
    console.warn('API offline, using cached metrics', err);
  }
  return {
    deployment_frequency_per_day: 8.4,
    lead_time_for_changes_hours: 0.38,
    change_failure_rate_pct: 2.1,
    mean_time_to_recovery_hours: 0.45,
    total_deploys: 34,
    total_carbon_consumed_kg: 1.42,
    total_carbon_saved_kg: 0.89,
    total_water_consumed_liters: 14.8,
    total_water_saved_liters: 22.4,
    avg_carbon_per_deploy_g: 41.7,
    avg_water_per_deploy_l: 0.435
  };
}

export async function fetchPipelineRuns() {
  try {
    const res = await fetch(`${API_BASE}/runs?limit=30`);
    if (res.ok) return await res.json();
  } catch (err) {
    console.warn('API offline, using cached runs', err);
  }
  return [
    {
      id: 1,
      run_id: 'run_green_8921',
      team_name: 'payments-svc',
      branch: 'main',
      commit_sha: 'a4f91c2',
      status: 'SUCCESS',
      decision: 'DEFER',
      duration_seconds: 245.0,
      cpu_utilization_pct: 54.0,
      energy_it_kwh: 0.00115,
      execution_region: 'us-east-1',
      carbon_consumed_gco2e: 36.4,
      carbon_saved_gco2e: 18.2,
      carbon_savings_pct: 33.3,
      water_total_liters: 0.38,
      water_saved_liters: 0.52,
      water_savings_pct: 57.8,
      created_at: new Date(Date.now() - 1000 * 60 * 18).toISOString()
    },
    {
      id: 2,
      run_id: 'run_green_8920',
      team_name: 'platform-core',
      branch: 'main',
      commit_sha: '3c812bb',
      status: 'SUCCESS',
      decision: 'RUN_NOW',
      duration_seconds: 120.0,
      cpu_utilization_pct: 42.0,
      energy_it_kwh: 0.00045,
      execution_region: 'eu-north-1',
      carbon_consumed_gco2e: 2.1,
      carbon_saved_gco2e: 14.8,
      carbon_savings_pct: 87.5,
      water_total_liters: 0.012,
      water_saved_liters: 0.42,
      water_savings_pct: 97.2,
      created_at: new Date(Date.now() - 1000 * 60 * 45).toISOString()
    },
    {
      id: 3,
      run_id: 'run_green_8919',
      team_name: 'analytics-ml',
      branch: 'feature/pipeline-v2',
      commit_sha: '7e10df4',
      status: 'SUCCESS',
      decision: 'DEFER',
      duration_seconds: 480.0,
      cpu_utilization_pct: 78.0,
      energy_it_kwh: 0.0028,
      execution_region: 'us-west-2',
      carbon_consumed_gco2e: 52.8,
      carbon_saved_gco2e: 24.1,
      carbon_savings_pct: 31.3,
      water_total_liters: 0.65,
      water_saved_liters: 0.88,
      water_savings_pct: 57.5,
      created_at: new Date(Date.now() - 1000 * 60 * 120).toISOString()
    }
  ];
}

export async function fetchTeamBudgets() {
  try {
    const res = await fetch(`${API_BASE}/budgets`);
    if (res.ok) return await res.json();
  } catch (err) {
    console.warn('API offline, using cached budgets', err);
  }
  return [
    {
      team_name: 'platform-core',
      carbon_allocated_gco2e: 40000.0,
      carbon_consumed_gco2e: 11420.0,
      carbon_remaining_pct: 71.5,
      carbon_burn_rate_status: 'OK',
      water_allocated_liters: 800.0,
      water_consumed_liters: 194.2,
      water_remaining_pct: 75.7,
      water_burn_rate_status: 'OK'
    },
    {
      team_name: 'payments-svc',
      carbon_allocated_gco2e: 50000.0,
      carbon_consumed_gco2e: 41200.0,
      carbon_remaining_pct: 17.6,
      carbon_burn_rate_status: 'WARNING',
      water_allocated_liters: 1000.0,
      water_consumed_liters: 820.5,
      water_remaining_pct: 17.9,
      water_burn_rate_status: 'WARNING'
    },
    {
      team_name: 'analytics-ml',
      carbon_allocated_gco2e: 80000.0,
      carbon_consumed_gco2e: 34100.0,
      carbon_remaining_pct: 57.4,
      carbon_burn_rate_status: 'OK',
      water_allocated_liters: 1500.0,
      water_consumed_liters: 580.0,
      water_remaining_pct: 61.3,
      water_burn_rate_status: 'OK'
    }
  ];
}

export async function fetchServices() {
  try {
    const res = await fetch(`${API_BASE}/services`);
    if (res.ok) return await res.json();
  } catch (err) {
    console.warn('API offline, using cached services', err);
  }
  return [
    {
      id: 1,
      name: 'checkout-api',
      team_id: 1,
      tier: 'critical',
      deadline_hours: 1.0,
      flexibility_pct: 10.0,
      carbon_cap_gco2e: 300.0,
      water_cap_liters: 25.0,
      preferred_region: 'us-east-1'
    },
    {
      id: 2,
      name: 'fraud-detector',
      team_id: 1,
      tier: 'standard',
      deadline_hours: 4.0,
      flexibility_pct: 50.0,
      carbon_cap_gco2e: 600.0,
      water_cap_liters: 50.0,
      preferred_region: 'us-east-1'
    },
    {
      id: 3,
      name: 'report-generator',
      team_id: 3,
      tier: 'batch',
      deadline_hours: 12.0,
      flexibility_pct: 80.0,
      carbon_cap_gco2e: 1500.0,
      water_cap_liters: 120.0,
      preferred_region: 'eu-north-1'
    }
  ];
}

export async function fetchIntensityForecasts() {
  try {
    const res = await fetch(`${API_BASE}/metrics/intensity-forecasts`);
    if (res.ok) return await res.json();
  } catch (err) {
    console.warn('API offline, generating fallback forecast curve', err);
  }
  
  // Synthetic 24h curve
  const hours = Array.from({ length: 24 }, (_, i) => ({
    hour: `${i}:00`,
    'us-east-1': Math.round(380 + 75 * Math.sin((i - 7) * (2 * Math.PI / 24))),
    'eu-north-1': Math.round(45 + 10 * Math.sin((i - 7) * (2 * Math.PI / 24))),
    'us-west-2': Math.round(160 + 35 * Math.sin((i - 7) * (2 * Math.PI / 24))),
    'water-us-east-1': Number((1.65 + 0.3 * Math.sin((i - 7) * (2 * Math.PI / 24))).toFixed(2)),
    'water-eu-north-1': 0.14
  }));
  return { curve: hours };
}
