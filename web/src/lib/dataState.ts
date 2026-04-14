export type DataStatus = 'loading' | 'ready' | 'stale' | 'partial' | 'error';

export function classifyStatus(opts: {
  data: any;
  error: any;
  requiredFields?: string[];
  isStale?: boolean;
}): DataStatus {
  const { data, error, requiredFields, isStale } = opts;
  if (error) return 'error';
  if (!data) return 'loading';

  if (requiredFields?.length) {
    const missing = requiredFields.filter((k) => data?.[k] === undefined || data?.[k] === null);
    if (missing.length) return 'partial';
  }

  if (isStale) return 'stale';
  return 'ready';
}
