import sys
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import server.main as main


class _FakePropagator:
    def create_initial_state(self, ticker, date):
        return {"ticker": ticker, "date": date}


class _FakeGraph:
    def stream(self, state, stream_mode, config):
        yield {"market_collector": {"market_summary": "market ready"}}
        yield {"debate_room": {"debate_summary": "debate running"}}
        yield {"risk_manager": {"risk_summary": "risk running"}}
        yield {"portfolio_manager": {"final_trade_decision": "BUY"}}


class _FakeTradingAgents:
    def __init__(self):
        self.propagator = _FakePropagator()
        self.graph = _FakeGraph()
        self.curr_state = {}
        self.ticker = ""

    def _log_state(self, date, state):
        self.logged = (date, state)

    def process_signal(self, raw):
        return "BUY"


class RealtimeProgressStateUpdateTest(unittest.TestCase):
    def test_run_progress_seed_uses_frontend_compatible_stage_shape(self):
        req = main.RunRequest(ticker="000550.sz", date="2026-04-12", selected_analysts=["market", "news"])
        seed = main._run_progress_seed(req, {"ticker": "000550.SZ", "name_zh": "江铃汽车", "sector": "汽车"})

        self.assertEqual(len(seed["stages"]), 5)
        first_stage = seed["stages"][0]
        second_stage = seed["stages"][1]

        self.assertEqual(first_stage["order"], 1)
        self.assertEqual(first_stage["title"], "标的确认")
        self.assertEqual(first_stage["active_roles"], ["system"])
        self.assertIn("details", first_stage)
        self.assertEqual(second_stage["title"], "市场与信息采集")
        self.assertTrue(second_stage["active_roles"])

    def test_run_with_trace_reports_stage_updates_from_graph_events(self):
        observed = []

        def progress_callback(stage_id, completed_stage_count, stage_summaries, trace_steps):
            observed.append(
                {
                    "stage_id": stage_id,
                    "completed_stage_count": completed_stage_count,
                    "stage_summaries": dict(stage_summaries),
                    "trace_steps": trace_steps,
                }
            )

        fake_graph = _FakeTradingAgents()
        final_state, decision, trace, started_at, finished_at = main._run_with_trace(
            fake_graph,
            "000550.sz",
            "2026-04-12",
            {"max_recur_limit": 20},
            progress_callback=progress_callback,
        )

        self.assertEqual(decision, "BUY")
        self.assertEqual(len(trace), 4)
        self.assertEqual(observed[0]["stage_id"], "market_intake")
        self.assertEqual(observed[1]["stage_id"], "research_debate")
        self.assertEqual(observed[2]["stage_id"], "risk_review")
        self.assertEqual(observed[3]["stage_id"], "portfolio_decision")
        self.assertEqual(observed[3]["completed_stage_count"], 4)
        self.assertEqual(observed[3]["trace_steps"], 4)
        self.assertIn("portfolio_decision", observed[3]["stage_summaries"])

    def test_run_analysis_job_updates_stage_progress_before_completion(self):
        task_id = "task-live-progress"
        req = main.RunRequest(ticker="000550.sz", date="2026-04-12", selected_analysts=["market", "news"])
        main.RUN_JOBS[task_id] = {
            "task_id": task_id,
            "status": "queued",
            "request": {"ticker": "000550.sz", "date": "2026-04-12", "selected_analysts": ["market", "news"]},
            "symbol": {"ticker": "000550.SZ"},
            "run_meta": {"current_stage": "market_intake", "completed_stage_count": 1, "total_stage_count": 5, "trace_steps": 0},
            "stages": [
                {"id": "symbol_validation", "status": "completed", "summary": "done"},
                {"id": "market_intake", "status": "running", "summary": "running"},
                {"id": "research_debate", "status": "pending", "summary": "pending"},
                {"id": "risk_review", "status": "pending", "summary": "pending"},
                {"id": "portfolio_decision", "status": "pending", "summary": "pending"},
            ],
        }

        observed_snapshots = []

        def fake_build(req_obj, task_id=None):
            snapshot = main.RUN_JOBS[task_id]
            observed_snapshots.append(
                {
                    "status": snapshot["status"],
                    "current_stage": snapshot["run_meta"]["current_stage"],
                    "completed_stage_count": snapshot["run_meta"]["completed_stage_count"],
                }
            )

            class _Resp:
                def model_dump(self_nonlocal):
                    return {
                        "decision": "BUY",
                        "request": snapshot["request"],
                        "symbol": snapshot["symbol"],
                        "symbol_sources": {},
                        "market_context": {},
                        "config_used": {},
                        "run_meta": {"current_stage": "portfolio_decision", "completed_stage_count": 5, "total_stage_count": 5, "trace_steps": 4},
                        "decision_summary": {"label": "BUY", "rationale": "done"},
                        "stages": [
                            {"id": "symbol_validation", "status": "completed", "summary": "done"},
                            {"id": "market_intake", "status": "completed", "summary": "done"},
                            {"id": "research_debate", "status": "completed", "summary": "done"},
                            {"id": "risk_review", "status": "completed", "summary": "done"},
                            {"id": "portfolio_decision", "status": "completed", "summary": "done"},
                        ],
                        "workflow": [],
                        "dataflows": [],
                        "node_outputs": [],
                        "trace": [],
                        "final_state": {},
                        "error": {},
                    }

            return _Resp()

        original = main._build_run_response
        try:
            main._build_run_response = fake_build
            main._update_job_progress(
                task_id,
                current_stage="research_debate",
                completed_stage_count=2,
                stage_summaries={
                    "market_intake": "已完成市场采集。",
                    "research_debate": "正在进行研究辩论。",
                },
                trace_steps=2,
            )
            main._run_analysis_job(task_id, req)
        finally:
            main._build_run_response = original
            main.RUN_JOBS.pop(task_id, None)

        self.assertEqual(observed_snapshots[0]["status"], "running")
        self.assertEqual(observed_snapshots[0]["current_stage"], "research_debate")
        self.assertEqual(observed_snapshots[0]["completed_stage_count"], 2)


if __name__ == "__main__":
    unittest.main()
