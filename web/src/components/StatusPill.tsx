import type { DataStatus } from '@/lib/dataState';

const label: Record<DataStatus, string> = {
  loading: '加载中',
  ready: '已就绪',
  stale: '可能过期',
  partial: '数据不全',
  error: '异常',
};

export default function StatusPill({ status }: { status: DataStatus }) {
  const cls =
    status === 'ready'
      ? 'border-up/40 text-up'
      : status === 'stale'
        ? 'border-accent/40 text-accent'
        : status === 'partial'
          ? 'border-accent/30 text-text2'
          : status === 'error'
            ? 'border-down/40 text-down'
            : 'border-line text-text3';

  return (
    <span
      className={`inline-flex items-center rounded-full border bg-bg2 px-2 py-1 text-xs tabular-nums ${cls}`}
    >
      {label[status]}
    </span>
  );
}
