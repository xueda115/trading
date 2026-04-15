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
        self.assertIn('开始分析', html)
        self.assertNotIn('避免错误 ticker 直接消耗分析资源', html)
        self.assertNotIn('当前运行时会显示模型提供方与主分析模型，便于确认研究环境。', html)
    def test_index_html_uses_primary_history_nav_and_single_main_cta(self):
        html = main.INDEX_HTML
        self.assertIn('class="nav-action" href="/history"', html)
        self.assertEqual(html.count('class="btn-primary cta" id="runBtn"'), 1)
        self.assertIn('id="validateBtn"', html)
        self.assertIn('>校验<', html)
        self.assertIn('>状态<', html)
        self.assertIn('>重置<', html)
        self.assertIn('先完成标的校验，再启动分析。', html)
        self.assertNotIn('局域网 API 已暴露', html)

    def test_index_html_uses_stable_overview_shell_and_compact_meta_fields(self):
        html = main.INDEX_HTML
        self.assertIn('class="overview-shell hero-grid"', html)
        self.assertIn('overview-card-head', html)
        self.assertIn('sourceMetaList', html)
        self.assertIn('recommendationMeta', html)
        self.assertIn('terminal-context-grid', html)
        self.assertIn('line-clamp: 3;', html)

    def test_index_html_adds_top_status_strip_and_progress_stepper(self):
        html = main.INDEX_HTML
        self.assertIn('class="summary-strip"', html)
        self.assertIn('id="summaryStrip"', html)
        self.assertIn('分析阶段', html)
        self.assertIn('当前状态', html)
        self.assertIn('分析视角', html)
        self.assertIn('置信度', html)
        self.assertIn('class="progress-stepper" id="progressStepper"', html)

    def test_index_html_uses_condensed_symbol_tags_and_formatted_numbers(self):
        html = main.INDEX_HTML
        self.assertIn('class="symbol-facts" id="symbolFacts"', html)
        self.assertIn('font-variant-numeric: tabular-nums;', html)
        self.assertIn('formatNumber(value, digits = 2)', html)
        self.assertIn('formatTimestamp(value)', html)

    def test_index_html_uses_prominent_quote_price_and_red_up_green_down_badges(self):
        html = main.INDEX_HTML
        self.assertIn('font: 700 clamp(40px, 6vw, 48px)/0.95 var(--display);', html)
        self.assertIn('display: inline-flex;', html)
        self.assertIn('directionIcon = !hasChange ? "" : change > 0 ? "🔴" : change < 0 ? "🟢" : "";', html)
        self.assertIn('formatNumber(symbol.latest_price, 2)', html)
        self.assertIn('formatNumber(change, 2)', html)
        self.assertIn('.terminal-price-change.up {', html)
        self.assertIn('.terminal-price-change.down {', html)

    def test_index_html_uses_localized_error_panel_instead_of_raw_failure_dump(self):
        html = main.INDEX_HTML
        self.assertIn('class="error-state localized-error"', html)
        self.assertIn('模型配置缺失', html)
        self.assertIn('展开技术详情', html)
        self.assertIn('humanizeRunError(message)', html)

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
