export function budgetUsage(consumed, allocated) {
  const used = Math.max(0, Number(consumed) || 0);
  const limit = Math.max(0, Number(allocated) || 0);
  const usedPct = limit > 0 ? Math.min(100, (used / limit) * 100) : 0;
  return {
    available: Math.max(0, limit - used),
    usedPct,
    remainingPct: Math.max(0, 100 - usedPct),
  };
}
