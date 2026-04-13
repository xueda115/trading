import json
import shutil
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from fastapi.testclient import TestClient

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import server.main as main


class RunHistoryApiTest(unittest.TestCase):
    def setUp(self):
        self.tmpdir = tempfile.mkdtemp(prefix="run-history-")
        self.addCleanup(shutil.rmtree, self.tmpdir, ignore_errors=True)
        self.history_root = Path(self.tmpdir)

    def test_persist_run_history_writes_payload_and_index(self):
        payload = {
            "decision": "BUY",
            "request": {"ticker": "000550.sz", "date": "2026-04-12", "selected_analysts": ["market"]},
            "symbol": {"ticker": "000550.SZ"},
            "decision_summary": {"label": "BUY", "rationale": "strong setup"},
            "run_meta": {"status": "COMPLETED"},
            "stages": [],
            "workflow": [],
            "dataflows": [],
            "node_outputs": [],
            "trace": [],
            "final_state": {},
            "error": {},
        }
        with patch.object(main, "_history_dir", return_value=self.history_root):
            record = main._persist_run_history(payload, task_id="task-1", status="completed")

        self.assertEqual(record["ticker"], "000550.sz")
        self.assertEqual(record["analysis_date"], "2026-04-12")
        self.assertEqual(record["status"], "completed")
        payload_path = self.history_root / record["payload_file"]
        self.assertTrue(payload_path.exists())
        index_path = self.history_root / "index.json"
        self.assertTrue(index_path.exists())
        index_data = json.loads(index_path.read_text(encoding="utf-8"))
        self.assertEqual(index_data[0]["history_id"], record["history_id"])

    def test_search_history_filters_by_ticker_and_date(self):
        rows = [
            {"history_id": "a", "ticker": "000550.sz", "analysis_date": "2026-04-12", "created_at": "2026-04-12T10:00:00+00:00"},
            {"history_id": "b", "ticker": "000550.sz", "analysis_date": "2026-04-12", "created_at": "2026-04-12T12:00:00+00:00"},
            {"history_id": "c", "ticker": "600000.ss", "analysis_date": "2026-04-12", "created_at": "2026-04-12T09:00:00+00:00"},
        ]
        with patch.object(main, "_read_history_index", return_value=rows):
            result = main._search_history("000550.sz", "2026-04-12")

        self.assertEqual([item["history_id"] for item in result], ["b", "a"])

    def test_search_history_matches_normalized_ticker_variant(self):
        rows = [
            {
                "history_id": "a",
                "ticker": "300750",
                "normalized_symbol": "300750.SZ",
                "analysis_date": "2026-04-12",
                "created_at": "2026-04-12T10:00:00+00:00",
            }
        ]
        with patch.object(main, "_read_history_index", return_value=rows):
            result = main._search_history("300750.SZ", "2026-04-12")

        self.assertEqual([item["history_id"] for item in result], ["a"])

    def test_load_history_payload_returns_saved_payload(self):
        payload = {"history_id": "abc", "decision": "SELL"}
        (self.history_root / "abc.json").write_text(json.dumps(payload), encoding="utf-8")
        with patch.object(main, "_history_dir", return_value=self.history_root):
            loaded = main._load_history_payload("abc")
        self.assertEqual(loaded["decision"], "SELL")


class RunHistoryApiEndpointTest(unittest.TestCase):
    def setUp(self):
        self.client = TestClient(main.app)

    def test_history_search_endpoint_returns_matches(self):
        with patch.object(main, "_search_history", return_value=[
            {
                "history_id": "h1",
                "ticker": "000550.sz",
                "normalized_symbol": "000550.SZ",
                "analysis_date": "2026-04-12",
                "created_at": "2026-04-12T12:00:00+00:00",
                "status": "completed",
                "decision": "BUY",
                "summary": "strong setup",
                "payload_file": "h1.json",
            }
        ]):
            response = self.client.get("/history/search", params={"ticker": "000550.sz", "date": "2026-04-12"})

        self.assertEqual(response.status_code, 200)
        payload = response.json()
        self.assertEqual(payload[0]["history_id"], "h1")
        self.assertEqual(payload[0]["detail_url"], "/history/h1")

    def test_history_payload_endpoint_returns_saved_payload(self):
        with patch.object(main, "_load_history_payload", return_value={"history_id": "h1", "decision": "SELL"}):
            response = self.client.get("/history/h1/payload")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["decision"], "SELL")


if __name__ == "__main__":
    unittest.main()
