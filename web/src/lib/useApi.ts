import useSWR from 'swr';
import { fetchJson } from './api';
import { classifyStatus, type DataStatus } from './dataState';

export function useApi<T>(
  key: string | null,
  opts?: { requiredFields?: string[]; isStale?: (data: T) => boolean }
) {
  const swr = useSWR<T>(key, (k: string) => fetchJson<T>(k));
  const stale = swr.data && opts?.isStale ? opts.isStale(swr.data) : false;
  const status: DataStatus = classifyStatus({
    data: swr.data,
    error: swr.error,
    requiredFields: opts?.requiredFields,
    isStale: stale,
  });

  return { ...swr, status };
}
