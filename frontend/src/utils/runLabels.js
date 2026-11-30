export function getDecisionOrResultLabel(run) {
  if (run?.decision === 'DEFER' || run?.status === 'DEFERRED') return 'DEFER';
  if (run?.decision === 'RUN_NOW') return 'RUN NOW';
  if (run?.decision === 'DENY' || run?.status === 'DENIED') return 'DENIED';
  return 'NOT APPLICABLE';
}

export function getTaskStatusLabel(status) {
  return status === 'SUCCESS' ? 'DONE' : (status || 'UNKNOWN').replaceAll('_', ' ');
}
