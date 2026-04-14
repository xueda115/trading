'use client';

import Card from '@/components/Card';
import StatusPill from '@/components/StatusPill';
import { useApi } from '@/lib/useApi';

type HomeV1 = {
  watchlist_count: number;
  market_summary: any;
  macro_summary: any;
  watchlist_preview: any[];
};

export default function Page() {
  const { data, status, error } = useApi<HomeV1>('/v1/home', {
    requiredFields: ['watchlist_count', 'watchlist_preview', 'market_summary', 'macro_summary'],
  });

  return (
    <main className="py-6">
      <div className="grid grid-cols-12 gap-4">
        <div className="col-span-12">
          <Card
            title="首页概览"
            subtitle="来自 /api/v1/home"
            right={<StatusPill status={status} />}
          >
            {status === 'loading' ? (
              <div className="text-sm text-text2">加载中…</div>
            ) : status === 'error' ? (
              <div className="text-sm text-down">加载失败：{String((error as any)?.message || error || '')}</div>
            ) : (
              <div className="grid grid-cols-3 gap-4">
                <div>
                  <div className="text-xs text-text3">关注数量</div>
                  <div className="mt-1 text-2xl font-semibold tabular-nums">{data?.watchlist_count ?? '-'}</div>
                </div>
                <div>
                  <div className="text-xs text-text3">市场摘要</div>
                  <div className="mt-1 text-sm text-text2">
                    {(data?.market_summary?.items?.[0]?.value as string) || '—'}
                  </div>
                </div>
                <div>
                  <div className="text-xs text-text3">宏观摘要</div>
                  <div className="mt-1 text-sm text-text2">
                    {(data?.macro_summary?.items?.[0]?.value as string) || '—'}
                  </div>
                </div>
              </div>
            )}
          </Card>
        </div>

        <div className="col-span-12">
          <Card title="关注预览" subtitle="最近研究标的（V1 占位数据）">
            <div className="divide-y divide-line">
              {(data?.watchlist_preview || []).length ? (
                (data?.watchlist_preview || []).map((row: any, idx: number) => (
                  <div key={idx} className="flex items-center justify-between py-3 text-sm">
                    <div className="font-medium tabular-nums">{row?.ticker || '—'}</div>
                    <div className="text-text2">{row?.recommendation_label || row?.recommendation || '—'}</div>
                  </div>
                ))
              ) : (
                <div className="py-3 text-sm text-text3">暂无</div>
              )}
            </div>
          </Card>
        </div>
      </div>
    </main>
  );
}
