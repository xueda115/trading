'use client';

import { useMemo, useState } from 'react';
import Card from '@/components/Card';
import StatusPill from '@/components/StatusPill';
import { useApi } from '@/lib/useApi';

type StockV1 = {
  ticker: string;
  summary: string;
  recommendation_label: string;
  updated_at: string;
  data_status: string;
};

export default function Page() {
  const [ticker, setTicker] = useState('NVDA');
  const [submitted, setSubmitted] = useState(false);

  const key = useMemo(() => {
    if (!submitted) return null;
    const t = ticker.trim();
    if (!t) return null;
    return `/v1/stock/${encodeURIComponent(t)}`;
  }, [submitted, ticker]);

  const { data, status: fetchStatus, error } = useApi<StockV1>(key, {
    requiredFields: ['ticker', 'summary', 'recommendation_label', 'updated_at', 'data_status'],
  });
  const status = submitted ? fetchStatus : 'ready';

  return (
    <main className="py-6">
      <div className="grid grid-cols-12 gap-4">
        <div className="col-span-12">
          <Card
            title="个股"
            subtitle="来自 /api/v1/stock/{ticker}"
            right={<StatusPill status={status} />}
          >
            <div className="flex gap-3">
              <input
                value={ticker}
                onChange={(e) => setTicker(e.target.value)}
                className="h-10 w-full rounded-md border border-line bg-bg2 px-3 text-sm text-text1"
                placeholder="NVDA / 600519.SH"
              />
              <button
                onClick={() => setSubmitted(true)}
                className="h-10 shrink-0 rounded-md border border-line bg-bg1 px-4 text-sm text-text2 hover:text-text1"
              >
                加载
              </button>
              <a
                href={ticker.trim() ? `/stock/${encodeURIComponent(ticker.trim())}` : '/stock'}
                className="h-10 shrink-0 rounded-md border border-line bg-bg1 px-4 text-sm text-text2 hover:text-text1 flex items-center"
              >
                旧版
              </a>
            </div>

            {submitted ? (
              status === 'loading' ? (
                <div className="mt-4 text-sm text-text2">加载中…</div>
              ) : status === 'error' ? (
                <div className="mt-4 text-sm text-down">加载失败：{String((error as any)?.message || error || '')}</div>
              ) : (
                <div className="mt-4">
                  <div className="flex items-baseline justify-between">
                    <div className="text-xl font-semibold tabular-nums">{data?.ticker}</div>
                    <div className="text-sm text-text2">{data?.recommendation_label}</div>
                  </div>
                  <div className="mt-1 text-xs text-text3 tabular-nums">更新：{data?.updated_at}</div>
                  <div className="mt-4 text-sm text-text2 whitespace-pre-wrap">{data?.summary}</div>
                </div>
              )
            ) : (
              <div className="mt-4 text-sm text-text3">输入 ticker 后点击加载。</div>
            )}
          </Card>
        </div>
      </div>
    </main>
  );
}
