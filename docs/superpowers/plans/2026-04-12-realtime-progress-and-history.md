# Realtime Progress And Run History Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Add true stage-by-stage realtime progress updates and a persistent ticker/date-based run history experience with search and read-only detail pages.

**Architecture:** Keep the current single-file FastAPI app in `server/main.py`, extending the existing polling-based `/run/start` + `/run/status/{task_id}` flow instead of introducing SSE/WebSockets. Persist finished runs to local JSON files under `data/run_history/` using a lightweight index plus per-run payload files, then serve a history search page and history detail page from new HTML strings and JSON endpoints in the same file.

**Tech Stack:** Python 3.11, FastAPI, Pydantic, unittest, pathlib/json, existing inline HTML/CSS/JS in `server/main.py`

---

## File structure

### Existing files to modify
- `server/main.py`
  - Extend graph-event progress reporting.
  - Add local history persistence helpers.
  - Add history APIs.
  - Add history search/detail HTML pages.
  - Add main-page entry point to history.
- `tests/test_run_progress_state_updates.py`
  - Expand progress tests from placeholder transition checks to graph-driven updates.
- `CHANGE.md`
  - Append shipped behavior after implementation is verified.

### New files to create
- `tests/test_run_history_api.py`
  - Backend persistence/search/detail endpoint tests.
- `tests/test_run_history_frontend.py`
  - Frontend wiring tests for history entry/search/detail pages.

### Runtime data paths created by code
- `data/run_history/index.json`
- `data/run_history/<history_id>.json`

---

### Task 1: Implement graph-driven realtime progress updates

**Files:**
- Modify: `server/main.py:3120-3605`
- Modify: `tests/test_run_progress_state_updates.py`

- [ ] **Step 1: Write the failing test**

Replace `tests/test_run_progress_state_updates.py` with tests that prove `_run_with_trace(...)` reports real stage changes from graph events rather than only a hardcoded transition:

```python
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

    def test_run_analysis_job_updates_live_job_before_completion(self):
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
            observed_snapshots.append({
                "status": snapshot["status"],
                "current_stage": snapshot["run_meta"]["current_stage"],
                "completed_stage_count": snapshot["run_meta"]["completed_stage_count"],
            })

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
```

- [ ] **Step 2: Run test to verify it fails**

Run:
```bash
"/home/cow/code/tradingagents-server/.venv/bin/python" -m unittest tests.test_run_progress_state_updates -v
```

Expected: FAIL because `_run_with_trace(...)` does not yet accept `progress_callback`, node-to-stage mapping is missing, or live job progress does not advance from streamed graph events.

- [ ] **Step 3: Write minimal implementation**

In `server/main.py`, add stage mapping and callback support near `_run_with_trace(...)`:

```python
STAGE_ORDER = [
    "symbol_validation",
    "market_intake",
    "research_debate",
    "risk_review",
    "portfolio_decision",
]


def _stage_from_node(node_name: str) -> str:
    name = (node_name or "").lower()
    if any(token in name for token in ["market", "news", "social", "fundamental", "collector"]):
        return "market_intake"
    if any(token in name for token in ["debate", "research"]):
        return "research_debate"
    if any(token in name for token in ["risk"]):
        return "risk_review"
    if any(token in name for token in ["portfolio", "trade", "decision"]):
        return "portfolio_decision"
    return "market_intake"


def _stage_summary_for_update(stage_id: str, node: str, update: Any) -> str:
    preview = _preview_text(_safe_json(update), 120)
    labels = {
        "market_intake": "正在收集市场与信息输入。",
        "research_debate": "正在进行研究辩论。",
        "risk_review": "正在进行风险审查。",
        "portfolio_decision": "正在形成组合决策。",
    }
    return preview or f"{labels.get(stage_id, '流程进行中')} 节点: {node}"


def _run_with_trace(ta: TradingAgentsGraph, ticker: str, date: str, config: Dict[str, Any], progress_callback=None) -> tuple:
    started_at = datetime.now(timezone.utc)
    ta.ticker = ticker
    state = ta.propagator.create_initial_state(ticker, date)
    final_state = dict(state)
    trace: List[Dict[str, Any]] = []
    graph_config = {"recursion_limit": config.get("max_recur_limit", 100)}
    stage_summaries: Dict[str, str] = {}

    for event in ta.graph.stream(state, stream_mode="updates", config=graph_config):
        event_dict = _safe_json(event)
        for node, update in event_dict.items():
            if isinstance(update, dict):
                final_state.update(update)
            trace.append(
                {
                    "step": len(trace) + 1,
                    "node": node,
                    "timestamp": datetime.now(timezone.utc).isoformat(),
                    "output": _clip_text(update, 8000),
                }
            )
            stage_id = _stage_from_node(node)
            completed_stage_count = min(STAGE_ORDER.index(stage_id) + 1, len(STAGE_ORDER) - 1)
            stage_summaries[stage_id] = _stage_summary_for_update(stage_id, node, update)
            if progress_callback:
                progress_callback(stage_id, completed_stage_count, stage_summaries, len(trace))

    ta.curr_state = final_state
    ta._log_state(date, final_state)
    decision = ta.process_signal(final_state.get("final_trade_decision", ""))
    finished_at = datetime.now(timezone.utc)
    return final_state, decision, trace, started_at, finished_at
```

Update `_build_run_response(...)` and `_run_analysis_job(...)` to pass progress through:

```python
def _build_run_response(req: RunRequest, task_id: Optional[str] = None) -> RunResponse:
    ...
    def on_progress(stage_id: str, completed_stage_count: int, stage_summaries: Dict[str, str], trace_steps: int) -> None:
        if task_id:
            _update_job_progress(
                task_id,
                current_stage=stage_id,
                completed_stage_count=completed_stage_count,
                stage_summaries=stage_summaries,
                trace_steps=trace_steps,
            )

    final_state, decision, trace, started_at, finished_at = _run_with_trace(
        graph,
        ticker,
        date,
        cfg,
        progress_callback=on_progress if task_id else None,
    )
    ...
```

```python
def _run_analysis_job(task_id: str, req: RunRequest) -> None:
    try:
        with RUN_JOBS_LOCK:
            if task_id in RUN_JOBS:
                RUN_JOBS[task_id]["status"] = "running"
                RUN_JOBS[task_id]["updated_at"] = datetime.now(timezone.utc).isoformat()
        response = _build_run_response(req, task_id=task_id)
        payload = response.model_dump()
        ...
```

Tighten `_update_job_progress(...)` so it uses `trace_steps` and stage order consistently:

```python
def _update_job_progress(task_id: str, current_stage: str, completed_stage_count: int, stage_summaries: Optional[Dict[str, str]] = None, trace_steps: Optional[int] = None) -> None:
    stage_summaries = stage_summaries or {}
    with RUN_JOBS_LOCK:
        job = RUN_JOBS.get(task_id)
        if not job:
            return
        stages = [dict(stage) for stage in (job.get("stages") or [])]
        current_index = next((index for index, stage in enumerate(stages) if stage.get("id") == current_stage), None)
        for index, stage in enumerate(stages):
            stage_id = stage.get("id")
            if stage_id in stage_summaries:
                stage["summary"] = stage_summaries[stage_id]
            if current_index is not None:
                if index < current_index:
                    stage["status"] = "completed"
                elif index == current_index:
                    stage["status"] = "running"
                elif stage.get("status") != "completed":
                    stage["status"] = "pending"
        run_meta = dict(job.get("run_meta") or {})
        run_meta["status"] = "RUNNING"
        run_meta["current_stage"] = current_stage
        run_meta["completed_stage_count"] = completed_stage_count
        run_meta["total_stage_count"] = len(stages)
        if trace_steps is not None:
            run_meta["trace_steps"] = trace_steps
        job["status"] = "running"
        job["stages"] = stages
        job["run_meta"] = run_meta
        job["updated_at"] = datetime.now(timezone.utc).isoformat()
```

- [ ] **Step 4: Run test to verify it passes**

Run:
```bash
"/home/cow/code/tradingagents-server/.venv/bin/python" -m unittest tests.test_run_progress_state_updates -v
```

Expected: PASS for both graph-driven progress tests.

- [ ] **Step 5: Commit**

```bash
git -C "/home/cow/code/tradingagents-server" add tests/test_run_progress_state_updates.py server/main.py
git -C "/home/cow/code/tradingagents-server" commit -m "feat: stream run progress by graph stage"
```

---

### Task 2: Add local run history persistence

**Files:**
- Modify: `server/main.py:20-120,3422-3605`
- Create: `tests/test_run_history_api.py`

- [ ] **Step 1: Write the failing test**

Create `tests/test_run_history_api.py` with persistence-focused tests:

```python
import json
import shutil
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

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

    def test_load_history_payload_returns_saved_payload(self):
        payload = {"history_id": "abc", "decision": "SELL"}
        (self.history_root / "abc.json").write_text(json.dumps(payload), encoding="utf-8")
        with patch.object(main, "_history_dir", return_value=self.history_root):
            loaded = main._load_history_payload("abc")
        self.assertEqual(loaded["decision"], "SELL")
```

- [ ] **Step 2: Run test to verify it fails**

Run:
```bash
"/home/cow/code/tradingagents-server/.venv/bin/python" -m unittest tests.test_run_history_api -v
```

Expected: FAIL because `_history_dir`, `_persist_run_history`, `_search_history`, or `_load_history_payload` do not yet exist.

- [ ] **Step 3: Write minimal implementation**

In `server/main.py`, add the history helpers near the existing run helpers:

```python
import json
...


def _history_dir() -> Path:
    path = Path(__file__).resolve().parent.parent / "data" / "run_history"
    path.mkdir(parents=True, exist_ok=True)
    return path


def _history_index_path() -> Path:
    return _history_dir() / "index.json"


def _history_summary_from_payload(payload: Dict[str, Any]) -> str:
    decision_summary = payload.get("decision_summary") or {}
    return str(decision_summary.get("rationale") or payload.get("decision") or "暂无摘要")


def _read_history_index() -> List[Dict[str, Any]]:
    index_path = _history_index_path()
    if not index_path.exists():
        return []
    try:
        data = json.loads(index_path.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        return []
    return [row for row in data if isinstance(row, dict)]


def _write_history_index(rows: List[Dict[str, Any]]) -> None:
    _history_index_path().write_text(json.dumps(rows, ensure_ascii=False, indent=2), encoding="utf-8")


def _persist_run_history(payload: Dict[str, Any], task_id: Optional[str] = None, status: str = "completed") -> Dict[str, Any]:
    history_id = uuid.uuid4().hex
    history_root = _history_dir()
    payload_file = f"{history_id}.json"
    created_at = datetime.now(timezone.utc).isoformat()
    request = payload.get("request") or {}
    symbol = payload.get("symbol") or {}
    record = {
        "history_id": history_id,
        "task_id": task_id,
        "ticker": request.get("ticker") or symbol.get("ticker") or "",
        "normalized_symbol": symbol.get("ticker") or request.get("ticker") or "",
        "analysis_date": request.get("date") or "",
        "created_at": created_at,
        "status": status,
        "decision": payload.get("decision") or payload.get("decision_summary", {}).get("label") or "UNKNOWN",
        "summary": _history_summary_from_payload(payload),
        "payload_file": payload_file,
    }
    stored_payload = {
        "history_id": history_id,
        "task_id": task_id,
        "stored_at": created_at,
        "status": status,
        **payload,
    }
    (history_root / payload_file).write_text(json.dumps(stored_payload, ensure_ascii=False, indent=2), encoding="utf-8")
    rows = _read_history_index()
    rows.append(record)
    rows.sort(key=lambda item: item.get("created_at", ""), reverse=True)
    _write_history_index(rows)
    return record


def _search_history(ticker: str, date: str) -> List[Dict[str, Any]]:
    target_ticker = (ticker or "").strip().lower()
    target_date = (date or "").strip()
    rows = []
    for row in _read_history_index():
        if str(row.get("ticker", "")).strip().lower() == target_ticker and str(row.get("analysis_date", "")).strip() == target_date:
            rows.append(row)
    rows.sort(key=lambda item: item.get("created_at", ""), reverse=True)
    return rows


def _load_history_payload(history_id: str) -> Dict[str, Any]:
    path = _history_dir() / f"{history_id}.json"
    if not path.exists():
        raise HTTPException(status_code=404, detail="history record not found")
    return json.loads(path.read_text(encoding="utf-8"))
```

Persist final results from both run paths:

```python
def _build_run_response(req: RunRequest, task_id: Optional[str] = None) -> RunResponse:
    ...
    response = RunResponse(...)
    return response


def run(req: RunRequest) -> RunResponse:
    try:
        response = _build_run_response(req)
        _persist_run_history(response.model_dump(), status="completed")
        return response
    ...
```

```python
def _run_analysis_job(task_id: str, req: RunRequest) -> None:
    try:
        ...
        payload = response.model_dump()
        history_record = _persist_run_history(payload, task_id=task_id, status="completed")
        with RUN_JOBS_LOCK:
            RUN_JOBS[task_id] = {
                "task_id": task_id,
                "history_id": history_record["history_id"],
                "status": "completed",
                **payload,
                "updated_at": datetime.now(timezone.utc).isoformat(),
            }
    except HTTPException as exc:
        error_payload = {
            "request": _request_block(req, req.selected_analysts or ["market", "social", "news", "fundamentals"]),
            "symbol": {},
            "decision": "ERROR",
            "decision_summary": {"label": "ERROR", "rationale": str(exc.detail)},
            "run_meta": {"status": "FAILED"},
            "stages": [],
            "workflow": [],
            "dataflows": [],
            "node_outputs": [],
            "trace": [],
            "final_state": {},
            "error": {"detail": exc.detail, "status_code": exc.status_code},
        }
        history_record = _persist_run_history(error_payload, task_id=task_id, status="failed")
        with RUN_JOBS_LOCK:
            RUN_JOBS[task_id] = {
                "task_id": task_id,
                "history_id": history_record["history_id"],
                "status": "failed",
                "error": {"detail": exc.detail, "status_code": exc.status_code},
                "updated_at": datetime.now(timezone.utc).isoformat(),
            }
```

- [ ] **Step 4: Run test to verify it passes**

Run:
```bash
"/home/cow/code/tradingagents-server/.venv/bin/python" -m unittest tests.test_run_history_api -v
```

Expected: PASS for payload persistence, search filtering, and payload loading.

- [ ] **Step 5: Commit**

```bash
git -C "/home/cow/code/tradingagents-server" add tests/test_run_history_api.py server/main.py
git -C "/home/cow/code/tradingagents-server" commit -m "feat: persist run history locally"
```

---

### Task 3: Add history search and detail APIs

**Files:**
- Modify: `server/main.py:3600-3695`
- Modify: `tests/test_run_history_api.py`

- [ ] **Step 1: Write the failing test**

Append endpoint tests to `tests/test_run_history_api.py`:

```python
from fastapi.testclient import TestClient
...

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
```

- [ ] **Step 2: Run test to verify it fails**

Run:
```bash
"/home/cow/code/tradingagents-server/.venv/bin/python" -m unittest tests.test_run_history_api -v
```

Expected: FAIL because `/history/search` and `/history/{history_id}/payload` do not yet exist.

- [ ] **Step 3: Write minimal implementation**

In `server/main.py`, add the API endpoints:

```python
@app.get("/history/search")
def history_search(ticker: str, date: str) -> List[Dict[str, Any]]:
    results = []
    for row in _search_history(ticker, date):
        results.append(
            {
                "history_id": row.get("history_id"),
                "ticker": row.get("ticker"),
                "normalized_symbol": row.get("normalized_symbol"),
                "analysis_date": row.get("analysis_date"),
                "created_at": row.get("created_at"),
                "status": row.get("status"),
                "decision": row.get("decision"),
                "summary": row.get("summary"),
                "detail_url": f"/history/{row.get('history_id')}",
            }
        )
    return results


@app.get("/history/{history_id}/payload")
def history_payload(history_id: str) -> Dict[str, Any]:
    return _load_history_payload(history_id)
```

- [ ] **Step 4: Run test to verify it passes**

Run:
```bash
"/home/cow/code/tradingagents-server/.venv/bin/python" -m unittest tests.test_run_history_api -v
```

Expected: PASS for both persistence helpers and history API endpoints.

- [ ] **Step 5: Commit**

```bash
git -C "/home/cow/code/tradingagents-server" add tests/test_run_history_api.py server/main.py
git -C "/home/cow/code/tradingagents-server" commit -m "feat: add history query endpoints"
```

---

### Task 4: Add history search and history detail pages

**Files:**
- Modify: `server/main.py:30-2600,3600-3735`
- Create: `tests/test_run_history_frontend.py`

- [ ] **Step 1: Write the failing test**

Create `tests/test_run_history_frontend.py`:

```python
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

    def test_history_page_contains_ticker_date_search_controls(self):
        html = main.HISTORY_HTML
        self.assertIn('id="historyTicker"', html)
        self.assertIn('id="historyDate"', html)
        self.assertIn("/history/search", html)

    def test_history_detail_page_fetches_payload_endpoint(self):
        html = main.HISTORY_DETAIL_HTML
        self.assertIn("/history/", html)
        self.assertIn("/payload", html)
        self.assertIn("历史记录", html)
```

- [ ] **Step 2: Run test to verify it fails**

Run:
```bash
"/home/cow/code/tradingagents-server/.venv/bin/python" -m unittest tests.test_run_history_frontend -v
```

Expected: FAIL because `HISTORY_HTML`, `HISTORY_DETAIL_HTML`, or the main-page history entry do not yet exist.

- [ ] **Step 3: Write minimal implementation**

In `server/main.py`, add two new HTML strings and route handlers.

Add a history entry to the main page action area in `INDEX_HTML`:

```html
<a class="top-link" href="/history">历史记录</a>
```

Add `HISTORY_HTML` with a search form and result rendering:

```python
HISTORY_HTML = """
<!doctype html>
<html lang="zh-CN">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>TradingAgents 历史记录</title>
</head>
<body>
  <main>
    <a href="/">返回研究台</a>
    <h1>历史记录</h1>
    <input id="historyTicker" placeholder="输入 ticker" />
    <input id="historyDate" type="date" />
    <button id="historySearchBtn">查询</button>
    <div id="historyResults">请输入 ticker 和日期进行查询。</div>
  </main>
  <script>
    const tickerEl = document.getElementById('historyTicker');
    const dateEl = document.getElementById('historyDate');
    const resultsEl = document.getElementById('historyResults');
    document.getElementById('historySearchBtn').addEventListener('click', async () => {
      const url = `/history/search?ticker=${encodeURIComponent(tickerEl.value)}&date=${encodeURIComponent(dateEl.value)}`;
      const res = await fetch(url);
      const rows = await res.json();
      if (!rows.length) {
        resultsEl.textContent = '该 ticker/date 暂无历史记录。';
        return;
      }
      resultsEl.innerHTML = rows.map((row) => `
        <article>
          <h2>${row.normalized_symbol || row.ticker}</h2>
          <div>${row.analysis_date} · ${row.created_at}</div>
          <div>${row.decision} · ${row.status}</div>
          <p>${row.summary || '暂无摘要'}</p>
          <a href="${row.detail_url}">查看详情</a>
        </article>
      `).join('');
    });
  </script>
</body>
</html>
"""
```

Add `HISTORY_DETAIL_HTML` with payload loading:

```python
HISTORY_DETAIL_HTML = """
<!doctype html>
<html lang="zh-CN">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>TradingAgents 历史详情</title>
</head>
<body>
  <main>
    <a href="/history">返回历史记录</a>
    <h1>历史记录</h1>
    <div id="historyBanner">当前页面展示的是已保存的历史快照。</div>
    <pre id="historyPayload">加载中...</pre>
  </main>
  <script>
    const historyId = decodeURIComponent(window.location.pathname.split('/').pop() || '');
    const payloadEl = document.getElementById('historyPayload');
    async function loadHistoryPayload() {
      const res = await fetch(`/history/${historyId}/payload`);
      const data = await res.json();
      payloadEl.textContent = JSON.stringify(data, null, 2);
    }
    loadHistoryPayload();
  </script>
</body>
</html>
"""
```

Add the page routes:

```python
@app.get("/history", response_class=HTMLResponse)
def history_page() -> str:
    return HISTORY_HTML


@app.get("/history/{history_id}", response_class=HTMLResponse)
def history_detail_page(history_id: str) -> str:
    return HISTORY_DETAIL_HTML
```

- [ ] **Step 4: Run test to verify it passes**

Run:
```bash
"/home/cow/code/tradingagents-server/.venv/bin/python" -m unittest tests.test_run_history_frontend -v
```

Expected: PASS for main page entry, history search page controls, and history detail page payload fetch wiring.

- [ ] **Step 5: Commit**

```bash
git -C "/home/cow/code/tradingagents-server" add tests/test_run_history_frontend.py server/main.py
git -C "/home/cow/code/tradingagents-server" commit -m "feat: add history pages"
```

---

### Task 5: Verify end-to-end regressions and record shipped changes

**Files:**
- Modify: `CHANGE.md`
- Modify: `server/main.py` (only if verification exposes a regression)
- Modify: `tests/test_run_progress_state_updates.py`
- Modify: `tests/test_run_history_api.py`
- Modify: `tests/test_run_history_frontend.py`

- [ ] **Step 1: Write the failing documentation expectation**

Append a testable checklist to your working notes before editing `CHANGE.md`:

```text
Need CHANGE.md entry covering:
- true graph-driven realtime stage progress
- persistent run history storage
- history search API/page
- history detail API/page
```

This step is intentionally manual because `CHANGE.md` itself is the artifact to update after verification.

- [ ] **Step 2: Run the full targeted test suite first**

Run:
```bash
"/home/cow/code/tradingagents-server/.venv/bin/python" -m unittest \
  tests.test_run_progress_api \
  tests.test_run_progress_frontend \
  tests.test_run_progress_state_updates \
  tests.test_run_history_api \
  tests.test_run_history_frontend -v
```

Expected: PASS across all progress and history tests.

- [ ] **Step 3: Update CHANGE.md with the shipped behavior**

Append this section to `CHANGE.md`:

```markdown
---

## 2026-04-12

### Realtime progress and run history
- 将 `server/main.py` 中的运行进度从“初始种子 + 最终完成”升级为基于 graph event 的实时阶段推进，轮询 `/run/status/{task_id}` 时可以看到阶段随执行过程更新。
- 为运行结果新增本地持久化目录 `data/run_history/`，每次分析完成后会保存完整 payload，同时维护轻量索引，便于后续按条件检索。
- 新增历史查询接口 `GET /history/search?ticker=...&date=...`，支持按 ticker + date 检索同日多次研究结果，并按创建时间倒序返回。
- 新增历史详情接口 `GET /history/{history_id}/payload`，可直接读取某次已保存运行的完整结果，不必重新执行 agent。
- 新增历史记录页面 `GET /history` 和历史详情页面 `GET /history/{history_id}`，支持从主研究台进入历史检索与只读回看流程。
```

- [ ] **Step 4: Run the full targeted test suite again**

Run:
```bash
"/home/cow/code/tradingagents-server/.venv/bin/python" -m unittest \
  tests.test_run_progress_api \
  tests.test_run_progress_frontend \
  tests.test_run_progress_state_updates \
  tests.test_run_history_api \
  tests.test_run_history_frontend -v
```

Expected: PASS with no regressions introduced by the final edits.

- [ ] **Step 5: Commit**

```bash
git -C "/home/cow/code/tradingagents-server" add CHANGE.md tests/test_run_progress_state_updates.py tests/test_run_history_api.py tests/test_run_history_frontend.py server/main.py
git -C "/home/cow/code/tradingagents-server" commit -m "feat: add realtime progress history workflow"
```

---

## Self-review

### Spec coverage
- True stage-by-stage realtime progress: covered in Task 1.
- Local payload + lightweight index persistence: covered in Task 2.
- Search/detail APIs: covered in Task 3.
- Search/detail pages + main page entry: covered in Task 4.
- Error handling and regression verification: covered in Tasks 2-5.
- `CHANGE.md` update: covered in Task 5.

### Placeholder scan
- No `TODO`, `TBD`, or “similar to above” placeholders remain.
- Each task includes exact file paths, test commands, and concrete code blocks.

### Type consistency
- Helper names are consistent across tasks: `_stage_from_node`, `_run_with_trace(..., progress_callback=...)`, `_persist_run_history`, `_search_history`, `_load_history_payload`, `HISTORY_HTML`, and `HISTORY_DETAIL_HTML`.
- Endpoint paths are consistent across tests and implementation steps.
