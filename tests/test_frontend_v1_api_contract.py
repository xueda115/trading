import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import server.main as main


class FrontendV1ApiContractTest(unittest.TestCase):
    def test_home_v1_shape(self):
        payload = main.home_v1_data()
        for key in [
            "watchlist_count",
            "market_summary",
            "macro_summary",
            "watchlist_preview",
        ]:
            self.assertIn(key, payload)
        self.assertIsInstance(payload["watchlist_preview"], list)

    def test_watchlist_v1_shape(self):
        payload = main.watchlist_v1_list(page=1, page_size=20)
        for key in ["items", "total", "page", "page_size"]:
            self.assertIn(key, payload)

    def test_stock_v1_shape(self):
        payload = main.stock_v1_detail("NVDA")
        for key in ["ticker", "summary", "recommendation_label", "updated_at", "data_status"]:
            self.assertIn(key, payload)


if __name__ == "__main__":
    unittest.main()
