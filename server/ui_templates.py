HOME_HTML = """
<!doctype html>
<html lang="zh-CN">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>TradingAgents 首页</title>
  <style>
    :root {
      --bg: #0b0e11;
      --bg-soft: #12161c;
      --panel: #171c23;
      --panel-2: #1d232b;
      --line: rgba(39, 48, 58, 0.92);
      --line-strong: rgba(66, 76, 88, 0.92);
      --text: #f3f5f7;
      --muted: #aab4c0;
      --muted-2: #7e8996;
      --accent: #c6a56a;
      --buy: #3fa36b;
      --sell: #c96060;
      --hold: #c6a56a;
      --blue: #4e5b68;
      --radius: 14px;
      --shadow: 0 12px 24px rgba(0, 0, 0, 0.22);
      --mono: ui-monospace, SFMono-Regular, Menlo, Consolas, monospace;
    }
    * { box-sizing: border-box; }
    html { color-scheme: dark; }
    body {
      margin: 0;
      min-height: 100vh;
      color: var(--text);
      font-family: "Segoe UI", "PingFang SC", "Microsoft YaHei", sans-serif;
      background: linear-gradient(180deg, var(--bg-soft), var(--bg));
    }
    h1, h2, h3, p { margin: 0; }
    a { color: inherit; }
    .shell {
      width: min(1440px, calc(100% - 36px));
      margin: 0 auto;
      padding: 18px 0 36px;
    }
    .topbar, .panel, .watch-card, .rec-card, .brief-card, .status-card, .hero-card {
      border: 1px solid var(--line);
      border-radius: var(--radius);
      background: linear-gradient(180deg, rgba(23, 28, 35, 0.98), rgba(18, 22, 28, 0.98));
      box-shadow: var(--shadow);
    }
    .topbar {
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 16px;
      padding: 14px 18px;
      margin-bottom: 14px;
    }
    .brand {
      display: flex;
      align-items: center;
      gap: 14px;
      min-width: 0;
    }
    .brand-mark {
      width: 34px;
      height: 34px;
      border-radius: 10px;
      display: grid;
      place-items: center;
      color: #12161c;
      background: linear-gradient(135deg, #d7bc87, #c6a56a);
      font-size: 12px;
      font-weight: 800;
      letter-spacing: .14em;
    }
    .brand-copy h1 {
      font-size: 20px;
      font-weight: 700;
      letter-spacing: -.02em;
    }
    .brand-copy p {
      margin-top: 4px;
      color: var(--muted);
      font-size: 12px;
    }
    .nav {
      display: flex;
      gap: 10px;
      flex-wrap: wrap;
      align-items: center;
    }
    .nav a {
      display: inline-flex;
      align-items: center;
      min-height: 36px;
      padding: 0 12px;
      text-decoration: none;
      font-size: 13px;
      font-weight: 700;
      border-radius: 999px;
      border: 1px solid var(--line);
      background: rgba(255,255,255,0.02);
    }
    .nav a.primary {
      border-color: rgba(198, 165, 106, 0.32);
      background: rgba(198, 165, 106, 0.12);
      color: #f1e5cf;
    }
    .opbar {
      display: grid;
      grid-template-columns: minmax(0, 1fr) 140px 140px;
      gap: 12px;
      align-items: center;
      padding: 14px 18px;
      margin-bottom: 14px;
    }
    .field {
      display: grid;
      gap: 6px;
    }
    .field label {
      color: var(--muted);
      font-size: 11px;
      text-transform: uppercase;
      letter-spacing: .12em;
      font-weight: 700;
    }
    .field-hint {
      color: var(--muted-2);
      font-size: 12px;
      white-space: nowrap;
      overflow: hidden;
      text-overflow: ellipsis;
    }
    input, button {
      height: 42px;
      border-radius: 12px;
      border: 1px solid var(--line);
      font: inherit;
    }
    input {
      width: 100%;
      padding: 0 14px;
      background: #0f141a;
      color: var(--text);
      outline: none;
    }
    button {
      cursor: pointer;
      padding: 0 14px;
      color: var(--text);
      background: rgba(255,255,255,0.02);
      font-weight: 700;
    }
    .btn-primary {
      color: #12161c;
      background: linear-gradient(135deg, #d8c08f, #c6a56a 62%, #b89459);
      border-color: rgba(198, 165, 106, 0.22);
      font-weight: 800;
    }
    .hero-grid {
      display: grid;
      grid-template-columns: 1fr;
      gap: 14px;
      align-items: start;
      margin-bottom: 14px;
    }
    .hero-card, .panel { padding: 18px; }
    .hero-card {
      display: grid;
      gap: 14px;
    }
    .hero-head {
      display: flex;
      justify-content: space-between;
      gap: 14px;
      align-items: flex-start;
    }
    .hero-title h2, .panel-head h2 {
      font-size: 18px;
      font-weight: 700;
      letter-spacing: -.01em;
    }
    .hero-title p, .panel-head p, .muted {
      color: var(--muted);
      font-size: 13px;
      line-height: 1.55;
    }
    .metrics-strip {
      display: grid;
      grid-template-columns: repeat(4, minmax(0, 1fr));
      gap: 10px;
    }
    .status-card {
      padding: 14px;
      min-height: 88px;
    }
    .status-card span {
      display: block;
      color: var(--muted-2);
      font-size: 11px;
      letter-spacing: .1em;
      text-transform: uppercase;
    }
    .status-card strong {
      display: block;
      margin-top: 8px;
      font-size: 22px;
      font-weight: 700;
      font-variant-numeric: tabular-nums;
      font-family: var(--mono);
    }
    .signal-muted {
      color: var(--muted-2);
    }
    .signal-warn {
      color: #d9c08d;
    }
    .signal-risk {
      color: #d98585;
    }
    .status-card p {
      margin-top: 8px;
      color: var(--muted);
      font-size: 12px;
      line-height: 1.5;
    }
    .quick-stats {
      display: grid;
      gap: 10px;
    }
    .quick-tags {
      display: flex;
      flex-wrap: wrap;
      gap: 8px;
      margin: -2px 0 14px;
    }
    .quick-tag {
      display: inline-flex;
      align-items: center;
      min-height: 30px;
      padding: 0 10px;
      border-radius: 999px;
      border: 1px solid var(--line);
      background: rgba(255,255,255,0.02);
      color: var(--text);
      font-size: 12px;
      font-weight: 700;
      cursor: pointer;
    }
    .main-layout {
      display: grid;
      grid-template-columns: minmax(0, 1fr) 320px;
      gap: 14px;
    }
    .section-stack {
      display: grid;
      gap: 14px;
    }
    .panel-head {
      display: flex;
      align-items: flex-start;
      justify-content: space-between;
      gap: 12px;
      margin-bottom: 14px;
    }
    .watch-grid {
      display: grid;
      grid-template-columns: repeat(3, minmax(0, 1fr));
      gap: 12px;
    }
    .watch-grid.layout-featured {
      grid-template-columns: repeat(2, minmax(0, 1fr));
    }
    .watch-grid.layout-featured .watch-card {
      min-height: 100%;
    }
    .watch-grid.layout-compact {
      grid-template-columns: repeat(2, minmax(0, 1fr));
    }
    .panel-tools {
      display: inline-flex;
      align-items: center;
      gap: 10px;
      color: var(--muted);
      font-size: 12px;
    }
    .panel-tools a {
      text-decoration: none;
      color: #f1e5cf;
      font-weight: 700;
    }
    .brief-copy.tight, .rec-summary.tight {
      display: -webkit-box;
      -webkit-box-orient: vertical;
      -webkit-line-clamp: 2;
      overflow: hidden;
    }
    .watch-footnote {
      margin-top: 12px;
      color: var(--muted);
      font-size: 12px;
      line-height: 1.6;
    }
    .watch-card, .rec-card, .brief-card {
      padding: 16px;
    }
    .watch-head, .rec-head, .brief-head {
      display: flex;
      justify-content: space-between;
      gap: 12px;
      align-items: flex-start;
    }
    .watch-name {
      display: grid;
      gap: 4px;
      min-width: 0;
    }
    .watch-name h3, .rec-head h3, .brief-head h3 {
      font-size: 16px;
      line-height: 1.35;
    }
    .ticker {
      color: var(--muted);
      font-size: 12px;
      font-family: var(--mono);
      letter-spacing: .04em;
    }
    .price-row {
      display: grid;
      grid-template-columns: repeat(2, minmax(0, 1fr));
      gap: 8px;
      margin-top: 12px;
    }
    .mini-metric {
      padding: 10px 12px;
      border-radius: 12px;
      border: 1px solid rgba(39, 48, 58, 0.92);
      background: rgba(255,255,255,0.015);
    }
    .mini-metric span {
      display: block;
      color: var(--muted-2);
      font-size: 11px;
      text-transform: uppercase;
      letter-spacing: .08em;
    }
    .mini-metric strong {
      display: block;
      margin-top: 5px;
      font-size: 18px;
      font-weight: 700;
      font-variant-numeric: tabular-nums;
    }
    .pill-row, .action-row {
      display: flex;
      flex-wrap: wrap;
      gap: 8px;
      margin-top: 12px;
    }
    .pill, .tag {
      display: inline-flex;
      align-items: center;
      min-height: 28px;
      padding: 0 10px;
      border-radius: 999px;
      border: 1px solid var(--line);
      background: rgba(255,255,255,0.03);
      font-size: 12px;
      font-weight: 700;
      white-space: nowrap;
    }
    .decision.buy { color: #d9eadf; background: rgba(63, 163, 107, 0.12); border-color: rgba(63, 163, 107, 0.26); }
    .decision.sell { color: #f0d9d9; background: rgba(201, 96, 96, 0.12); border-color: rgba(201, 96, 96, 0.26); }
    .decision.hold { color: #eadbbc; background: rgba(198, 165, 106, 0.12); border-color: rgba(198, 165, 106, 0.26); }
    .change.changed { color: #f1dfbf; background: rgba(198, 165, 106, 0.12); border-color: rgba(198, 165, 106, 0.28); }
    .change.stable { color: #d8dee6; background: rgba(78, 91, 104, 0.18); border-color: rgba(78, 91, 104, 0.34); }
    .data.stale { color: #d8dee6; background: rgba(78, 91, 104, 0.18); }
    .data.failed { color: #f0d9d9; background: rgba(201, 96, 96, 0.12); }
    .watch-summary, .rec-summary, .brief-copy {
      margin-top: 12px;
      color: var(--muted);
      font-size: 13px;
      line-height: 1.65;
      min-height: 42px;
    }
    .action-row a, .action-row button {
      display: inline-flex;
      align-items: center;
      justify-content: center;
      min-height: 34px;
      padding: 0 12px;
      border-radius: 10px;
      text-decoration: none;
      border: 1px solid var(--line);
      background: rgba(255,255,255,0.02);
      color: var(--text);
      font-size: 13px;
      font-weight: 700;
    }
    .action-row .secondary {
      color: var(--muted);
    }
    .action-row .ghost {
      background: rgba(198, 165, 106, 0.1);
      color: #f1e5cf;
    }
    .brief-list, .rec-list {
      display: grid;
      gap: 12px;
    }
    .brief-card {
      display: grid;
      gap: 8px;
    }
    .brief-grid {
      display: grid;
      grid-template-columns: 150px minmax(0, 1fr) 160px;
      gap: 10px;
      color: var(--muted);
      font-size: 13px;
      line-height: 1.55;
    }
    .side-rail {
      position: sticky;
      top: 18px;
      display: grid;
      gap: 14px;
    }
    .source-note {
      padding-top: 10px;
      margin-top: 10px;
      border-top: 1px solid rgba(39, 48, 58, 0.92);
      color: var(--muted);
      font-size: 12px;
      line-height: 1.55;
    }
    .empty {
      color: var(--muted);
      font-size: 14px;
      line-height: 1.7;
    }
    .empty-shell {
      display: grid;
      gap: 10px;
      min-height: 180px;
      align-content: center;
      justify-items: start;
    }
    .skeleton {
      overflow: hidden;
      position: relative;
    }
    .skeleton::after {
      content: "";
      position: absolute;
      inset: 0;
      transform: translateX(-100%);
      background: linear-gradient(90deg, transparent, rgba(255,255,255,0.06), transparent);
      animation: shimmer 1.3s infinite;
    }
    .skeleton-line {
      height: 12px;
      border-radius: 999px;
      background: rgba(255,255,255,0.05);
    }
    .skeleton-card {
      padding: 16px;
      border-radius: 14px;
      border: 1px solid rgba(39, 48, 58, 0.92);
      background: rgba(255,255,255,0.015);
      display: grid;
      gap: 10px;
    }
    @keyframes shimmer {
      100% { transform: translateX(100%); }
    }
    @media (max-width: 1120px) {
      .watch-grid { grid-template-columns: repeat(2, minmax(0, 1fr)); }
      .brief-grid { grid-template-columns: 1fr; }
    }
    @media (max-width: 960px) {
      .topbar, .opbar, .hero-grid, .main-layout, .metrics-strip, .watch-grid, .price-row {
        grid-template-columns: 1fr;
      }
      .topbar { flex-direction: column; align-items: flex-start; }
      .side-rail { position: static; }
    }
  </style>
</head>
<body>
  <main class="shell">
    <header class="topbar">
      <div class="brand">
        <div class="brand-mark">TA</div>
        <div class="brand-copy">
          <h1>股票分析 Dashboard</h1>
          <p>今天发生了什么</p>
        </div>
      </div>
      <nav class="nav">
        <a class="primary" href="/">首页</a>
        <a href="/research">分析控制台</a>
        <a href="/history">历史查询</a>
      </nav>
    </header>

    <section class="topbar opbar">
      <div class="field">
        <label for="watchAddTicker">股票搜索 / 输入</label>
        <div class="field-hint">示例：NVDA、AAPL、600519.SH、000001.SZ</div>
        <input id="watchAddTicker" placeholder="输入股票代码，例如 NVDA 或 600519.SH" />
      </div>
      <button id="watchAddBtn" class="btn-primary" type="button">加入关注</button>
      <button type="button" onclick="loadHome()">刷新摘要</button>
    </section>
    <div class="quick-tags">
      <button class="quick-tag" type="button" onclick="fillWatchInput('NVDA')">NVDA</button>
      <button class="quick-tag" type="button" onclick="fillWatchInput('AAPL')">AAPL</button>
      <button class="quick-tag" type="button" onclick="fillWatchInput('TSLA')">TSLA</button>
      <button class="quick-tag" type="button" onclick="fillWatchInput('600519.SH')">600519.SH</button>
    </div>

    <section class="hero-grid">
      <article class="hero-card">
        <div class="hero-head">
          <div class="hero-title">
            <h2>关注股票</h2>
            <p>收盘后自动更新关注结果，优先提示变化与风险。</p>
          </div>
          <span class="pill change stable" id="watchHeroDate">最新日期 —</span>
        </div>
        <div class="metrics-strip">
          <article class="status-card">
            <span>关注池</span>
            <strong id="watchCount">0</strong>
            <p>当前关注股票数量</p>
          </article>
          <article class="status-card">
            <span>今日新增变化</span>
            <strong id="changeCount">0</strong>
            <p>有新信号、结论变更、风险新增</p>
          </article>
          <article class="status-card">
            <span>风险上升标的</span>
            <strong id="riskCount">0</strong>
            <p>需要优先复核的关注对象</p>
          </article>
          <article class="status-card">
            <span>推荐观察数</span>
            <strong id="recCount">0</strong>
            <p>来自热点板块与异动标的</p>
          </article>
        </div>
      </article>

    </section>

    <div class="main-layout">
      <section class="section-stack">
        <article class="panel">
          <div class="panel-head">
            <div>
              <h2>股票池</h2>
              <p>从关注池直接进入完整分析，不把重新输入代码作为主流程。</p>
            </div>
            <div class="panel-tools">
              <span class="pill data stale" id="latestDay">最新日期 —</span>
              <a id="watchlistLink" href="/history">查看全部关注</a>
            </div>
          </div>
          <div class="watch-grid" id="watchGrid">
            <div class="skeleton-card skeleton"><div class="skeleton-line"></div><div class="skeleton-line" style="width:56%;"></div><div class="skeleton-line" style="height:40px;"></div></div>
            <div class="skeleton-card skeleton"><div class="skeleton-line"></div><div class="skeleton-line" style="width:56%;"></div><div class="skeleton-line" style="height:40px;"></div></div>
            <div class="skeleton-card skeleton"><div class="skeleton-line"></div><div class="skeleton-line" style="width:56%;"></div><div class="skeleton-line" style="height:40px;"></div></div>
          </div>
        </article>

        <article class="panel">
          <div class="panel-head">
            <div>
              <h2>今日分析纪要</h2>
              <p>首页只保留最近 2 至 3 天的重点变化，完整回看请进入历史页。</p>
            </div>
          </div>
          <div class="brief-list" id="timelineList">
            <div class="skeleton-card skeleton"><div class="skeleton-line"></div><div class="skeleton-line"></div><div class="skeleton-line" style="width:72%;"></div></div>
            <div class="skeleton-card skeleton"><div class="skeleton-line"></div><div class="skeleton-line"></div><div class="skeleton-line" style="width:72%;"></div></div>
          </div>
        </article>
      </section>

      <aside class="side-rail">
        <section class="panel quick-stats">
          <article class="status-card">
            <span>运行状态</span>
            <strong id="schedulerStatus">加载中...</strong>
            <p id="schedulerNote">正在读取自动分析状态</p>
          </article>
          <article class="status-card">
            <span>覆盖市场</span>
            <strong id="coverageMarkets">—</strong>
            <p>支持按市场时区收盘后自动更新</p>
          </article>
          <article class="status-card">
            <span>最近运行</span>
            <strong id="lastRunAt">—</strong>
            <p>今日新增变化 <span id="newChangeCount">0</span> 项</p>
          </article>
        </section>
        <section class="panel">
          <div class="panel-head">
            <div>
              <h2>推荐摘要</h2>
              <p>每条推荐只保留一句摘要，完整内容进入个股详情页。</p>
            </div>
          </div>
          <div class="rec-list" id="recommendationList">
            <div class="skeleton-card skeleton"><div class="skeleton-line"></div><div class="skeleton-line"></div><div class="skeleton-line" style="width:64%;"></div></div>
          </div>
          <div class="source-note" id="recommendationSource">基于近 1 个交易日摘要聚合</div>
        </section>
      </aside>
    </div>
  </main>
  <script>
    const watchCountEl = document.getElementById('watchCount');
    const changeCountEl = document.getElementById('changeCount');
    const newChangeCountEl = document.getElementById('newChangeCount');
    const todayCountEl = document.getElementById('todayCount');
    const recCountEl = document.getElementById('recCount');
    const riskCountEl = document.getElementById('riskCount');
    const latestDayEl = document.getElementById('latestDay');
    const watchHeroDateEl = document.getElementById('watchHeroDate');
    const coverageMarketsEl = document.getElementById('coverageMarkets');
    const lastRunAtEl = document.getElementById('lastRunAt');
    const schedulerStatusEl = document.getElementById('schedulerStatus');
    const schedulerNoteEl = document.getElementById('schedulerNote');
    const watchAddTickerEl = document.getElementById('watchAddTicker');
    const watchAddBtnEl = document.getElementById('watchAddBtn');
    const watchGridEl = document.getElementById('watchGrid');
    const timelineListEl = document.getElementById('timelineList');
    const recommendationListEl = document.getElementById('recommendationList');
    const recommendationSourceEl = document.getElementById('recommendationSource');
    function fillWatchInput(ticker) {
      watchAddTickerEl.value = ticker;
      watchAddTickerEl.focus();
    }

    function escapeHtml(value) {
      return String(value ?? '')
        .replace(/&/g, '&amp;')
        .replace(/</g, '&lt;')
        .replace(/>/g, '&gt;')
        .replace(/"/g, '&quot;')
        .replace(/'/g, '&#39;');
    }

    function safeText(value, fallback = '当前摘要暂不可用') {
      const text = String(value ?? '').trim();
      const lowered = text.toLowerCase();
      if (!text) return fallback;
      if ([
        'api key',
        'traceback',
        'exception',
        'tradingagents run failed',
        'status_code',
        'internal server error',
      ].some((item) => lowered.includes(item))) {
        return fallback;
      }
      return text;
    }

    function decisionClass(label) {
      const normalized = String(label || '').toUpperCase();
      if (normalized.includes('BUY')) return 'buy';
      if (normalized.includes('SELL')) return 'sell';
      if (normalized.includes('HOLD')) return 'hold';
      return '';
    }

    function dataClass(label) {
      if (label === '获取失败') return 'failed';
      return 'stale';
    }

    function formatPrice(value) {
      const num = Number(value);
      return Number.isFinite(num) ? num.toFixed(2) : '—';
    }

    function formatPercent(value) {
      const num = Number(value);
      return Number.isFinite(num) ? `${num > 0 ? '+' : ''}${num.toFixed(2)}%` : '—';
    }

    function formatTime(value) {
      if (!value) return '—';
      const date = new Date(value);
      if (Number.isNaN(date.getTime())) return String(value);
      return `${String(date.getMonth() + 1).padStart(2, '0')}-${String(date.getDate()).padStart(2, '0')} ${String(date.getHours()).padStart(2, '0')}:${String(date.getMinutes()).padStart(2, '0')}`;
    }
    function applySignal(el, value, mode = 'warn') {
      const num = Number(value);
      el.classList.remove('signal-muted', 'signal-warn', 'signal-risk');
      if (!Number.isFinite(num) || num <= 0) {
        el.classList.add('signal-muted');
        return;
      }
      if (mode === 'risk') {
        el.classList.add(num >= 2 ? 'signal-risk' : 'signal-warn');
        return;
      }
      el.classList.add('signal-warn');
    }

    function suggestionLabel(item) {
      const normalized = String(item.decision || '').toUpperCase();
      if (normalized.includes('BUY')) return '继续跟踪';
      if (normalized.includes('SELL')) return '建议减仓';
      if (normalized.includes('HOLD')) return '中性';
      return '谨慎观察';
    }

    function changeLabel(item) {
      const flag = String(item.change_flag || '');
      if (flag.includes('变更')) return '结论变更';
      if (flag.includes('风险')) return '风险新增';
      if (flag.includes('信号')) return '有新信号';
      return '继续跟踪';
    }

    function recommendationTag(item) {
      if (Number(item.heat || 0) >= 3) return '热点';
      if (String(item.decision || '').toUpperCase().includes('SELL')) return '观察';
      return '异动';
    }

    async function addWatchlistTicker(tickerOverride = '') {
      const ticker = (tickerOverride || watchAddTickerEl.value).trim();
      if (!ticker) return;
      const res = await fetch('/api/watchlist', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ ticker }),
      });
      if (!res.ok) {
        schedulerStatusEl.textContent = '服务配置异常';
        schedulerNoteEl.textContent = '当前加入关注失败，请稍后重试';
        return;
      }
      watchAddTickerEl.value = '';
      await loadHome();
    }

    async function removeWatchlistTicker(ticker) {
      const res = await fetch(`/api/watchlist/${encodeURIComponent(ticker)}`, { method: 'DELETE' });
      if (res.ok) await loadHome();
    }

    async function loadHome() {
      const [homeRes, watchRes] = await Promise.all([fetch('/api/home'), fetch('/api/watchlist')]);
      const data = await homeRes.json();
      const watchMeta = await watchRes.json();
      const scheduler = watchMeta.scheduler || {};
      const watchItems = watchMeta.items || [];
      const markets = [...new Set(watchItems.map((item) => item.market_type === 'cn' ? 'A股' : item.market_type === 'us' ? '美股' : '').filter(Boolean))];
      const watchlist = data.watchlist || [];
      const timeline = (data.timeline || []).slice(0, 3);
      const recommendations = (data.recommendations || []).slice(0, 5);
      const changeCount = watchlist.filter((item) => String(item.change_kind || '') === 'changed').length;
      const riskCount = watchlist.filter((item) => {
        const summary = String(item.summary || '').toLowerCase();
        return String(item.change_flag || '').includes('风险') || String(item.decision || '').toUpperCase().includes('SELL') || summary.includes('风险');
      }).length;
      const watchLayoutClass = watchlist.length <= 2 ? 'layout-featured' : watchlist.length <= 6 ? 'layout-compact' : '';

      watchCountEl.textContent = String(watchlist.length);
      changeCountEl.textContent = String(changeCount);
      newChangeCountEl.textContent = String(changeCount);
      todayCountEl.textContent = String(data.today_count || 0);
      recCountEl.textContent = String(recommendations.length);
      riskCountEl.textContent = String(riskCount);
      applySignal(changeCountEl, changeCount, 'warn');
      applySignal(riskCountEl, riskCount, 'risk');
      applySignal(recCountEl, recommendations.length, 'warn');
      latestDayEl.textContent = data.latest_day ? `最新日期 ${data.latest_day}` : '最新日期 —';
      watchHeroDateEl.textContent = data.latest_day ? `最新日期 ${data.latest_day}` : '最新日期 —';
      coverageMarketsEl.textContent = markets.length ? markets.join(' / ') : '待建立关注池';
      lastRunAtEl.textContent = formatTime(scheduler.last_run_at || scheduler.last_tick_at);
      schedulerStatusEl.textContent = scheduler.message ? safeText(scheduler.message, '已更新') : '已更新';
      schedulerNoteEl.textContent = `最近轮询 ${formatTime(scheduler.last_tick_at)} · 覆盖市场 ${markets.length ? markets.join(' / ') : '待确认'}`;
      recommendationSourceEl.textContent = `基于近 1 个交易日摘要聚合 · 最近更新于 ${formatTime(scheduler.last_tick_at)}`;

      watchGridEl.className = `watch-grid ${watchLayoutClass}`.trim();
      watchGridEl.innerHTML = watchlist.length ? watchlist.slice(0, 6).map((item) => `
        <article class="watch-card">
          <div class="watch-head">
            <div class="watch-name">
              <h3>${escapeHtml(item.company_name || item.ticker || '未命名标的')}</h3>
              <div class="ticker">${escapeHtml(item.ticker || '—')}</div>
            </div>
            <span class="pill decision ${decisionClass(item.decision)}">${escapeHtml(suggestionLabel(item))}</span>
          </div>
          <div class="price-row">
            <div class="mini-metric">
              <span>最新价</span>
              <strong>${escapeHtml(formatPrice(item.price))}</strong>
            </div>
            <div class="mini-metric">
              <span>涨跌幅</span>
              <strong>${escapeHtml(formatPercent(item.price_change))}</strong>
            </div>
          </div>
          <div class="pill-row">
            <span class="pill data ${dataClass(item.analysis_date ? '已更新' : '非实时')}">${escapeHtml(item.analysis_date ? '已更新' : '非实时')}</span>
            <span class="pill change ${escapeHtml(item.change_kind || 'stable')}">${escapeHtml(changeLabel(item))}</span>
            <span class="pill">${escapeHtml(item.analysis_date || '待更新')}</span>
          </div>
          <div class="watch-summary">${escapeHtml(safeText(item.summary, '当前摘要暂不可用'))}</div>
          <div class="pill-row">
            <span class="tag">状态 ${escapeHtml(item.decision_cn || '待分析')}</span>
            <span class="tag">评分 ${escapeHtml(item.score || '--')}</span>
          </div>
          <div class="watch-footnote">收盘后自动更新关注结果，建议优先从这里进入完整分析。</div>
          <div class="action-row">
            <a href="${item.detail_url || '#'}">查看完整分析</a>
            <a class="secondary" href="/history?ticker=${encodeURIComponent(item.ticker || '')}">历史记录</a>
            <button type="button" onclick="removeWatchlistTicker('${item.ticker || ''}')">移除</button>
          </div>
        </article>
      `).join('') : `
        <div class="empty-shell">
          <h3>关注池尚未建立</h3>
          <p class="empty">先加入 1 只重点股票，首页会在收盘后自动更新建议与变化提示。</p>
        </div>
      `;

      timelineListEl.innerHTML = timeline.length ? timeline.map((day) => `
        <article class="brief-card">
          <div class="brief-head">
            <div>
              <h3>${escapeHtml(day.date)}</h3>
              <p class="brief-copy tight">${escapeHtml(safeText(day.headline, '当前摘要暂不可用'))}</p>
            </div>
            <span class="pill change ${day.has_major_change ? 'changed' : 'stable'}">${day.has_major_change ? '有新变化' : '维持判断'}</span>
          </div>
          <div class="brief-grid">
            <strong>${escapeHtml(String(day.count || 0))} 个标的</strong>
            <span>${escapeHtml(String(day.change_count || 0))} 个新变化，${escapeHtml(String(day.risk_count || 0))} 个风险提示</span>
            <span>${escapeHtml(String(day.decision_change_count || 0))} 个建议变更</span>
          </div>
          <div class="action-row">
            <a href="/history?date=${encodeURIComponent(day.date)}">查看详情</a>
          </div>
        </article>
      `).join('') : `
        <div class="empty-shell">
          <h3>今日纪要暂未生成</h3>
          <p class="empty">收盘分析完成后，这里会优先展示重点摘要与变化情况。</p>
        </div>
      `;

      recommendationListEl.innerHTML = recommendations.length ? recommendations.map((item) => `
        <article class="rec-card">
          <div class="rec-head">
            <div>
              <h3>${escapeHtml(item.sector || item.ticker || '推荐标的')}</h3>
              <div class="ticker">${escapeHtml(item.ticker || '—')}</div>
            </div>
            <span class="pill change changed">${escapeHtml(recommendationTag(item))}</span>
          </div>
          <div class="pill-row">
            <span class="pill decision ${decisionClass(item.decision)}">${escapeHtml(item.decision_cn || '观察')}</span>
            <span class="tag">热度 ${escapeHtml(item.heat || 0)}</span>
          </div>
          <div class="rec-summary tight">${escapeHtml(safeText(item.summary, '推荐生成失败，请稍后重试'))}</div>
          <div class="action-row">
            <a href="${item.detail_url || '#'}">查看个股</a>
            <button class="ghost" type="button" onclick="addWatchlistTicker('${item.ticker || ''}')">加入关注</button>
          </div>
        </article>
      `).join('') : `
        <div class="empty-shell">
          <h3>推荐区暂无结果</h3>
          <p class="empty">当摘要中出现热点板块或异动标的时，这里会优先给出观察方向。</p>
        </div>
      `;
    }

    window.removeWatchlistTicker = removeWatchlistTicker;
    window.addWatchlistTicker = addWatchlistTicker;
    window.fillWatchInput = fillWatchInput;
    watchAddBtnEl.addEventListener('click', () => addWatchlistTicker());
    loadHome();
  </script>
</body>
</html>
"""


ENHANCED_HISTORY_HTML = """
<!doctype html>
<html lang="zh-CN">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>TradingAgents 历史记录</title>
  <style>
    :root {
      --bg: #0b0e11;
      --panel: #171c23;
      --panel-2: #1d232b;
      --line: rgba(39, 48, 58, 0.92);
      --text: #f3f5f7;
      --muted: #aab4c0;
      --muted-2: #7e8996;
      --buy: #3fa36b;
      --sell: #c96060;
      --hold: #c6a56a;
      --radius: 14px;
      --shadow: 0 12px 24px rgba(0, 0, 0, 0.22);
    }
    * { box-sizing: border-box; }
    html { color-scheme: dark; }
    body {
      margin: 0;
      min-height: 100vh;
      color: var(--text);
      font-family: "Segoe UI", "PingFang SC", "Microsoft YaHei", sans-serif;
      background: linear-gradient(180deg, #12161c, #0b0e11);
    }
    h1, h2, h3, p { margin: 0; }
    .shell {
      width: min(1440px, calc(100% - 40px));
      margin: 0 auto;
      padding: 18px 0 36px;
    }
    .nav, .panel, .day-card, .brief-card, .detail-card {
      border: 1px solid var(--line);
      border-radius: var(--radius);
      background: linear-gradient(180deg, rgba(23, 28, 35, 0.98), rgba(18, 22, 28, 0.98));
      box-shadow: var(--shadow);
    }
    .nav {
      display: flex;
      gap: 10px;
      flex-wrap: wrap;
      padding: 14px 16px;
      margin-bottom: 16px;
    }
    .nav a {
      display: inline-flex;
      align-items: center;
      min-height: 36px;
      padding: 0 12px;
      text-decoration: none;
      color: var(--text);
      font-size: 13px;
      font-weight: 700;
      border-radius: 999px;
      border: 1px solid var(--line);
      background: rgba(255,255,255,0.02);
    }
    .panel { padding: 20px; }
    .lead {
      margin-top: 6px;
      color: var(--muted);
      line-height: 1.6;
      font-size: 13px;
    }
    .layout {
      display: grid;
      grid-template-columns: 320px minmax(0, 1fr);
      gap: 14px;
      align-items: start;
    }
    .filters {
      display: grid;
      gap: 12px;
    }
    .field {
      display: grid;
      gap: 8px;
    }
    .field label {
      color: var(--text);
      font-size: 12px;
      font-weight: 700;
      letter-spacing: 0.04em;
      text-transform: uppercase;
    }
    input, select, button {
      width: 100%;
      height: 42px;
      border-radius: 12px;
      border: 1px solid var(--line);
      background: #0f141a;
      color: var(--text);
      padding: 0 14px;
      font: inherit;
    }
    button {
      cursor: pointer;
      background: linear-gradient(135deg, #d8c08f, #c6a56a 62%, #b89459);
      color: #12161c;
      font-weight: 800;
      border-color: transparent;
    }
    .results {
      display: grid;
      gap: 14px;
    }
    .section-head {
      display: flex;
      align-items: flex-start;
      justify-content: space-between;
      gap: 12px;
      margin-bottom: 14px;
    }
    .pill-row {
      display: flex;
      flex-wrap: wrap;
      gap: 8px;
      margin-top: 12px;
    }
    .pill, .tag {
      display: inline-flex;
      align-items: center;
      min-height: 30px;
      padding: 0 10px;
      border-radius: 999px;
      border: 1px solid var(--line);
      background: rgba(255,255,255,0.03);
      font-size: 12px;
      font-weight: 700;
    }
    .decision.buy { color: #d9eadf; background: rgba(63, 163, 107, 0.12); border-color: rgba(63, 163, 107, 0.26); }
    .decision.sell { color: #f0d9d9; background: rgba(201, 96, 96, 0.12); border-color: rgba(201, 96, 96, 0.26); }
    .decision.hold { color: #eadbbc; background: rgba(198, 165, 106, 0.12); border-color: rgba(198, 165, 106, 0.26); }
    .day-card, .brief-card, .detail-card { padding: 16px; }
    .days, .brief-list {
      display: grid;
      gap: 14px;
    }
    .day-card {
      display: grid;
      gap: 12px;
    }
    .day-card.active {
      border-color: rgba(201, 165, 106, 0.32);
      background: linear-gradient(180deg, rgba(198, 165, 106, 0.1), rgba(18, 22, 28, 0.98));
    }
    .day-head, .brief-head {
      display: flex;
      justify-content: space-between;
      gap: 12px;
      align-items: flex-start;
    }
    .headline, .brief-copy {
      color: var(--muted);
      line-height: 1.7;
      font-size: 14px;
    }
    .brief-grid {
      display: grid;
      grid-template-columns: minmax(0, 1fr) 340px;
      gap: 14px;
    }
    .detail-grid {
      display: grid;
      gap: 12px;
    }
    .compact-note {
      color: var(--muted);
      font-size: 12px;
      line-height: 1.6;
    }
    .summary-tone {
      margin-top: 8px;
      color: var(--text);
      font-size: 13px;
      line-height: 1.6;
    }
    .inline-help {
      margin-top: 10px;
      color: var(--muted);
      font-size: 12px;
      line-height: 1.6;
    }
    .detail-card h3 {
      font-size: 15px;
      margin-bottom: 8px;
    }
    .metric-strip {
      display: grid;
      grid-template-columns: repeat(4, minmax(0, 1fr));
      gap: 8px;
      margin-top: 12px;
    }
    .metric-box {
      padding: 10px 12px;
      border-radius: 12px;
      border: 1px solid rgba(39, 48, 58, 0.92);
      background: rgba(255,255,255,0.015);
    }
    .metric-box span {
      display: block;
      color: var(--muted-2);
      font-size: 11px;
      text-transform: uppercase;
      letter-spacing: .08em;
    }
    .metric-box strong {
      display: block;
      margin-top: 6px;
      font-size: 18px;
      font-weight: 700;
      font-variant-numeric: tabular-nums;
    }
    .summary-item {
      display: grid;
      gap: 6px;
    }
    .summary-item strong {
      font-size: 15px;
    }
    .empty {
      color: var(--muted);
      line-height: 1.7;
    }
    .link-row {
      display: flex;
      gap: 10px;
      flex-wrap: wrap;
      margin-top: 12px;
    }
    .link-row a {
      color: #d9c08d;
      text-decoration: none;
      font-weight: 700;
      font-size: 13px;
    }
    @media (max-width: 980px) {
      .layout, .brief-grid, .metric-strip { grid-template-columns: 1fr; }
    }
  </style>
</head>
<body>
  <main class="shell">
    <nav class="nav">
      <a href="/">首页</a>
      <a href="/research">分析控制台</a>
      <a href="/history">历史记录</a>
    </nav>

    <div class="layout">
      <aside class="filters">
        <section class="panel">
          <h1>历史查询</h1>
          <p class="lead">按天查看每日分析纪要，支持按市场、建议类型、重大变化和关注池筛选。</p>
          <div class="filters" style="margin-top:16px;">
            <div class="field">
              <label for="historyTicker">股票</label>
              <input id="historyTicker" placeholder="输入 ticker，如 000550.SZ 或 NVDA" />
            </div>
            <div class="field">
              <label for="historyMarket">市场</label>
              <select id="historyMarket">
                <option value="all">全部</option>
                <option value="A股">A股</option>
                <option value="美股">美股</option>
              </select>
            </div>
            <div class="field">
              <label for="historyDate">指定日期</label>
              <input id="historyDate" type="date" />
            </div>
            <div class="field">
              <label for="historyDateFrom">起始日期</label>
              <input id="historyDateFrom" type="date" />
            </div>
            <div class="field">
              <label for="historyDateTo">结束日期</label>
              <input id="historyDateTo" type="date" />
            </div>
            <div class="field">
              <label for="historyChangeFilter">重大变化</label>
              <select id="historyChangeFilter">
                <option value="all">全部</option>
                <option value="major">仅看重大变化</option>
                <option value="stable">仅看维持判断</option>
              </select>
            </div>
            <div class="field">
              <label for="historyWatchlistOnly">关注池</label>
              <select id="historyWatchlistOnly">
                <option value="all">全部</option>
                <option value="watchlist">仅看关注池</option>
              </select>
            </div>
            <div class="field">
              <label for="historyAdvice">建议类型</label>
              <select id="historyAdvice">
                <option value="all">全部</option>
                <option value="观察">观察</option>
                <option value="风险提示">风险提示</option>
                <option value="减仓">减仓</option>
                <option value="中性">中性</option>
              </select>
            </div>
            <button id="historySearchBtn" type="button">筛选纪要</button>
          </div>
        </section>
      </aside>

      <section class="results">
        <section class="panel">
          <div class="section-head">
            <div>
              <h2>按天聚合</h2>
              <p class="lead">像日报一样先看这一天值不值得点，再进入结构化摘要。</p>
            </div>
          </div>
          <div id="historyResults" class="days">正在加载按天聚合的历史记录。</div>
        </section>

        <section class="brief-grid">
          <article class="brief-card">
            <div class="section-head">
              <div>
                <h2>当日分析摘要</h2>
                <p class="lead" id="selectedDayLabel">请选择某一天查看每日分析纪要。</p>
              </div>
            </div>
            <div id="selectedDaySummary" class="brief-list">
              <div class="empty">加载后在这里展示建议、建议原因、关键变化点。</div>
            </div>
          </article>

          <article class="brief-card">
            <div class="section-head">
              <div>
                <h2>结果说明</h2>
                <p class="lead">这里只保留提炼逻辑，不回显原始全量数据。</p>
              </div>
            </div>
            <div class="detail-grid">
              <div class="detail-card">
                <h3>建议</h3>
                <p class="compact-note">展示最终判断，不展示原始全量数据。</p>
              </div>
              <div class="detail-card">
                <h3>建议原因</h3>
                <p class="compact-note">优先呈现推动结论的核心因素。</p>
              </div>
              <div class="detail-card">
                <h3>关键变化点</h3>
                <p class="compact-note">仅标注新增信号、建议变更或风险提示。</p>
              </div>
            </div>
            <div class="inline-help">历史页只展示提炼后的结构化结论，长正文请进入详情页。</div>
          </article>
        </section>
      </section>
    </div>
  </main>
  <script>
    const tickerEl = document.getElementById('historyTicker');
    const marketEl = document.getElementById('historyMarket');
    const adviceEl = document.getElementById('historyAdvice');
    const dateEl = document.getElementById('historyDate');
    const dateFromEl = document.getElementById('historyDateFrom');
    const dateToEl = document.getElementById('historyDateTo');
    const changeFilterEl = document.getElementById('historyChangeFilter');
    const watchlistOnlyEl = document.getElementById('historyWatchlistOnly');
    const resultsEl = document.getElementById('historyResults');
    const selectedDayLabelEl = document.getElementById('selectedDayLabel');
    const selectedDaySummaryEl = document.getElementById('selectedDaySummary');
    const params = new URLSearchParams(window.location.search);
    let dailyCache = [];
    let watchlistTickers = new Set();

    function escapeHtml(value) {
      return String(value ?? '')
        .replace(/&/g, '&amp;')
        .replace(/</g, '&lt;')
        .replace(/>/g, '&gt;')
        .replace(/"/g, '&quot;')
        .replace(/'/g, '&#39;');
    }

    function safeText(value, fallback = '当前摘要暂不可用') {
      const text = String(value ?? '').trim();
      const lowered = text.toLowerCase();
      if (!text) return fallback;
      if (['api key', 'traceback', 'exception', 'tradingagents run failed', 'status_code', 'internal server error'].some((item) => lowered.includes(item))) {
        return fallback;
      }
      return text;
    }

    function decisionClass(label) {
      const normalized = String(label || '').toUpperCase();
      if (normalized.includes('BUY')) return 'buy';
      if (normalized.includes('SELL')) return 'sell';
      if (normalized.includes('HOLD')) return 'hold';
      return '';
    }

    function adviceType(row) {
      const decision = String(row.decision || '').toUpperCase();
      const changeFlag = String(row.change_flag || '');
      if (decision.includes('SELL')) return '减仓';
      if (changeFlag.includes('风险')) return '风险提示';
      if (decision.includes('HOLD')) return '中性';
      return '观察';
    }

    function inRange(dateValue, fromValue, toValue) {
      if (!dateValue) return false;
      if (fromValue && dateValue < fromValue) return false;
      if (toValue && dateValue > toValue) return false;
      return true;
    }

    function renderSelectedDay(day) {
      if (!day) {
        selectedDayLabelEl.textContent = '请选择某一天查看每日分析纪要。';
        selectedDaySummaryEl.innerHTML = '<div class="empty">暂无可展示的当日纪要。</div>';
        return;
      }
      selectedDayLabelEl.textContent = `${day.date} · ${day.count} 条摘要`;
      selectedDaySummaryEl.innerHTML = (day.entries || []).map((row) => `
        <article class="detail-card">
          <div class="brief-head">
            <div>
              <h3>${escapeHtml(row.ticker || '—')} ${row.company_name ? `<span class="headline">· ${escapeHtml(row.company_name)}</span>` : ''}</h3>
              <p class="brief-copy">${escapeHtml(safeText(row.summary, '当前摘要暂不可用'))}</p>
            </div>
            <span class="pill decision ${decisionClass(row.decision)}">${escapeHtml(adviceType(row))}</span>
          </div>
          <div class="summary-item"><strong>结论</strong><span class="brief-copy">${escapeHtml(safeText(row.summary, '当前摘要暂不可用'))}</span></div>
          <div class="summary-item"><strong>建议原因</strong><span class="brief-copy">${escapeHtml(safeText((row.thesis || [])[0] || '建议原因暂不可用', '建议原因暂不可用'))}</span></div>
          <div class="summary-item"><strong>关键变化</strong><span class="brief-copy">${escapeHtml(safeText(row.change_reason || row.change_flag || '维持原判断', '维持原判断'))}</span></div>
          <div class="link-row">
            <a href="${row.detail_url}">查看详情</a>
          </div>
        </article>
      `).join('');
    }

    function renderDays(days, selectedDate = '') {
      if (!days.length) {
        resultsEl.innerHTML = '<div class="empty">当前筛选条件下暂无可展示的分析纪要。</div>';
        renderSelectedDay(null);
        return;
      }
      const activeDate = selectedDate || days[0].date;
      resultsEl.innerHTML = days.map((day) => `
        <article class="day-card ${day.date === activeDate ? 'active' : ''}" data-day="${escapeHtml(day.date)}">
          <div class="day-head">
            <div>
              <h3>${escapeHtml(day.date)}</h3>
              <p class="headline">${escapeHtml(safeText(day.headline, '当前摘要暂不可用'))}</p>
              <p class="summary-tone">${escapeHtml(day.has_major_change ? `当日新增 ${day.change_count || 0} 个变化，${day.risk_count || 0} 个标的风险上升。` : '观点整体稳定，无重大结论变更。')}</p>
            </div>
            <span class="pill ${day.has_major_change ? 'decision hold' : ''}">${day.has_major_change ? '有重大变化' : '常规更新'}</span>
          </div>
          <div class="metric-strip">
            <div class="metric-box"><span>当日标的数</span><strong>${escapeHtml(day.count)}</strong></div>
            <div class="metric-box"><span>新变化数</span><strong>${escapeHtml(day.change_count || 0)}</strong></div>
            <div class="metric-box"><span>风险提示数</span><strong>${escapeHtml(day.risk_count || 0)}</strong></div>
            <div class="metric-box"><span>建议变更数</span><strong>${escapeHtml(day.decision_change_count || 0)}</strong></div>
          </div>
          <div class="pill-row">${(day.tickers || []).slice(0, 6).map((item) => `<span class="tag">${escapeHtml(item)}</span>`).join('')}</div>
        </article>
      `).join('');
      const current = days.find((item) => item.date === activeDate) || days[0];
      renderSelectedDay(current);
      resultsEl.querySelectorAll('[data-day]').forEach((node) => {
        node.addEventListener('click', () => renderDays(days, node.getAttribute('data-day') || ''));
      });
    }

    function applyLocalFilters(days) {
      const fromDate = dateFromEl.value.trim();
      const toDate = dateToEl.value.trim();
      const changeFilter = changeFilterEl.value;
      const market = marketEl.value;
      const advice = adviceEl.value;
      const watchlistOnly = watchlistOnlyEl.value;
      return days.map((day) => {
        const entries = (day.entries || []).filter((row) => {
          if (market !== 'all' && row.market_type !== market) return false;
          if (advice !== 'all' && adviceType(row) !== advice) return false;
          if (watchlistOnly === 'watchlist' && !watchlistTickers.has(String(row.ticker || '').toUpperCase())) return false;
          return true;
        });
        const next = {
          ...day,
          entries,
          count: entries.length,
          tickers: entries.map((row) => row.ticker).filter(Boolean).slice(0, 6),
          change_count: entries.filter((row) => row.has_major_change).length,
          risk_count: entries.filter((row) => adviceType(row) === '风险提示' || String(row.decision || '').toUpperCase().includes('SELL')).length,
          decision_change_count: entries.filter((row) => String(row.change_flag || '').includes('变更')).length,
          has_major_change: entries.some((row) => row.has_major_change),
          headline: entries.length ? entries[0].summary : day.headline,
        };
        return next;
      }).filter((day) => {
        if (!inRange(day.date, fromDate, toDate)) return false;
        if (changeFilter === 'major' && !day.has_major_change) return false;
        if (changeFilter === 'stable' && day.has_major_change) return false;
        return day.count > 0;
      });
    }

    async function loadDaily() {
      const ticker = tickerEl.value.trim();
      const url = ticker ? `/history/daily?ticker=${encodeURIComponent(ticker)}` : '/history/daily';
      const [res, watchRes] = await Promise.all([fetch(url), fetch('/api/watchlist')]);
      dailyCache = await res.json();
      const watchMeta = await watchRes.json();
      watchlistTickers = new Set((watchMeta.items || []).map((item) => String(item.ticker || '').toUpperCase()));
      renderDays(applyLocalFilters(dailyCache), dateEl.value.trim());
    }

    async function searchHistory() {
      const ticker = tickerEl.value.trim();
      const date = dateEl.value.trim();
      if (!ticker || !date) {
        await loadDaily();
        return;
      }
      const url = `/history/search?ticker=${encodeURIComponent(ticker)}&date=${encodeURIComponent(date)}`;
      const res = await fetch(url);
      const rows = await res.json();
      if (!rows.length) {
        resultsEl.innerHTML = '<div class="empty">该筛选条件下暂无历史记录。</div>';
        renderSelectedDay(null);
        return;
      }
      resultsEl.innerHTML = rows.map((row) => `
        <article class="day-card active">
          <div class="day-head">
            <div>
              <h3>${escapeHtml(row.normalized_symbol || row.ticker || '—')}</h3>
              <p class="headline">${escapeHtml(safeText(row.summary, '当前摘要暂不可用'))}</p>
            </div>
            <span class="pill">${escapeHtml(row.analysis_date || '—')}</span>
          </div>
          <div class="link-row">
            <a href="${row.detail_url}">查看详情</a>
          </div>
        </article>
      `).join('');
      selectedDayLabelEl.textContent = `${date} · 精确查询`;
      selectedDaySummaryEl.innerHTML = rows.map((row) => `
        <article class="detail-card">
          <h3>${escapeHtml(row.normalized_symbol || row.ticker || '—')}</h3>
          <p class="brief-copy">${escapeHtml(safeText(row.summary, '当前摘要暂不可用'))}</p>
          <div class="pill-row">
            <span class="tag">建议 ${escapeHtml(adviceType(row))}</span>
            <span class="tag">状态 ${escapeHtml(row.status || '—')}</span>
          </div>
        </article>
      `).join('');
    }

    const initialTicker = (params.get('ticker') || '').trim();
    const initialDate = (params.get('date') || '').trim();
    if (initialTicker) tickerEl.value = initialTicker;
    if (initialDate) dateEl.value = initialDate;
    if (initialDate) {
      dateFromEl.value = initialDate;
      dateToEl.value = initialDate;
    }

    document.getElementById('historySearchBtn').addEventListener('click', searchHistory);
    changeFilterEl.addEventListener('change', () => renderDays(applyLocalFilters(dailyCache), dateEl.value.trim()));
    marketEl.addEventListener('change', () => renderDays(applyLocalFilters(dailyCache), dateEl.value.trim()));
    adviceEl.addEventListener('change', () => renderDays(applyLocalFilters(dailyCache), dateEl.value.trim()));
    watchlistOnlyEl.addEventListener('change', () => renderDays(applyLocalFilters(dailyCache), dateEl.value.trim()));
    dateFromEl.addEventListener('change', () => renderDays(applyLocalFilters(dailyCache), dateEl.value.trim()));
    dateToEl.addEventListener('change', () => renderDays(applyLocalFilters(dailyCache), dateEl.value.trim()));

    if (initialTicker && initialDate) {
      searchHistory();
    } else {
      loadDaily();
    }
  </script>
</body>
</html>
"""


ENHANCED_HISTORY_DETAIL_HTML = """
<!doctype html>
<html lang="zh-CN">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>TradingAgents 历史详情</title>
  <style>
    :root {
      --bg: #0b0e11;
      --panel: #171c23;
      --line: rgba(39, 48, 58, 0.92);
      --text: #f3f5f7;
      --muted: #aab4c0;
      --radius: 14px;
      --shadow: 0 12px 24px rgba(0, 0, 0, 0.22);
    }
    * { box-sizing: border-box; }
    html { color-scheme: dark; }
    body {
      margin: 0;
      min-height: 100vh;
      color: var(--text);
      font-family: "Segoe UI", "PingFang SC", "Microsoft YaHei", sans-serif;
      background: linear-gradient(180deg, #12161c, #0b0e11);
    }
    h1, h2, h3, p, pre { margin: 0; }
    .shell {
      width: min(1360px, calc(100% - 40px));
      margin: 0 auto;
      padding: 24px 0 40px;
    }
    .nav, .panel, .card {
      border: 1px solid var(--line);
      border-radius: var(--radius);
      background: linear-gradient(180deg, rgba(23, 28, 35, 0.98), rgba(18, 22, 28, 0.98));
      box-shadow: var(--shadow);
    }
    .nav {
      display: flex;
      gap: 10px;
      flex-wrap: wrap;
      padding: 14px 16px;
      margin-bottom: 16px;
    }
    .nav a {
      display: inline-flex;
      align-items: center;
      min-height: 36px;
      padding: 0 12px;
      text-decoration: none;
      color: var(--text);
      font-size: 13px;
      font-weight: 700;
      border-radius: 999px;
      border: 1px solid var(--line);
      background: rgba(255,255,255,0.02);
    }
    .panel { padding: 20px; margin-bottom: 16px; }
    .lead { margin-top: 8px; color: var(--muted); line-height: 1.7; }
    .chips {
      display: flex;
      flex-wrap: wrap;
      gap: 8px;
      margin-top: 14px;
    }
    .chip {
      display: inline-flex;
      align-items: center;
      min-height: 30px;
      padding: 0 10px;
      border-radius: 999px;
      border: 1px solid var(--line);
      background: rgba(255,255,255,0.02);
      font-size: 12px;
      font-weight: 700;
    }
    .grid {
      display: grid;
      grid-template-columns: minmax(0, 1fr) 420px;
      gap: 16px;
    }
    .stack { display: grid; gap: 16px; }
    .card { padding: 16px; }
    .list {
      margin: 0;
      padding-left: 18px;
      color: var(--muted);
      line-height: 1.8;
    }
    pre {
      white-space: pre-wrap;
      word-break: break-word;
      color: var(--muted);
      font-size: 13px;
      line-height: 1.6;
    }
    @media (max-width: 980px) {
      .grid { grid-template-columns: 1fr; }
    }
  </style>
</head>
<body>
  <main class="shell">
    <nav class="nav">
      <a href="/">首页</a>
      <a href="/research">分析控制台</a>
      <a href="/history">历史记录</a>
    </nav>
    <section class="panel">
      <h1>历史记录</h1>
      <p id="historyBanner" class="lead">当前页面展示的是某一次已保存分析的摘要、理由和原始载荷。</p>
      <div class="chips" id="historyMeta"></div>
    </section>
    <div class="grid">
      <section class="stack">
        <article class="card">
          <h2>建议摘要</h2>
          <p id="historySummary" class="lead">加载中...</p>
        </article>
        <article class="card">
          <h2>为什么给出这个建议</h2>
          <ul id="historyThesis" class="list"><li>加载中...</li></ul>
        </article>
        <article class="card">
          <h2>需要注意的风险</h2>
          <ul id="historyRisks" class="list"><li>加载中...</li></ul>
        </article>
      </section>
      <article class="card">
        <h2>原始载荷</h2>
        <pre id="historyPayload">加载中...</pre>
      </article>
    </div>
  </main>
  <script>
    const historyId = decodeURIComponent(window.location.pathname.split('/').pop() || '');
    const payloadEl = document.getElementById('historyPayload');
    const summaryEl = document.getElementById('historySummary');
    const thesisEl = document.getElementById('historyThesis');
    const risksEl = document.getElementById('historyRisks');
    const metaEl = document.getElementById('historyMeta');

    function escapeHtml(value) {
      return String(value ?? '')
        .replace(/&/g, '&amp;')
        .replace(/</g, '&lt;')
        .replace(/>/g, '&gt;')
        .replace(/"/g, '&quot;')
        .replace(/'/g, '&#39;');
    }

    async function loadHistoryPayload() {
      const res = await fetch(`/history/${historyId}/payload`);
      const data = await res.json();
      const summary = data.decision_summary || {};
      summaryEl.textContent = summary.rationale || data.decision || '暂无摘要';
      thesisEl.innerHTML = (summary.thesis_bullets || ['暂无提取到核心理由。']).map((item) => `<li>${escapeHtml(item)}</li>`).join('');
      risksEl.innerHTML = (summary.risk_bullets || ['暂无提取到主要风险。']).map((item) => `<li>${escapeHtml(item)}</li>`).join('');
      metaEl.innerHTML = [
        data.request?.ticker,
        data.request?.date,
        summary.label,
        summary.confidence,
        data.run_meta?.model_summary,
      ].filter(Boolean).map((item) => `<span class="chip">${escapeHtml(item)}</span>`).join('');
      payloadEl.textContent = JSON.stringify(data, null, 2);
    }

    loadHistoryPayload();
  </script>
</body>
</html>
"""


ENHANCED_STOCK_DETAIL_HTML = """
<!doctype html>
<html lang="zh-CN">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>TradingAgents 个股分析页</title>
  <style>
    :root {
      --bg: #0b0e11;
      --panel: #171c23;
      --panel-2: #1d232b;
      --line: rgba(39, 48, 58, 0.92);
      --text: #f3f5f7;
      --muted: #aab4c0;
      --muted-2: #7e8996;
      --buy: #3fa36b;
      --sell: #c96060;
      --hold: #c6a56a;
      --radius: 14px;
      --shadow: 0 12px 24px rgba(0, 0, 0, 0.22);
      --mono: ui-monospace, SFMono-Regular, Menlo, Consolas, monospace;
    }
    * { box-sizing: border-box; }
    html { color-scheme: dark; }
    body {
      margin: 0;
      min-height: 100vh;
      color: var(--text);
      font-family: "Segoe UI", "PingFang SC", "Microsoft YaHei", sans-serif;
      background: linear-gradient(180deg, #12161c, #0b0e11);
    }
    h1, h2, h3, p { margin: 0; }
    .stock-shell {
      width: min(1440px, calc(100% - 40px));
      margin: 0 auto;
      padding: 24px 0 40px;
    }
    .top-actions, .hero, .card, .score-card {
      border: 1px solid var(--line);
      border-radius: var(--radius);
      background: linear-gradient(180deg, rgba(23, 28, 35, 0.98), rgba(18, 22, 28, 0.98));
      box-shadow: var(--shadow);
    }
    .top-actions {
      display: flex;
      gap: 10px;
      flex-wrap: wrap;
      padding: 14px 16px;
      margin-bottom: 16px;
    }
    .top-actions a {
      display: inline-flex;
      align-items: center;
      min-height: 36px;
      padding: 0 12px;
      text-decoration: none;
      color: var(--text);
      font-size: 13px;
      font-weight: 700;
      border-radius: 999px;
      border: 1px solid var(--line);
      background: rgba(255,255,255,0.02);
    }
    .hero {
      padding: 20px;
      margin-bottom: 18px;
    }
    .hero-top {
      display: grid;
      grid-template-columns: minmax(0, 1fr) 240px;
      gap: 18px;
      align-items: start;
    }
    .hero-title {
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 14px;
    }
    .hero-title h1 {
      font-size: 34px;
      font-weight: 700;
      letter-spacing: -0.02em;
    }
    .subline, .summary-copy, .kv, .mono-block, .list {
      color: var(--muted);
      line-height: 1.7;
      font-size: 14px;
    }
    .hero-meta {
      display: grid;
      grid-template-columns: repeat(4, minmax(0, 1fr));
      gap: 12px;
      margin-top: 18px;
    }
    .metric, .score-card {
      padding: 16px;
      border: 1px solid rgba(39, 48, 58, 0.92);
      border-radius: 12px;
      background: rgba(255,255,255,0.015);
    }
    .metric span {
      display: block;
      color: var(--muted-2);
      font-size: 11px;
      text-transform: uppercase;
      letter-spacing: 0.08em;
    }
    .metric strong {
      display: block;
      margin-top: 8px;
      font-size: 24px;
      font-weight: 700;
      font-variant-numeric: tabular-nums;
    }
    .score-card {
      background: linear-gradient(180deg, rgba(198, 165, 106, 0.12), rgba(255,255,255,0.02));
    }
    .score-card .label {
      color: var(--muted-2);
      font-size: 11px;
      text-transform: uppercase;
      letter-spacing: 0.08em;
    }
    .score-card .score {
      margin-top: 8px;
      font-size: 44px;
      font-weight: 700;
      line-height: 1;
      font-variant-numeric: tabular-nums;
    }
    .pill-row {
      display: flex;
      flex-wrap: wrap;
      gap: 8px;
      margin-top: 12px;
    }
    .badge, .pill, .tag {
      display: inline-flex;
      align-items: center;
      min-height: 30px;
      padding: 0 10px;
      border-radius: 999px;
      border: 1px solid var(--line);
      background: rgba(255,255,255,0.02);
      font-size: 12px;
      font-weight: 700;
      white-space: nowrap;
    }
    .badge.buy, .pill.buy { color: #d9eadf; background: rgba(63, 163, 107, 0.12); border-color: rgba(63, 163, 107, 0.28); }
    .badge.sell, .pill.sell { color: #f0d9d9; background: rgba(201, 96, 96, 0.12); border-color: rgba(201, 96, 96, 0.28); }
    .badge.hold, .pill.hold { color: #eadbbc; background: rgba(198, 165, 106, 0.12); border-color: rgba(198, 165, 106, 0.28); }
    .badge.unavailable, .pill.neutral, .tag { color: var(--text); }
    .main-grid {
      display: grid;
      grid-template-columns: minmax(0, 1fr) 320px;
      gap: 18px;
    }
    .section-grid {
      display: grid;
      grid-template-columns: repeat(2, minmax(0, 1fr));
      gap: 16px;
    }
    .card {
      padding: 18px;
      display: grid;
      gap: 12px;
    }
    .card.full { grid-column: 1 / -1; }
    .card h2 {
      font-size: 18px;
      font-weight: 700;
    }
    .list {
      margin: 0;
      padding-left: 18px;
    }
    .rail {
      display: grid;
      gap: 16px;
      position: sticky;
      top: 24px;
    }
    .history-list {
      display: grid;
      gap: 10px;
    }
    .history-item {
      padding: 12px;
      border-radius: 12px;
      border: 1px solid rgba(39, 48, 58, 0.92);
      background: rgba(255,255,255,0.015);
    }
    .history-item-head {
      display: flex;
      justify-content: space-between;
      gap: 12px;
      align-items: flex-start;
    }
    .history-item a {
      color: #d9c08d;
      text-decoration: none;
      font-size: 13px;
      font-weight: 700;
    }
    .mono {
      font-family: var(--mono);
      font-variant-numeric: tabular-nums;
    }
    .mono-block {
      font-family: var(--mono);
      white-space: pre-wrap;
      word-break: break-word;
    }
    @media (max-width: 980px) {
      .hero-top, .hero-meta, .main-grid, .section-grid { grid-template-columns: 1fr; }
      .rail { position: static; }
    }
  </style>
</head>
<body>
  <main class="stock-shell">
    <div class="top-actions">
      <a href="/">首页</a>
      <a href="/research">分析控制台</a>
      <a id="stockHistoryLink" href="/history">历史查询</a>
    </div>

    <section class="hero">
      <div class="hero-top">
        <div>
          <div class="hero-title">
            <div>
              <h1><span id="stockTicker">—</span> <span class="subline" id="stockName">加载中...</span></h1>
              <p class="summary-copy" id="analysisSummary">正在整理该股票的核心结论摘要与建议原因。</p>
            </div>
            <span class="badge unavailable" id="analysisDecision">待加载</span>
          </div>
          <div class="pill-row" id="stockFacts"></div>
          <p class="summary-copy" id="stockMeta" style="margin-top:12px;">正在获取股票详情。</p>
        </div>
        <aside class="score-card">
          <div class="label">综合评分</div>
          <div class="score mono" id="analysisScore">--</div>
          <div class="pill-row">
            <span class="pill neutral" id="analysisConfidence">MEDIUM</span>
            <span class="pill neutral" id="stockSourceStatus">等待加载</span>
          </div>
        </aside>
      </div>
      <div class="hero-meta">
        <div class="metric"><span>当前价格</span><strong class="mono" id="stockPrice">—</strong></div>
        <div class="metric"><span>涨跌幅</span><strong class="mono" id="stockChange">—</strong></div>
        <div class="metric"><span>分析日期</span><strong class="mono" id="analysisDate">—</strong></div>
        <div class="metric"><span>更新时间</span><strong class="mono" id="updatedAt">—</strong></div>
      </div>
    </section>

    <div class="main-grid">
      <section class="section-grid">
        <article class="card full">
          <h2>核心结论摘要</h2>
          <div id="stockOverview" class="kv">加载中...</div>
        </article>
        <article class="card">
          <h2>操作建议</h2>
          <div id="stockActionAdvice" class="kv">加载中...</div>
        </article>
        <article class="card">
          <h2>建议原因说明</h2>
          <ul id="analysisReasons" class="list"><li>加载中...</li></ul>
        </article>
        <article class="card">
          <h2>技术面信号</h2>
          <div id="stockReconciliation" class="kv">加载中...</div>
        </article>
        <article class="card">
          <h2>资金面 / 情绪面摘要</h2>
          <div id="stockCapitalFlow" class="kv">加载中...</div>
        </article>
        <article class="card full">
          <h2>相关新闻或事件影响</h2>
          <div id="stockResearchImpact" class="kv">加载中...</div>
        </article>
        <article class="card full">
          <h2>风险提示</h2>
          <ul id="analysisRisks" class="list"><li>加载中...</li></ul>
        </article>
        <article class="card full">
          <h2>机构与股东画像</h2>
          <div id="stockOwnership" class="kv">加载中...</div>
        </article>
        <article class="card full">
          <h2>大宗交易补充</h2>
          <div id="stockBlockTrades" class="kv">加载中...</div>
        </article>
      </section>

      <aside class="rail">
        <article class="card">
          <h2>最近历史</h2>
          <div id="analysisHistory" class="history-list">
            <div class="subline">加载中...</div>
          </div>
        </article>
      </aside>
    </div>
  </main>
  <script>
    const ticker = decodeURIComponent(window.location.pathname.split('/').pop() || '');
    const stockTickerEl = document.getElementById('stockTicker');
    const stockNameEl = document.getElementById('stockName');
    const stockMetaEl = document.getElementById('stockMeta');
    const stockSourceStatusEl = document.getElementById('stockSourceStatus');
    const stockHistoryLinkEl = document.getElementById('stockHistoryLink');
    const stockOverviewEl = document.getElementById('stockOverview');
    const stockActionAdviceEl = document.getElementById('stockActionAdvice');
    const stockReconciliationEl = document.getElementById('stockReconciliation');
    const stockCapitalFlowEl = document.getElementById('stockCapitalFlow');
    const stockBlockTradesEl = document.getElementById('stockBlockTrades');
    const stockOwnershipEl = document.getElementById('stockOwnership');
    const stockResearchImpactEl = document.getElementById('stockResearchImpact');
    const stockPriceEl = document.getElementById('stockPrice');
    const stockChangeEl = document.getElementById('stockChange');
    const stockFactsEl = document.getElementById('stockFacts');
    const analysisScoreEl = document.getElementById('analysisScore');
    const analysisDecisionEl = document.getElementById('analysisDecision');
    const analysisConfidenceEl = document.getElementById('analysisConfidence');
    const analysisSummaryEl = document.getElementById('analysisSummary');
    const analysisDateEl = document.getElementById('analysisDate');
    const updatedAtEl = document.getElementById('updatedAt');
    const analysisReasonsEl = document.getElementById('analysisReasons');
    const analysisRisksEl = document.getElementById('analysisRisks');
    const analysisHistoryEl = document.getElementById('analysisHistory');

    function escapeHtml(value) {
      return String(value ?? '')
        .replace(/&/g, '&amp;')
        .replace(/</g, '&lt;')
        .replace(/>/g, '&gt;')
        .replace(/"/g, '&quot;')
        .replace(/'/g, '&#39;');
    }

    function renderObject(obj) {
      if (!obj) return '—';
      if (typeof obj === 'string') return escapeHtml(obj);
      return `<div class="mono-block">${escapeHtml(JSON.stringify(obj, null, 2))}</div>`;
    }

    function decisionClass(label) {
      const normalized = String(label || '').toUpperCase();
      if (normalized.includes('BUY')) return 'buy';
      if (normalized.includes('SELL')) return 'sell';
      if (normalized.includes('HOLD')) return 'hold';
      return 'unavailable';
    }

    function setHistoryLink(symbol) {
      const trimmed = String(symbol || '').trim();
      stockHistoryLinkEl.href = trimmed ? `/history?ticker=${encodeURIComponent(trimmed)}` : '/history';
    }

    async function loadStockProfile(symbol) {
      const res = await fetch('/stock/profile', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ ticker: symbol }),
      });
      if (!res.ok) throw new Error(await res.text());
      return res.json();
    }

    async function loadLatestAnalysis(symbol) {
      const res = await fetch(`/api/ticker/${encodeURIComponent(symbol)}/latest-analysis`);
      if (!res.ok) throw new Error(await res.text());
      return res.json();
    }

    function renderStockProfile(data) {
      const symbolForHistory = data.normalized_symbol || data.ticker || ticker;
      setHistoryLink(symbolForHistory);
      stockTickerEl.textContent = data.normalized_symbol || data.ticker || '—';
      stockNameEl.textContent = [data.basic_profile?.name_zh, data.basic_profile?.name_en].filter(Boolean).join(' / ') || '未识别名称';
      stockMetaEl.textContent = [
        data.basic_profile?.exchange,
        data.basic_profile?.market,
        data.board_context?.board,
        data.basic_profile?.industry,
      ].filter(Boolean).join(' · ') || '暂无市场信息';

      const status = data.source_reconciliation?.status || 'unavailable';
      stockSourceStatusEl.textContent = `源 ${status}`;
      stockSourceStatusEl.className = `pill ${decisionClass(status)}`;
      stockPriceEl.textContent = data.quote_snapshot?.yahoo_latest_price != null ? `${data.quote_snapshot.yahoo_latest_price} ${data.quote_snapshot?.currency || ''}`.trim() : '—';
      stockChangeEl.textContent = data.quote_snapshot?.change_percent != null ? `${Number(data.quote_snapshot.change_percent).toFixed(2)}%` : '—';
      updatedAtEl.textContent = data.quote_snapshot?.price_timestamp || '—';

      const concepts = Array.isArray(data.board_context?.concepts) ? data.board_context.concepts : [];
      const factValues = [data.basic_profile?.sector, data.basic_profile?.industry, data.board_context?.board, ...concepts.slice(0, 3)].filter(Boolean);
      stockFactsEl.innerHTML = factValues.length ? factValues.map((item) => `<span class="tag">${escapeHtml(item)}</span>`).join('') : '<span class="tag">暂无标签</span>';

      stockOverviewEl.innerHTML = `
        <div><strong>公司简介：</strong>${escapeHtml(data.basic_profile?.summary || '—')}</div>
        <div><strong>交易所：</strong>${escapeHtml(data.basic_profile?.exchange || '—')}</div>
        <div><strong>行业：</strong>${escapeHtml(data.basic_profile?.industry || '—')}</div>
        <div><strong>板块：</strong>${escapeHtml(data.board_context?.board || '—')}</div>
        <div><strong>热门概念：</strong>${escapeHtml(concepts.join(' / ') || '—')}</div>
      `;

      stockReconciliationEl.innerHTML = `
        <div><strong>Yahoo 价格：</strong>${escapeHtml(data.source_reconciliation?.yahoo_price || '—')}</div>
        <div><strong>AkShare 价格：</strong>${escapeHtml(data.source_reconciliation?.akshare_price || '—')}</div>
        <div><strong>差值：</strong>${escapeHtml(data.source_reconciliation?.difference || '—')}</div>
        <div><strong>差异比例：</strong>${escapeHtml(data.source_reconciliation?.difference_percent || '—')}</div>
      `;
      stockCapitalFlowEl.innerHTML = renderObject(data.capital_flow);
      stockBlockTradesEl.innerHTML = renderObject(data.block_trades);
      stockOwnershipEl.innerHTML = renderObject({
        ownership_profile: data.ownership_profile,
        institutional_profile: data.institutional_profile,
      });

      const risks = Array.isArray(data.risk_flags) ? data.risk_flags.map((item) => safeText(item, '服务配置异常')) : [];
      stockResearchImpactEl.innerHTML = `
        <div><strong>市场分析：</strong>吸收板块、价格、资金流和大宗交易信号。</div>
        <div><strong>新闻事件：</strong>结合新闻、主题催化与潜在风险事件组织摘要。</div>
        <div><strong>数据提醒：</strong>${escapeHtml(risks.join('；') || '暂无额外风险提示。')}</div>
      `;
    }

    function renderLatestAnalysis(data) {
      const latest = data.latest || {};
      analysisDecisionEl.textContent = latest.decision_cn || latest.decision || '待加载';
      analysisDecisionEl.className = `badge ${decisionClass(latest.decision)}`;
      analysisConfidenceEl.textContent = latest.confidence || 'MEDIUM';
      analysisSummaryEl.textContent = safeText(latest.summary, '暂无已保存分析，请先运行研究。');
      analysisScoreEl.textContent = latest.score != null ? `${latest.score}/100` : '--';
      analysisDateEl.textContent = latest.analysis_date || '—';

      stockActionAdviceEl.innerHTML = `
        <div><strong>建议：</strong>${escapeHtml(latest.decision_cn || latest.decision || '待生成')}</div>
        <div><strong>时间范围：</strong>${escapeHtml(latest.time_horizon || '短中期')}</div>
        <div><strong>变化标识：</strong>${escapeHtml(latest.change_flag || '维持原判断')}</div>
      `;

      const reasons = Array.isArray(latest.thesis) && latest.thesis.length ? latest.thesis.map((item) => safeText(item, '建议原因暂不可用')) : ['暂无提取到明确的核心理由。'];
      const risks = Array.isArray(latest.risks) && latest.risks.length ? latest.risks.map((item) => safeText(item, '风险提示暂不可用')) : ['暂无提取到明确的主要风险。'];
      analysisReasonsEl.innerHTML = reasons.map((item) => `<li>${escapeHtml(item)}</li>`).join('');
      analysisRisksEl.innerHTML = risks.map((item) => `<li>${escapeHtml(item)}</li>`).join('');

      const history = Array.isArray(data.recent_history) ? data.recent_history : [];
      analysisHistoryEl.innerHTML = history.length ? history.map((item) => `
        <article class="history-item">
          <div class="history-item-head">
            <div>
              <h3>${escapeHtml(item.analysis_date || '—')} · ${escapeHtml(item.decision_cn || item.decision || '—')}</h3>
              <p class="subline">${escapeHtml(safeText(item.summary, '当前摘要暂不可用'))}</p>
            </div>
            <a href="${item.detail_url || '#'}">查看</a>
          </div>
          <div class="pill-row">
            <span class="tag">${escapeHtml(item.change_flag || '维持原判断')}</span>
          </div>
        </article>
      `).join('') : '<div class="subline">暂无历史分析。</div>';
    }

    Promise.all([loadStockProfile(ticker), loadLatestAnalysis(ticker)])
      .then(([profile, analysis]) => {
        renderStockProfile(profile);
        renderLatestAnalysis(analysis);
      })
      .catch((err) => {
        setHistoryLink(ticker);
        stockTickerEl.textContent = ticker || '—';
        stockNameEl.textContent = '加载失败';
        stockMetaEl.textContent = err?.message || '无法获取个股分析';
        analysisSummaryEl.textContent = '请检查 ticker、后端数据源或历史记录状态。';
        analysisHistoryEl.innerHTML = '<div class="subline">暂无可展示的历史结果。</div>';
      });
  </script>
</body>
</html>
"""
