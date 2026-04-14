'use client';

import Card from '@/components/Card';
import StatusPill from '@/components/StatusPill';
import { useApi } from '@/lib/useApi';

type WatchlistItem = {
  ticker: string;
  recommendation_label: string;
  analysis_date: string;
  updated_at: string;
  data_status: string;
};

type WatchlistV1 = {
  items: WatchlistItem[];
  total: number;
  page: number;
  page_size: number;
};

export default function Page() {
  const { data, status, error } = useApi<WatchlistV1>('/v1/watchlist?page=1&page_size=50', {
    requiredFields: ['items', 'total', 'page', 'page_size'],
  });

  return (
    <main className="py-6">
      <Card
        title="关注"
        subtitle="来自 /api/v1/watchlist"
        right={<StatusPill status={status} />}
      >
        {status === 'loading' ? (
          <div className="text-sm text-text2">加载中…</div>
        ) : status === 'error' ? (
          <div className="text-sm text-down">加载失败：{String((error as any)?.message || error || '')}</div>
        ) : (
          <div>
            <div className="mb-3 flex items-center justify-between text-xs text-text3">
              <div>
                共 <span className="tabular-nums text-text2">{data?.total ?? '-'}</span> 条
              </div>
              <div className="tabular-nums">
                page {data?.page ?? '-'} / size {data?.page_size ?? '-'}
              </div>
            </div>

            <div className="overflow-hidden rounded-md border border-line">
              <div className="grid grid-cols-12 bg-bg2 px-3 py-2 text-xs text-text3">
                <div className="col-span-3">Ticker</div>
                <div className="col-span-2">建议</div>
                <div className="col-span-3">分析日期</div>
                <div className="col-span-4">更新时间</div>
              </div>
              <div className="divide-y divide-line">
                {(data?.items || []).length ? (
                  (data?.items || []).map((row) => (
                    <div key={`${row.ticker}-${row.updated_at}`} className="grid grid-cols-12 px-3 py-3 text-sm">
                      <div className="col-span-3 font-medium tabular-nums">{row.ticker}</div>
                      <div className="col-span-2 text-text2">{row.recommendation_label}</div>
                      <div className="col-span-3 text-text3 tabular-nums">{row.analysis_date || '—'}</div>
                      <div className="col-span-4 text-text3 tabular-nums">{row.updated_at || '—'}</div>
                    </div>
                  ))
                ) : (
                  <div className="px-3 py-6 text-sm text-text3">暂无关注标的（当前从 run_history 自动推导）。</div>
                )}
              </div>
            </div>
          </div>
        )}
      </Card>
    </main>
  );
}
