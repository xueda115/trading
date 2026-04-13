# Realtime Progress And Run History Design

## Context
The TradingAgents console already supports `POST /run/start` and `GET /run/status/{task_id}` polling, but the backend still only exposes a coarse progress snapshot. The UI can look stuck because the live job state is not updated from actual graph events through all research stages. Separately, completed runs are not persisted in a way that supports fast retrieval, so users must rerun analysis to revisit prior results.

This design adds two connected capabilities:
1. true stage-by-stage realtime progress driven by graph events
2. a persistent run-history experience with ticker/date lookup and read-only historical result pages

## Goals
- Make `/run/status/{task_id}` reflect real stage advancement during execution.
- Persist completed and failed runs locally so they can be revisited without rerunning agents.
- Add a history search page focused on `ticker + date` lookup.
- Add a history detail page that renders a prior run in read-only form.
- Reuse the existing single-file FastAPI delivery model in `server/main.py`.

## Non-goals
- No WebSocket or SSE transport in this iteration.
- No multi-user auth or per-user history partitioning.
- No database migration in this iteration.
- No "load old result back into main console" flow in this iteration.

## User-approved decisions
- Save both summary data and full payloads.
- Primary retrieval flow is `ticker + date` query.
- Opening a prior run should go to a separate read-only history detail page.
- Proceed without further consultation once the design was accepted.

## Architecture
The implementation remains centered in `server/main.py`.

### Realtime progress path
- Keep the existing polling endpoints:
  - `POST /run/start`
  - `GET /run/status/{task_id}`
- Expand `_run_with_trace(...)` so each graph event can update the in-memory job entry in `RUN_JOBS`.
- Promote `_update_job_progress(...)` from a test-driven placeholder into the canonical backend progress updater.
- Maintain a fixed stage model:
  - `symbol_validation`
  - `market_intake`
  - `research_debate`
  - `risk_review`
  - `portfolio_decision`
- Map node names from `ta.graph.stream(..., stream_mode="updates")` into those stage IDs.
- Update the current job snapshot after each relevant event with:
  - `status`
  - `run_meta.current_stage`
  - `run_meta.completed_stage_count`
  - `run_meta.trace_steps`
  - stage summaries/statuses
  - `updated_at`

### Run history persistence path
Persist each run to local files under:
- `data/run_history/`

Use a two-layer structure.

#### 1. Full payload files
Store one JSON file per run containing the full response payload needed for later inspection, including:
- `request`
- `symbol`
- `symbol_sources`
- `market_context`
- `config_used`
- `run_meta`
- `decision_summary`
- `stages`
- `workflow`
- `dataflows`
- `node_outputs`
- `trace`
- `final_state`
- `error`
- top-level run status and identifiers

#### 2. Lightweight index
Maintain a lightweight index file for fast lookup without reading every full payload. Each index entry stores:
- `history_id`
- `task_id` when available
- `ticker`
- `normalized_symbol`
- `analysis_date`
- `created_at`
- `status`
- `decision`
- short summary text
- relative payload file path

The system must keep multiple runs for the same `ticker + date` and sort them by `created_at` descending. No destructive overwrite is allowed.

## Backend design

### New/expanded helpers
Add or expand helpers in `server/main.py` to cover these responsibilities.

#### Progress helpers
- `_stage_from_node(node_name: str) -> str`
  - converts graph node names into one of the five fixed stage IDs
- `_update_job_progress(...)`
  - updates the in-memory `RUN_JOBS[task_id]` entry with stage statuses, summaries, trace count, and timestamp
- `_run_with_trace(...)`
  - accepts optional progress callback context so it can report stage changes while streaming graph events

#### History helpers
- `_history_dir() -> Path`
  - returns `data/run_history` and ensures it exists
- `_history_index_path() -> Path`
  - returns the index file path
- `_history_payload_path(history_id: str) -> Path`
  - returns the payload JSON file path
- `_history_summary_from_payload(payload: Dict[str, Any]) -> str`
  - extracts a short, user-facing summary for search results
- `_persist_run_history(payload: Dict[str, Any], task_id: Optional[str]) -> Dict[str, Any]`
  - writes the full payload file and appends an index entry
- `_read_history_index() -> List[Dict[str, Any]]`
  - safely reads index contents; malformed entries are skipped rather than crashing the app
- `_search_history(ticker: str, date: str) -> List[Dict[str, Any]]`
  - filters the index by normalized ticker and requested analysis date
- `_load_history_payload(history_id: str) -> Dict[str, Any]`
  - loads one stored payload or raises 404 if missing

### Run lifecycle changes
- `run_start(...)` continues to seed the job and launch the background thread.
- `_run_analysis_job(...)` becomes responsible for:
  - marking the job as running
  - receiving progressive updates from `_run_with_trace(...)`
  - writing final success payloads to history
  - writing simplified failed payloads to history as `status=failed`
  - storing `history_id` on the live job entry once persistence completes
- Synchronous `POST /run` should also persist history so the old endpoint and the async endpoint behave consistently.

## API design

### Existing endpoints retained
- `POST /run/start`
- `GET /run/status/{task_id}`
- `POST /run`

### New endpoints
- `GET /history`
  - serves the history search page HTML
- `GET /history/search?ticker=...&date=...`
  - returns lightweight search results
- `GET /history/{history_id}`
  - serves the history detail page HTML
- `GET /history/{history_id}/payload`
  - returns the stored full payload JSON for the history detail page

### Search response shape
Each search result should include only the fields needed by the list UI:
- `history_id`
- `ticker`
- `normalized_symbol`
- `analysis_date`
- `created_at`
- `status`
- `decision`
- `summary`
- `detail_url`

### Detail payload shape
The detail payload should match the stored historical run payload closely enough that the detail page can reuse existing rendering logic with minimal branching.

## Frontend design

### Main console changes
In `INDEX_HTML`:
- add a clear `历史记录` entry near the main navigation/actions
- keep the current polling loop, but let progress rendering react to real intermediate stage updates rather than only the initial seed and final payload
- keep the existing structured result rendering functions as the basis for both live and historical displays

### History search page
Add a new single-file HTML page rendered from `server/main.py` with:
- a back link to the main console
- a query form containing:
  - ticker input
  - date input
  - search button
- a result list region that shows:
  - ticker / normalized symbol
  - company name when available
  - analysis date
  - created time
  - BUY / HOLD / SELL / FAILED status badge
  - one-line summary
  - `查看详情` link
- an explicit empty state for no matches

### History detail page
Add a new single-file HTML page rendered from `server/main.py` with:
- a back link to history search
- a visible `历史记录` badge or banner to distinguish it from live runs
- read-only sections that mirror the main console’s result architecture:
  - symbol summary
  - decision summary
  - stages/progress
  - analyst outputs
  - trace
  - raw payload
- a note that the page is a stored snapshot and does not trigger a new run

## Error handling
- If the history directory does not exist, create it automatically.
- If the history index file is missing, treat it as an empty index.
- If the index contains malformed entries, skip the bad rows and continue serving valid ones.
- If `history_id` does not exist, return 404.
- If a search has no matches, return an empty result list rather than 500.
- If a stored payload is partially missing optional fields, the detail UI should degrade gracefully and still show whatever data is present.

## Testing strategy
Add test coverage for both the backend behavior and the rendered frontend wiring.

### Realtime progress tests
- verify graph-event-driven progress updates advance stages beyond the initial seed
- verify `/run/status/{task_id}` can expose an intermediate stage snapshot before completion
- verify final completion payloads still preserve the enriched response structure

### History persistence tests
- verify a successful run is persisted to history
- verify a failed run is also persisted with `status=failed`
- verify `GET /history/search` returns matches for `ticker + date`
- verify `GET /history/{history_id}/payload` returns the stored payload
- verify history search ordering is newest-first when multiple runs share the same ticker/date

### Frontend tests
- verify the main page contains a history entry point
- verify the history page contains ticker/date search controls
- verify the history detail page fetches its payload endpoint

## File impact
Primary file:
- `server/main.py`

Tests to add/extend:
- `tests/test_run_progress_state_updates.py`
- new history API tests
- new history frontend tests

Project notes:
- append the shipped behavior to `CHANGE.md`
- do not introduce a database or unrelated refactors in this iteration

## Rollout order
1. finish true graph-driven stage updates
2. add history persistence helpers and local storage format
3. add search/detail APIs
4. add history search/detail pages
5. wire the main page history entry point
6. run regression tests for progress and history together
