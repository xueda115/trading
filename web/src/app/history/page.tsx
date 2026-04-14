'use client';

import { useMemo, useState } from 'react';
import Card from '@/components/Card';
import StatusPill from '@/components/StatusPill';
import { useApi } from '@/lib/useApi';

type HistoryRow = {
  history_id: string;
  ticker: string;
  analysis_date: string;
  created_at: string;
  status: string;
  decision: string;
  summary: string;
  detail_url: string;
};

export default function Page() {
  const [ticker, setTicker] = useState('NVDA');
  const [date, setDate] = useState('2026-04-12');
  const [submitted, setSubmitted] = useState(false);

  const key = useMemo(() => {
    if (!submitted) return null;
    if (!ticker.trim() || !date.trim()) return null;
    const params = new URLSearchParams({ ticker: ticker.trim(), date: date.trim() });
    return `/history/search?${params.toString()}`;
  }, [submitted, ticker, date]);

  const { data, status: fetchStatus, error } = useApi<HistoryRow[]>(key);
  const status = submitted ? fetchStatus : 'ready';

  return (
    <main className="py-6">
      <div className="grid grid-cols-12 gap-4">
        <div className="col-span-12">
          <Card title="历史检索" subtitle="GET /history/search" right={<StatusPill status={status} />}>
            <div className="grid grid-cols-12 gap-3">
              <div className="col-span-4">
                <div className="text-xs text-text3">Ticker</div>
                <input
                  value={ticker}
                  onChange={(e) => setTicker(e.target.value)}
                  className="mt-1 h-10 w-full rounded-md border border-line bg-bg2 px-3 text-sm text-text1"
                  placeholder="NVDA / 600519.SH"
                />
              </div>
              <div className="col-span-4">
                <div className="text-xs text-text3">分析日期</div>
                <input
                  value={date}
                  onChange={(e) => setDate(e.target.value)}
                  className="mt-1 h-10 w-full rounded-md border border-line bg-bg2 px-3 text-sm text-text1"
                  placeholder="YYYY-MM-DD"
                />
              </div>
              <div className="col-span-4 flex items-end">
                <button
                  onClick={() => setSubmitted(true)}
                  className="h-10 w-full rounded-md border border-line bg-bg1 px-3 text-sm text-text2 hover:text-text1"
                >
                  查询
                </button>
              </div>
            </div>

            {submitted ? (
              status === 'loading' ? (
                <div className="mt-4 text-sm text-text2">查询中…</div>
              ) : status === 'error' ? (
                <div className="mt-4 text-sm text-down">查询失败：{String((error as any)?.message || error || '')}</div>
              ) : null
            ) : (
              <div className="mt-4 text-sm text-text3">输入 ticker 和日期后点击查询。</div>
            )}
          </Card>
        </div>

        <div className="col-span-12">
          <Card title="结果" subtitle={submitted ? `匹配条目：${(data || []).length}` : '未查询'}>
            <div className="divide-y divide-line">
              {(data || []).length ? (
                (data || []).map((row) => (
                  <a
                    key={row.history_id}
                    href={row.detail_url}
                    className="block py-3 text-sm hover:bg-bg2"
                  >
                    <div className="flex items-center justify-between">
                      <div className="font-medium tabular-nums">{row.ticker}</div>
                      <div className="text-xs text-text3 tabular-nums">{row.created_at}</div>
                    </div>
                    <div className="mt-1 text-xs text-text3 tabular-nums">
                      {row.analysis_date} · {row.decision} · {row.status}
                    </div>
                    <div className="mt-2 text-sm text-text2 line-clamp-2">{row.summary}</div>
                  </a>
                ))
              ) : (
                <div className="py-6 text-sm text-text3">暂无结果</div>
              )}
            </div>
          </Card>
        </div>
      </div>
    </main>
  );
}
