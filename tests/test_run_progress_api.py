import sys
import time
import unittest
from pathlib import Path
from unittest.mock import patch

from fastapi.testclient import TestClient


ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import server.main as main


class RealtimeRunProgressTest(unittest.TestCase):
    def setUp(self):
        self.client = TestClient(main.app)

    def test_start_run_returns_task_id_for_progress_tracking(self):
        with patch.object(main, "_validate_symbol_payload", return_value={
            "valid": True,
            "ticker": "000550.SZ",
            "normalized_symbol": "000550.SZ",
            "name_en": "JMC",
            "name_zh": "江铃汽车",
            "exchange": "SHZ",
            "market": "cn_market",
            "sector": "Auto",
            "industry": "Auto",
            "currency": "CNY",
            "latest_price": 18.76,
            "change_percent": 2.79,
            "price_timestamp": "2026-04-12",
            "summary": "ok",
            "error_message": "",
            "market_hint": "深圳主板",
            "exchange_hint": "深圳证券交易所",
            "suggested_symbol": "000550.SZ",
            "hint_message": "",
            "normalization_note": "",
        }), patch.object(main, "_is_a_share_ticker", return_value=False), patch.object(main, "_run_analysis_job") as run_job:
            response = self.client.post(
                "/run/start",
                json={"ticker": "000550.sz", "date": "2026-04-12", "selected_analysts": ["market", "news"]},
            )

        self.assertEqual(response.status_code, 200)
        payload = response.json()
        self.assertIn("task_id", payload)
        self.assertEqual(payload["status"], "queued")
        run_job.assert_called_once()

    def test_run_status_returns_running_progress_snapshot(self):
        task_id = "task-demo"
        main.RUN_JOBS[task_id] = {
            "status": "running",
            "request": {"ticker": "000550.sz", "date": "2026-04-12", "selected_analysts": ["market"]},
            "symbol": {"ticker": "000550.SZ"},
            "run_meta": {"current_stage": "market_intake", "completed_stage_count": 1, "total_stage_count": 5},
            "stages": [
                {"id": "symbol_validation", "status": "completed", "summary": "done"},
                {"id": "market_intake", "status": "running", "summary": "running"},
            ],
            "updated_at": time.time(),
        }
        try:
            response = self.client.get(f"/run/status/{task_id}")
        finally:
            main.RUN_JOBS.pop(task_id, None)

        self.assertEqual(response.status_code, 200)
        payload = response.json()
        self.assertEqual(payload["status"], "running")
        self.assertEqual(payload["run_meta"]["current_stage"], "market_intake")
        self.assertEqual(payload["run_meta"]["completed_stage_count"], 1)
        self.assertEqual(payload["stages"][1]["status"], "running")


if __name__ == "__main__":
    unittest.main()
