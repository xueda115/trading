# TradingAgents Homepage Terminal UI Redesign Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Redesign the homepage in `server/main.py` into a more professional terminal-style research desk with a clearly visible history entry, denser command/workspace structure, and more stable overview cards.

**Architecture:** Keep the existing single-file FastAPI delivery model and implement the redesign entirely inside `INDEX_HTML` in `server/main.py`. Use regression-first changes in `tests/test_run_history_frontend.py` to lock the homepage contract for top navigation, command rail copy reduction, stable overview skeleton, and cleaner workspace empty states before editing the HTML/CSS/JS.

**Tech Stack:** Python 3.11, FastAPI, inline HTML/CSS/JS in `server/main.py`, unittest, existing local uvicorn workflow

---

## File structure

### Existing files to modify
- `server/main.py`
  - Restructure homepage top navigation, command rail, overview zone, workspace tabs, and related CSS.
  - Tighten homepage copy and preserve current `/history`, `/run`, `/run/start`, and `/run/status/{task_id}` wiring.
  - Adjust only the minimal inline JS needed to keep empty/loading/loaded states on the same UI skeleton.
- `tests/test_run_history_frontend.py`
  - Expand frontend contract coverage for homepage history visibility, overview skeleton stability, reduced text-heavy empty states, and main CTA/nav hierarchy.
- `CHANGE.md`
  - Append the shipped homepage redesign summary after tests and manual verification pass.

### Existing files to verify but not modify unless needed
- `tests/test_run_history_api.py`
  - Run as regression coverage to make sure history/search/payload behavior is untouched by the homepage-only redesign.
- `docs/superpowers/specs/2026-04-13-tradingagents-homepage-terminal-ui-redesign-design.md`
  - Treat as the source of truth for scope and verification.

### Runtime verification surface
- Homepage route served from `INDEX_HTML` in `server/main.py`
- Browser check at `http://127.0.0.1:18080/`

---

### Task 1: Lock the redesign contract with failing frontend tests

**Files:**
- Modify: `tests/test_run_history_frontend.py`
- Reference: `docs/superpowers/specs/2026-04-13-tradingagents-homepage-terminal-ui-redesign-design.md`
- Reference: `server/main.py`

- [ ] **Step 1: Write the failing test**

Replace the homepage-focused tests in `tests/test_run_history_frontend.py` with the following expanded assertions while keeping the history-page and stock-detail tests intact:

```python
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import server.main as main


class RunHistoryFrontendTest(unittest.TestCase):
    def test_index_html_contains_prominent_history_nav_entry(self):
        html = main.INDEX_HTML
        self.assertIn('href="/history"', html)
        self.assertIn('历史记录', html)
        self.assertIn('查看历史研究', html)
        self.assertIn('topbar-nav', html)
        self.assertIn('nav-action', html)

    def test_index_html_uses_command_rail_labels_instead_of_long_explainer_copy(self):
        html = main.INDEX_HTML
        self.assertIn('command-rail', html)
        self.assertIn('研究标的', html)
        self.assertIn('分析视角', html)
        self.assertIn('高级设置', html)
        self.assertIn('开始研究', html)
        self.assertNotIn('避免错误 ticker 直接消耗分析资源', html)
        self.assertNotIn('当前运行时会显示模型提供方与主分析模型，便于确认研究环境。', html)

    def test_homepage_dynamic_summary_blocks_reserve_height(self):
        html = main.INDEX_HTML
        self.assertIn('.symbol-name {', html)
        self.assertIn('min-height: 24px;', html)
        self.assertIn('.meta-copy {', html)
        self.assertIn('min-height: 44px;', html)
        self.assertIn('.recommendation-subline {', html)
        self.assertIn('min-height: 48px;', html)
        self.assertIn('.decision-rationale {', html)
        self.assertIn('min-height: 54px;', html)
        self.assertIn('.overview-shell {', html)
        self.assertIn('grid-template-rows: minmax(0, auto);', html)

    def test_workspace_empty_states_are_short_and_terminal_like(self):
        html = main.INDEX_HTML
        self.assertIn('workspace-tabs', html)
        self.assertIn('按阶段', html)
        self.assertIn('按角色', html)
        self.assertIn('数据流', html)
        self.assertIn('执行跟踪', html)
        self.assertIn('原始载荷', html)
        self.assertIn('流程尚未开始', html)
        self.assertNotIn('在真正运行前，先了解系统怎样从数据源推进到投资结论。', html)
        self.assertNotIn('这里会展示每一步节点 trace、时间戳和输出快照，适合诊断研究过程。', html)

    def test_stock_detail_html_contains_history_entry_point(self):
        html = main.STOCK_DETAIL_HTML
        self.assertIn('id="stockHistoryLink"', html)
        self.assertIn('历史查询', html)
        self.assertIn('/history?ticker=', html)

    def test_history_page_contains_ticker_date_search_controls(self):
        html = main.HISTORY_HTML
        self.assertIn('id="historyTicker"', html)
        self.assertIn('id="historyDate"', html)
        self.assertIn('/history/search', html)

    def test_history_page_supports_query_prefill(self):
        html = main.HISTORY_HTML
        self.assertIn('new URLSearchParams(window.location.search)', html)
        self.assertIn("params.get('ticker')", html)
        self.assertIn("params.get('date')", html)

    def test_history_detail_page_fetches_payload_endpoint(self):
        html = main.HISTORY_DETAIL_HTML
        self.assertIn('/history/', html)
        self.assertIn('/payload', html)
        self.assertIn('历史记录', html)


if __name__ == "__main__":
    unittest.main()
```

- [ ] **Step 2: Run test to verify it fails**

Run:
```bash
"/home/cow/code/tradingagents-server/.venv/bin/python" -m unittest tests.test_run_history_frontend -v
```

Expected: FAIL because `INDEX_HTML` does not yet contain the new nav classes, command-rail markers, compact empty-state copy, or the new overview shell selector.

- [ ] **Step 3: Write minimal implementation**

Do not change `server/main.py` yet beyond the smallest possible placeholders needed to make the new selectors/text targets exist if you want a quick red→less-red checkpoint. Add these minimal markers first near the homepage HTML/CSS so the rest of the redesign can build on stable names:

```html
<nav class="topbar-nav">
  <a class="nav-action" href="/history">历史记录 / 查看历史研究</a>
</nav>
```

```html
<aside class="panel rail command-rail">
```

```html
<section class="overview-shell hero-grid">
```

```html
<div class="tabs workspace-tabs">
```

```css
.overview-shell {
  display: grid;
  grid-template-rows: minmax(0, auto);
}
```

- [ ] **Step 4: Run test to verify it still captures remaining gaps**

Run:
```bash
"/home/cow/code/tradingagents-server/.venv/bin/python" -m unittest tests.test_run_history_frontend -v
```

Expected: Some assertions may still fail because the full markup/copy cleanup is not done yet, but the failures should now point at specific remaining HTML text/structure gaps rather than missing selector names.

- [ ] **Step 5: Commit**

```bash
git add tests/test_run_history_frontend.py server/main.py
git commit -m "test: lock homepage terminal redesign contract"
```

---

### Task 2: Rebuild the top navigation and left command rail

**Files:**
- Modify: `server/main.py:601-905`
- Modify: `server/main.py:1617-1730`
- Test: `tests/test_run_history_frontend.py`

- [ ] **Step 1: Write the failing test**

If Task 1 was implemented literally, the failing coverage already exists. Keep those assertions and add one more targeted assertion for the primary CTA hierarchy:

```python
def test_index_html_uses_primary_history_nav_and_single_main_cta(self):
    html = main.INDEX_HTML
    self.assertIn('class="nav-action" href="/history"', html)
    self.assertIn('class="btn-primary cta" id="runBtn"', html)
    self.assertIn('先校验标的', html)
    self.assertNotIn('局域网 API 已暴露', html)
```

- [ ] **Step 2: Run test to verify it fails**

Run:
```bash
"/home/cow/code/tradingagents-server/.venv/bin/python" -m unittest tests.test_run_history_frontend.RunHistoryFrontendTest.test_index_html_uses_primary_history_nav_and_single_main_cta -v
```

Expected: FAIL because the top bar still uses `status-strip` as the main container and still includes extra status-pill copy that the redesign wants to remove from the primary nav.

- [ ] **Step 3: Write minimal implementation**

In `server/main.py`, replace the current top-bar block with a cleaner nav split and compress the command rail copy. Use this shape:

```html
<div class="topbar">
  <div class="brand">
    <div class="brand-mark">TA</div>
    <div class="brand-copy">
      <h1>TradingAgents 研究台</h1>
      <p>Research terminal</p>
    </div>
  </div>
  <div class="topbar-nav-wrap">
    <nav class="topbar-nav">
      <a class="nav-action" href="/history">历史记录 / 查看历史研究</a>
      <span class="nav-meta" id="servicePill"><span class="dot"></span><span id="servicePillText">服务状态未知</span></span>
      <span class="nav-meta"><span class="dot"></span><span>模式 · Validate → Run → Review</span></span>
    </nav>
  </div>
</div>
```

Replace the command rail opening and headline copy with:

```html
<aside class="panel rail command-rail">
  <div class="panel-head">
    <div>
      <h2>命令面板</h2>
      <p>校验后再运行。</p>
    </div>
  </div>
```

Replace the long supporting copy blocks with shorter labels:

```html
<div class="block stack-sm">
  <div>
    <h3>研究标的</h3>
    <p class="supporting">输入 ticker 与日期。</p>
  </div>
```

```html
<div class="block stack-sm">
  <div class="label-row">
    <span>分析视角</span>
    <span class="hint" id="analystCount">已选 0 项</span>
  </div>
  <p class="supporting">默认市场 + 新闻。</p>
```

```html
<div class="block stack-sm">
  <div>
    <h3>运行配置</h3>
    <p class="supporting">确认当前模型环境。</p>
  </div>
```

```html
<p class="run-cta-note">先校验，再开始研究。</p>
```

Add CSS for the new navigation structure near the current topbar styles:

```css
.topbar-nav-wrap {
  display: flex;
  align-items: center;
  justify-content: flex-end;
}

.topbar-nav {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  justify-content: flex-end;
  gap: 10px;
}

.nav-action,
.nav-meta {
  display: inline-flex;
  align-items: center;
  gap: 8px;
  min-height: 38px;
  padding: 0 14px;
  border-radius: 999px;
  border: 1px solid var(--line);
}

.nav-action {
  text-decoration: none;
  color: var(--text);
  background: linear-gradient(180deg, rgba(201, 172, 115, 0.16), rgba(255,255,255,0.03));
  border-color: rgba(201, 172, 115, 0.34);
  font-size: 12px;
  font-weight: 800;
  letter-spacing: 0.04em;
}

.nav-meta {
  color: var(--muted);
  background: rgba(255,255,255,0.03);
  font-size: 12px;
}

.command-rail .panel-head p,
.command-rail .supporting,
.run-cta-note {
  font-size: 12px;
}
```

- [ ] **Step 4: Run test to verify it passes**

Run:
```bash
"/home/cow/code/tradingagents-server/.venv/bin/python" -m unittest tests.test_run_history_frontend -v
```

Expected: PASS for the nav/command-rail contract tests; other later redesign gaps may still fail until Tasks 3-4 are complete.

- [ ] **Step 5: Commit**

```bash
git add server/main.py tests/test_run_history_frontend.py
git commit -m "feat: redesign homepage nav and command rail"
```

---

### Task 3: Stabilize the overview zone and keep empty/loaded states on one skeleton

**Files:**
- Modify: `server/main.py:971-1202`
- Modify: `server/main.py:1761-1827`
- Modify: `server/main.py:2194-2478`
- Test: `tests/test_run_history_frontend.py`

- [ ] **Step 1: Write the failing test**

Add a test that requires the overview section to use the new stable shell and compact field labeling:

```python
def test_index_html_uses_stable_overview_shell_and_compact_meta_fields(self):
    html = main.INDEX_HTML
    self.assertIn('class="overview-shell hero-grid"', html)
    self.assertIn('overview-card-head', html)
    self.assertIn('sourceMetaList', html)
    self.assertIn('recommendationMeta', html)
    self.assertIn('terminal-context-grid', html)
    self.assertIn('line-clamp: 3;', html)
```

- [ ] **Step 2: Run test to verify it fails**

Run:
```bash
"/home/cow/code/tradingagents-server/.venv/bin/python" -m unittest tests.test_run_history_frontend.RunHistoryFrontendTest.test_index_html_uses_stable_overview_shell_and_compact_meta_fields -v
```

Expected: FAIL because the overview shell does not yet expose the compact head structure and 3-line clamp styling.

- [ ] **Step 3: Write minimal implementation**

Add stable overview wrappers and text clamps in `server/main.py`.

Use this HTML pattern in both overview cards:

```html
<section class="overview-shell hero-grid">
  <article class="symbol-card overview-card">
    <div class="overview-card-head">
      <p class="eyebrow">标的概览</p>
    </div>
    ...
  </article>

  <article class="decision-card overview-card">
    <div class="overview-card-head">
      <p class="eyebrow">最终建议</p>
    </div>
    ...
  </article>
</section>
```

Add CSS beside the current overview styles:

```css
.overview-shell {
  display: grid;
  grid-template-columns: 1.2fr 0.8fr;
  grid-template-rows: minmax(0, auto);
  gap: 16px;
  align-items: stretch;
}

.overview-card {
  min-height: 100%;
}

.overview-card-head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  min-height: 20px;
}

.meta-copy,
.recommendation-subline,
.decision-rationale {
  display: -webkit-box;
  -webkit-box-orient: vertical;
  overflow: hidden;
}

.meta-copy {
  min-height: 44px;
  line-clamp: 3;
  -webkit-line-clamp: 3;
}

.recommendation-subline {
  min-height: 48px;
  line-clamp: 3;
  -webkit-line-clamp: 3;
}

.decision-rationale {
  min-height: 54px;
  line-clamp: 3;
  -webkit-line-clamp: 3;
}

.symbol-meta-grid .metric,
.recommendation-meta-item,
.terminal-context-item {
  min-height: 78px;
}

#sourceMetaList {
  min-height: 34px;
  align-content: start;
}
```

Keep the JS on the same DOM skeleton rather than swapping layouts. In `renderSymbolCard(...)`, `renderRecommendation(...)`, and `renderSummary(...)`, continue updating existing nodes only:

```javascript
symbolSummaryEl.textContent = symbol.summary || (symbol.valid ? "标的已确认，可进入研究。" : "无法识别该股票代码。");
recommendationSublineEl.textContent = summary.rationale || "等待运行完成后生成投资建议。";
summaryDecisionEl.textContent = data.decision_summary?.rationale || data.decision || "暂无结论";
```

Do not replace the overview cards with alternate empty-state markup.

- [ ] **Step 4: Run test to verify it passes**

Run:
```bash
"/home/cow/code/tradingagents-server/.venv/bin/python" -m unittest tests.test_run_history_frontend -v
```

Expected: PASS for the overview-shell and min-height/line-clamp assertions.

- [ ] **Step 5: Commit**

```bash
git add server/main.py tests/test_run_history_frontend.py
git commit -m "feat: stabilize homepage overview skeleton"
```

---

### Task 4: Simplify the research workspace and terminal-style empty states

**Files:**
- Modify: `server/main.py:1830-1903`
- Modify: `server/main.py:2321-2449`
- Test: `tests/test_run_history_frontend.py`

- [ ] **Step 1: Write the failing test**

Add a test that requires short, professional empty-state copy and the renamed workspace tabs container:

```python
def test_index_html_uses_compact_workspace_empty_states(self):
    html = main.INDEX_HTML
    self.assertIn('class="tabs workspace-tabs"', html)
    self.assertIn('流程尚未开始', html)
    self.assertIn('运行后显示真实阶段卡片。', html)
    self.assertIn('暂无角色输出', html)
    self.assertIn('运行后按角色查看。', html)
    self.assertIn('暂无数据流', html)
    self.assertIn('运行后显示来源与去向。', html)
    self.assertIn('暂无执行跟踪', html)
    self.assertIn('运行后显示节点轨迹。', html)
```

- [ ] **Step 2: Run test to verify it fails**

Run:
```bash
"/home/cow/code/tradingagents-server/.venv/bin/python" -m unittest tests.test_run_history_frontend.RunHistoryFrontendTest.test_index_html_uses_compact_workspace_empty_states -v
```

Expected: FAIL because the current workspace panels still use longer instructional copy.

- [ ] **Step 3: Write minimal implementation**

Rename the tabs wrapper and compress the empty states in both initial HTML and JS fallback renderers.

Update the workspace tabs wrapper:

```html
<div class="tabs workspace-tabs">
```

Replace the stage empty state in the static HTML with:

```html
<div class="empty-state terminal-empty">
  <div class="example-grid compact-empty-grid">
    <article class="guide-card">
      <h3>流程尚未开始</h3>
      <p>先校验标的，再启动研究。</p>
    </article>
    <article class="guide-card">
      <h3>运行后显示什么</h3>
      <p>运行后显示真实阶段卡片。</p>
    </article>
  </div>
</div>
```

Replace the short empty states for the other panels:

```html
<div class="empty-state"><h3>暂无角色输出</h3><p>运行后按角色查看。</p></div>
<div class="empty-state"><h3>暂无数据流</h3><p>运行后显示来源与去向。</p></div>
<div class="empty-state"><h3>暂无执行跟踪</h3><p>运行后显示节点轨迹。</p></div>
```

Mirror the same text in the JS fallbacks:

```javascript
agentsViewEl.innerHTML = `<div class="empty-state"><h3>暂无角色输出</h3><p>运行后按角色查看。</p></div>`;
dataViewEl.innerHTML = `<div class="empty-state"><h3>暂无数据流</h3><p>运行后显示来源与去向。</p></div>`;
traceViewEl.innerHTML = `<div class="empty-state"><h3>暂无执行跟踪</h3><p>运行后显示节点轨迹。</p></div>`;
```

Replace the `renderStages([])` fallback with the same compact two-card empty state:

```javascript
stagesViewEl.innerHTML = `<div class="empty-state terminal-empty">
  <div class="example-grid compact-empty-grid">
    <article class="guide-card">
      <h3>流程尚未开始</h3>
      <p>先校验标的，再启动研究。</p>
    </article>
    <article class="guide-card">
      <h3>运行后显示什么</h3>
      <p>运行后显示真实阶段卡片。</p>
    </article>
  </div>
</div>`;
```

Add lightweight CSS:

```css
.workspace-tabs {
  gap: 8px;
}

.terminal-empty {
  min-height: 150px;
}

.compact-empty-grid {
  grid-template-columns: repeat(2, minmax(0, 1fr));
}
```

- [ ] **Step 4: Run test to verify it passes**

Run:
```bash
"/home/cow/code/tradingagents-server/.venv/bin/python" -m unittest tests.test_run_history_frontend -v
```

Expected: PASS for the compact workspace copy assertions.

- [ ] **Step 5: Commit**

```bash
git add server/main.py tests/test_run_history_frontend.py
git commit -m "feat: simplify homepage workspace empty states"
```

---

### Task 5: Run regressions, verify the page manually, and document the redesign

**Files:**
- Modify: `CHANGE.md`
- Verify: `server/main.py`
- Verify: `tests/test_run_history_frontend.py`
- Verify: `tests/test_run_history_api.py`

- [ ] **Step 1: Write the final documentation diff**

Append this section to `CHANGE.md`:

```markdown
## 2026-04-13

### Homepage terminal UI redesign
- 将首页顶部从状态条堆叠改为真正的主导航，`历史记录 / 查看历史研究` 现在作为明确可点击入口固定在顶部主导航中，不再伪装成普通状态 chip。
- 将左侧输入区压缩为更像 command rail 的结构，减少解释性文案，保留 ticker、日期、分析视角、高级设置和主 CTA 的清晰层级。
- 重构右上 overview 区的骨架与样式，对 symbol name、summary、recommendation subline、final rationale、meta cells/source chips 增加稳定展示高度与行数约束，降低空态/加载后抖动。
- 精简研究流程工作区的空态说明与 tab 层级，让首页更像专业投研终端而不是 demo 页面，同时不改变现有 history / realtime progress 路由契约。
```

- [ ] **Step 2: Run homepage/frontend regressions**

Run:
```bash
"/home/cow/code/tradingagents-server/.venv/bin/python" -m unittest tests.test_run_history_frontend -v
```

Expected: PASS

- [ ] **Step 3: Run history API regressions**

Run:
```bash
"/home/cow/code/tradingagents-server/.venv/bin/python" -m unittest tests.test_run_history_api -v
```

Expected: PASS

- [ ] **Step 4: Run the app and perform manual browser verification**

Run:
```bash
"/home/cow/code/tradingagents-server/.venv/bin/python" -m uvicorn server.main:app --host 127.0.0.1 --port 18080
```

In the browser, verify all of the following manually at `http://127.0.0.1:18080/`:

```text
1. 顶部一眼可见“历史记录 / 查看历史研究”，点击进入 /history。
2. 左侧 command rail 文案明显减少，主 CTA“开始研究”最突出。
3. 空态 overview 区和校验后/运行后 overview 区骨架保持稳定，没有明显跳高。
4. Workspace tabs 保持“按阶段 / 按角色 / 数据流 / 执行跟踪 / 原始载荷”结构，空态文字更短。
5. /history 页面仍能正常打开。
```

Expected: All checks pass.

- [ ] **Step 5: Commit**

```bash
git add server/main.py tests/test_run_history_frontend.py CHANGE.md
git commit -m "feat: ship homepage terminal ui redesign"
```
