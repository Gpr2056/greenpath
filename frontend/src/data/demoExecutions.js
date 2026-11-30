const day = 24 * 60 * 60 * 1000;

function sample(id, daysAgo, values) {
  return {
    id: `demo-${id}`,
    run_id: `DEMO-${id}`,
    service_id: null,
    team_name: `DEMO · ${values.team_name}`,
    branch: 'main',
    commit_sha: 'demo-sample',
    status: values.status,
    decision: values.decision,
    duration_seconds: values.duration_seconds,
    pipeline_wall_duration_seconds: values.pipeline_wall_duration_seconds,
    cpu_utilization_pct: values.cpu_utilization_pct,
    cpu_count: 2,
    energy_it_kwh: 0,
    execution_region: 'ap-southeast-2',
    deployment_target_region: 'ap-southeast-2',
    carbon_consumed_gco2e: values.carbon_consumed_gco2e,
    carbon_saved_gco2e: values.carbon_saved_gco2e || 0,
    carbon_savings_pct: values.carbon_savings_pct || 0,
    water_total_liters: values.water_total_liters,
    water_site_liters: values.water_site_liters || 0,
    water_source_liters: values.water_source_liters || values.water_total_liters,
    water_saved_liters: values.water_saved_liters || 0,
    water_savings_pct: values.water_savings_pct || 0,
    workload_type: values.workload_type,
    measurement_source: 'demo_fixture',
    measurement_status: 'DEMO',
    carbon_status: 'DEMO_ESTIMATE',
    carbon_intensity_source: 'demo_fixture',
    water_status: 'DEMO_ESTIMATE',
    water_data_source: 'demo_fixture',
    created_at: new Date(Date.now() - daysAgo * day).toISOString(),
    demo_case: true,
    lead_time_for_changes_hours: values.lead_time_for_changes_hours,
    recovery_time_hours: values.recovery_time_hours,
    container_metrics: {
      demo_case: true,
      deployment_completed: values.deployment_completed || false,
      deployment_target_region: 'ap-southeast-2',
      containers: {},
    },
  };
}

const completedRuns = [
  [18, 2.4, 8.4, 0.012],
  [12, 3.1, 6.1, 0.016],
  [8, 4.5, 4.7, 0.020],
  [4, 5.2, 5.2, 0.019],
  [2, 3.8, 5.67, 0.023],
].map(([daysAgo, leadTime, carbon, water], index) => sample(`run-now-${index + 1}`, daysAgo, {
  team_name: 'payments-svc',
  status: 'SUCCESS',
  decision: 'RUN_NOW',
  workload_type: 'github_actions',
  deployment_completed: true,
  duration_seconds: 840 + index * 95,
  pipeline_wall_duration_seconds: 1260 + index * 110,
  cpu_utilization_pct: 28 + index * 4,
  carbon_consumed_gco2e: carbon,
  water_total_liters: water,
  water_site_liters: water * 0.2,
  water_source_liters: water * 0.8,
  lead_time_for_changes_hours: leadTime,
}));

export const demoExecutions = [
  ...completedRuns,
  sample('run-now-failed', 1, {
    team_name: 'payments-svc',
    status: 'FAILED',
    decision: 'RUN_NOW',
    workload_type: 'github_actions',
    duration_seconds: 620,
    pipeline_wall_duration_seconds: 980,
    cpu_utilization_pct: 37,
    carbon_consumed_gco2e: 2.6,
    water_total_liters: 0.004,
    recovery_time_hours: 2.4,
  }),
  sample('deferred-report', 0.5, {
    team_name: 'analytics-ml',
    status: 'DEFERRED',
    decision: 'DEFER',
    workload_type: 'github_actions',
    duration_seconds: 300,
    pipeline_wall_duration_seconds: 300,
    cpu_utilization_pct: 0,
    carbon_consumed_gco2e: 0,
    water_total_liters: 0,
    carbon_saved_gco2e: 70,
    carbon_savings_pct: 68,
    water_saved_liters: 0.05,
    water_savings_pct: 52,
  }),
  sample('denied-heavy-build', 0.25, {
    team_name: 'analytics-ml',
    status: 'DENIED',
    decision: 'DENY',
    workload_type: 'github_actions',
    duration_seconds: 90,
    pipeline_wall_duration_seconds: 120,
    cpu_utilization_pct: 0,
    carbon_consumed_gco2e: 0,
    water_total_liters: 0,
  }),
  sample('ec2-sample', 0.1, {
    team_name: 'platform-core',
    status: 'SUCCESS',
    decision: 'NOT_APPLICABLE',
    workload_type: 'aws_ec2',
    duration_seconds: 60,
    pipeline_wall_duration_seconds: null,
    cpu_utilization_pct: 18,
    carbon_consumed_gco2e: 0.03,
    water_total_liters: 0.0001,
  }),
];

const demoDeployments = demoExecutions.filter((run) => run.container_metrics.deployment_completed);
const attemptedDeployments = demoExecutions.filter((run) => run.workload_type === 'github_actions' && run.decision === 'RUN_NOW');
const failedDeployments = attemptedDeployments.filter((run) => run.status === 'FAILED');
const sum = (runs, field) => runs.reduce((total, run) => total + (run[field] || 0), 0);
const average = (runs, field) => runs.length ? sum(runs, field) / runs.length : 0;
const carbonConsumed = sum(demoExecutions, 'carbon_consumed_gco2e');
const waterConsumed = sum(demoExecutions, 'water_total_liters');

export const demoDoraMetrics = {
  deployment_frequency_per_day: Number((demoDeployments.length / 30).toFixed(2)),
  lead_time_for_changes_hours: Number(average(demoDeployments, 'lead_time_for_changes_hours').toFixed(1)),
  change_failure_rate_pct: Number(((failedDeployments.length / attemptedDeployments.length) * 100).toFixed(1)),
  mean_time_to_recovery_hours: Number(average(failedDeployments, 'recovery_time_hours').toFixed(1)),
  total_deploys: demoDeployments.length,
  total_carbon_consumed_kg: Number((carbonConsumed / 1000).toFixed(3)),
  total_carbon_saved_kg: Number((sum(demoExecutions, 'carbon_saved_gco2e') / 1000).toFixed(3)),
  total_water_consumed_liters: Number(waterConsumed.toFixed(2)),
  total_water_saved_liters: Number(sum(demoExecutions, 'water_saved_liters').toFixed(2)),
  total_water_site_liters: Number((waterConsumed * 0.2).toFixed(2)),
  total_water_source_liters: Number((waterConsumed * 0.8).toFixed(2)),
  avg_carbon_per_deploy_g: Number((average(demoDeployments, 'carbon_consumed_gco2e')).toFixed(2)),
  avg_water_per_deploy_l: Number((average(demoDeployments, 'water_total_liters')).toFixed(3)),
  data_mode: 'DEMO',
  carbon_data_status: 'DEMO DATA',
  water_data_status: 'DEMO DATA',
};
