import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import server.main as main


class RunHistoryFrontendTest(unittest.TestCase):
    def test_index_html_contains_history_entry_point(self):
        html = main.INDEX_HTML
        self.assertIn('href="/history"', html)
        self.assertIn('历史记录', html)

    def test_index_html_has_prominent_history_button_copy(self):
        html = main.INDEX_HTML
        self.assertIn('查看历史研究', html)

    def test_stock_detail_html_contains_history_entry_point(self):
        html = main.STOCK_DETAIL_HTML
        self.assertIn('id="stockHistoryLink"', html)
        self.assertIn('历史查询', html)
        self.assertIn('/history?ticker=', html)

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
