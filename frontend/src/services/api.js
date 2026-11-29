const API_BASE = '/api';

async function fetchJson(path, fallback, label) {
  try {
    const response = await fetch(`${API_BASE}${path}`);
    if (response.ok) return await response.json();
    console.warn(`${label} unavailable: API returned ${response.status}`);
  } catch (err) {
    console.warn(`${label} unavailable: API could not be reached`, err);
  }
  return fallback;
}

export function fetchDoraMetrics() {
  return fetchJson('/metrics/dora-carbon-water', {
    deployment_frequency_per_day: 0,
    lead_time_for_changes_hours: 0,
    change_failure_rate_pct: 0,
    mean_time_to_recovery_hours: 0,
    total_deploys: 0,
    total_carbon_consumed_kg: 0,
    total_carbon_saved_kg: 0,
    total_water_consumed_liters: 0,
    total_water_saved_liters: 0,
    avg_carbon_per_deploy_g: 0,
    avg_water_per_deploy_l: 0,
    data_mode: 'UNAVAILABLE',
    carbon_data_status: 'NO_DATA',
    water_data_status: 'NO_DATA',
  }, 'DORA and sustainability metrics');
}

export function fetchPipelineRuns() {
  return fetchJson('/runs?limit=200', [], 'Workload telemetry');
}

export function fetchTeamBudgets() {
  return fetchJson('/budgets', [], 'Team budgets');
}

export function fetchServices() {
  return fetchJson('/services', [], 'Service catalog');
}

export function fetchIntensityForecasts() {
  return fetchJson('/metrics/intensity-forecasts', {}, 'Grid intensity data');
}
