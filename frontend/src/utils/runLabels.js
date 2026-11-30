export function getDecisionOrResultLabel(run) {
  if (run?.decision === 'DEFER' || run?.status === 'DEFERRED') return 'DEFERRED';
  if (run?.decision === 'RUN_NOW') return 'RUN NOW';
  if (run?.decision === 'DENY' || run?.status === 'DENIED') return 'DENIED';
  if (run?.status === 'SUCCESS') return 'DONE';
  if (run?.status && run.status !== 'RUNNING') return run.status.replaceAll('_', ' ');
  if (run?.decision && run.decision !== 'NOT_APPLICABLE' && run.decision !== 'NOT_EVALUATED') {
    return run.decision.replaceAll('_', ' ');
  }
  return run?.status === 'RUNNING' ? 'RUNNING' : 'NOT EVALUATED';
}

export function getTaskStatusLabel(status) {
  return status === 'SUCCESS' ? 'DONE' : (status || 'UNKNOWN').replaceAll('_', ' ');
}
