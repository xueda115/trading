import importlib
import sys
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
VENDOR_ROOT = ROOT / "vendor" / "TradingAgents"
if str(VENDOR_ROOT) not in sys.path:
    sys.path.insert(0, str(VENDOR_ROOT))


class AkShareVendorImportTest(unittest.TestCase):
    def test_akshare_vendor_module_exposes_all_expected_methods(self):
        module = importlib.import_module("tradingagents.dataflows.akshare")

        self.assertTrue(callable(module.get_akshare_board_context))
        self.assertTrue(callable(module.get_akshare_capital_flow))
        self.assertTrue(callable(module.get_akshare_block_trades))
        self.assertTrue(callable(module.get_akshare_institutional_profile))

    def test_route_to_vendor_returns_board_context_payload_for_a_share(self):
        from tradingagents.dataflows.interface import route_to_vendor

        result = route_to_vendor("get_akshare_board_context", "000550.SZ")

        self.assertIsInstance(result, dict)
        self.assertEqual(result.get("symbol"), "000550")
        self.assertIn("concepts", result)
        self.assertIn("raw", result)


if __name__ == "__main__":
    unittest.main()
