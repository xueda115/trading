# AkShare-Enhanced A-Share Research Design

**Date:** 2026-04-12
**Status:** Approved design
**Scope:** TradingAgents main workflow enhancement + stock detail secondary page

---

## 1. Goal

Add AkShare as an A-share enhancement layer on top of the existing Yahoo-driven TradingAgents workflow.

This design must satisfy four constraints:

1. Yahoo remains the **primary** data source for the main research workflow.
2. AkShare is used as an **A-share enhancement and cross-verification source**, not as a replacement for Yahoo.
3. AkShare-derived signals must meaningfully influence holding decisions through the existing agent workflow.
4. Richer stock basic information, capital-flow, and institution-related data must be available on a dedicated secondary page at `/stock/{ticker}`.

---

## 2. Product decision summary

### 2.1 Main workflow
- Keep `/run` as the main research entrypoint.
- Keep Yahoo as the default quote/fundamental source for cross-market compatibility.
- When the symbol is identified as a China A-share, enrich the workflow with AkShare data.
- Do **not** introduce a new analyst in the first version.
- Instead:
  - enhance `Market Analyst` with AkShare market-structure and capital-flow data
  - enhance `Fundamentals Analyst` with AkShare company, ownership, and institution-related data

### 2.2 Stock detail page
- Add a dedicated route page: `/stock/{ticker}`
- Add a structured backend profile API for this page.
- Use the page as a deep-inspection workspace for:
  - profile basics
  - quote cross-checking
  - board/concept context
  - capital-flow signals
  - block-trade signals
  - ownership / institution summaries

### 2.3 Change-management decision
- `CHANGE.md` remains the running log for **implemented** changes.
- This spec is the formal design document for the upcoming modification.
- After implementation, append the completed AkShare work to `CHANGE.md`.

---

## 3. Why this architecture

The current TradingAgents graph is structured as:

1. analyst layer
   - Market Analyst
   - Social Analyst
   - News Analyst
   - Fundamentals Analyst
2. synthesis / debate layer
   - Bull Researcher
   - Bear Researcher
   - Research Manager
   - Trader
3. risk / final decision layer
   - Aggressive / Neutral / Conservative debate
   - Portfolio Manager

This means the most natural place to integrate AkShare is the **analyst layer**, because all downstream roles consume those reports rather than fetching raw market data directly.

Adding a brand-new AkShare-specific analyst immediately would increase graph complexity, selected-analyst configuration, tool registration, and UI/reporting overhead before the new evidence model has stabilized.

Therefore, the first implementation should strengthen the existing analysts rather than expand the graph.

---

## 4. Source responsibilities

### 4.1 Yahoo responsibilities
Yahoo remains responsible for:
- primary quote snapshot
- cross-market symbol coverage
- primary company metadata
- primary main-workflow baseline data
- existing research flow compatibility

Yahoo is still the main source used to start and sustain `/run`.

### 4.2 AkShare responsibilities
AkShare is responsible for A-share-only enhancement where available, including:
- board / concept / industry context
- capital-flow data
- block-trade and special-transaction summaries
- institution / ownership / shareholder-related information
- field-level reconciliation against Yahoo data

### 4.3 Source precedence rules
- For `/run`, Yahoo remains the primary source.
- AkShare augments but does not replace Yahoo in the first version.
- For `/stock/{ticker}`, both sources may be shown together, with source attribution and reconciliation.
- If AkShare is unavailable but Yahoo is available, the main workflow still runs.
- If Yahoo is unavailable, AkShare data may still be shown on the profile page, but Yahoo failure remains a main-workflow warning.

---

## 5. Agent integration design

### 5.1 Market Analyst enhancement
**File:** `vendor/TradingAgents/tradingagents/agents/analysts/market_analyst.py`

Current role:
- stock data
- technical indicators
- trend / momentum / volatility interpretation

Enhanced role:
- keep all existing Yahoo/technical analysis behavior
- when ticker is an A-share, also gather AkShare-derived market-structure evidence

AkShare-enhanced evidence categories for Market Analyst:
- board / sector / concept classification
- stock-level capital flow
- board-level capital flow
- block-trade summaries
- abnormal-trading or hot-money style signals if stable endpoints are available
- Yahoo vs AkShare quote comparison summary

Required output sections in `market_report`:
1. Price and trend
2. Technical signals
3. Board / sector context
4. Capital-flow signals
5. Block-trade / special-trading signals
6. Source reconciliation
7. Trading implications

This turns `market_report` into a combined **technical + market-structure** report.

### 5.2 Fundamentals Analyst enhancement
**File:** `vendor/TradingAgents/tradingagents/agents/analysts/fundamentals_analyst.py`

Current role:
- company fundamentals
- balance sheet
- cashflow
- income statement

Enhanced role:
- keep Yahoo fundamental analysis as the baseline
- when ticker is an A-share, also gather AkShare company and ownership context

AkShare-enhanced evidence categories for Fundamentals Analyst:
- company profile supplements
- industry / concept labels
- shareholder / ownership summaries
- institution-related summaries
- other stable company-structure signals available from AkShare

Required output sections in `fundamentals_report`:
1. Company overview
2. Financial health
3. Ownership / institutional structure
4. Industry / concept positioning
5. Source reconciliation
6. Fundamental implications

This turns `fundamentals_report` into a combined **financial + company-structure** report.

### 5.3 Unchanged agents in v1
The following roles should remain structurally unchanged:
- News Analyst
- Social Analyst
- Bull Researcher
- Bear Researcher
- Research Manager
- Trader
- risk debate roles
- Portfolio Manager

They will naturally consume richer `market_report` and `fundamentals_report` without graph redesign.

### 5.4 Explicit non-goal for v1
Do **not** add a dedicated `Flow Analyst` / `Capital Flow Analyst` in the first implementation.

That split can be reconsidered later if:
- the `Market Analyst` prompt becomes too large
- A-share flow signals deserve separate opt-in selection
- the evidence model stabilizes enough to justify a dedicated node

---

## 6. Backend API design

### 6.1 Existing `/run` endpoint
Keep `/run` as the main entrypoint.

Enhance its response with structured source metadata so the frontend does not need to infer provenance from free text.

New response blocks to add:

#### `symbol_sources`
Example:

```json
{
  "primary_quote_source": "yahoo",
  "a_share_enhanced": true,
  "akshare_used": true,
  "quote_crosscheck": {
    "yahoo_price": 29.8,
    "akshare_price": 29.79,
    "difference": 0.01,
    "difference_percent": 0.03,
    "status": "matched"
  }
}
```

#### `market_context`
Example:

```json
{
  "market_type": "CN_A",
  "exchange": "SSE",
  "board": "上海主板",
  "industry": "化学制药",
  "concepts": ["创新药", "仿制药"]
}
```

#### Optional analyst-consumable structured blocks
If implementation needs cleaner internal handoff, add:
- `akshare_market_signals`
- `akshare_fundamental_signals`

These should be pre-shaped summaries rather than raw endpoint dumps.

### 6.2 New stock profile API
Add a dedicated backend endpoint for the stock detail page.

**Recommended endpoint:** `POST /stock/profile`

Request:

```json
{
  "ticker": "600356.SH"
}
```

Response shape:

```json
{
  "ticker": "600356.SH",
  "normalized_symbol": "600356.SS",
  "market_type": "CN_A",
  "basic_profile": {},
  "quote_snapshot": {},
  "source_reconciliation": {},
  "board_context": {},
  "capital_flow": {},
  "block_trades": {},
  "ownership_profile": {},
  "institutional_profile": {},
  "risk_flags": [],
  "error": ""
}
```

#### Response block responsibilities
- `basic_profile`: company basics, exchange, industry, sector, board, currency, company intro
- `quote_snapshot`: primary Yahoo quote + AkShare comparison fields
- `source_reconciliation`: field-level source and mismatch summary
- `board_context`: industry / board / concept positioning
- `capital_flow`: stock and board flow summaries
- `block_trades`: recent large-transaction summaries
- `ownership_profile`: shareholder / holder structure summaries
- `institutional_profile`: institution-related summaries
- `risk_flags`: warnings about data quality, coverage gaps, or large discrepancies
- `error`: terminal fetch error when the request cannot be served

---

## 7. Stock detail page design

### 7.1 Route
Add a dedicated route page:
- `GET /stock/{ticker}`

This route serves a focused stock-inspection page separate from the main research workbench.

### 7.2 Page goals
The page is not a replacement for `/run`.
It is a structured evidence page for users who want to inspect the stock deeply before or after a research run.

### 7.3 Page sections

#### Header
Show:
- ticker
- Chinese / English name
- exchange / market / board
- current price
- percent change
- source status (Yahoo primary, AkShare enhancement on/off)

#### Overview
Show:
- company summary
- industry / board / concept tags
- normalized symbol info
- market identification hints

#### Source Reconciliation
Show:
- Yahoo quote
- AkShare quote
- absolute and percent difference
- match / mismatch status
- per-field attribution when useful

#### Capital Flow
Show:
- stock-level net flow summary
- recent directional trend
- board/sector flow context
- whether flow agrees or conflicts with price behavior

#### Block Trades / Special Signals
Show:
- recent block-trade summary
- any abnormal-trading summary available from stable endpoints
- short interpretation of whether signals are supportive, neutral, or cautionary

#### Ownership / Institution
Show:
- ownership structure summary
- institution participation summary
- major caveats if data freshness or coverage is weak

#### Research Impact
Show:
- how these signals would influence holding judgment
- whether evidence is bullish, bearish, or mixed
- how the main workflow consumes these signals through Market Analyst and Fundamentals Analyst

---

## 8. Data flow design

### 8.1 Main workflow
1. user submits ticker
2. system normalizes and classifies market
3. Yahoo baseline data is fetched
4. if ticker is A-share, AkShare enhancement fetches run
5. backend shapes structured source and signal blocks
6. Market Analyst consumes market/flow evidence
7. Fundamentals Analyst consumes profile/institution evidence
8. downstream agents consume the resulting reports

### 8.2 Detail workflow
1. user opens `/stock/{ticker}`
2. backend normalizes ticker and identifies market type
3. Yahoo baseline profile / quote fetch runs
4. if eligible, AkShare profile / flow / board / ownership fetches run
5. backend reconciles fields and shapes response
6. frontend renders source-attributed evidence sections

---

## 9. Error handling and fallback rules

The UI and backend should explicitly model four states:

### 9.1 Yahoo success + AkShare success
- render both sources
- enable reconciliation blocks
- mark enhancement active

### 9.2 Yahoo success + AkShare failure
- main workflow still runs normally
- profile page still renders Yahoo-backed sections
- show warning such as `AkShare enhancement unavailable`
- no silent drop of enhancement sections; instead render them as unavailable with reason when possible

### 9.3 Yahoo failure + AkShare success
- stock detail page may still show AkShare-backed content
- main workflow should still warn that the primary source failed
- do not silently treat AkShare as a full replacement for `/run`

### 9.4 Yahoo failure + AkShare failure
- return explicit validation/profile error
- show normalized symbol and recommended format if available
- keep error surfaces user-readable

---

## 10. Implementation boundaries

### 10.1 In scope for first implementation
- A-share market detection and eligibility checks for AkShare enhancement
- Yahoo/AkShare responsibility separation
- structured source metadata in `/run`
- enhanced Market Analyst and Fundamentals Analyst inputs/prompts/tools
- `POST /stock/profile`
- `GET /stock/{ticker}` page
- quote and basic info cross-verification
- change log update after implementation
- tests for normalization, shaping, fallback behavior, and response structure

### 10.2 Out of scope for first implementation
- dedicated new analyst node for capital flow
- graph restructuring for extra analyst categories
- turning AkShare into the main workflow primary source
- large historical analytics dashboards
- speculative support for non-A-share AkShare use cases unless required by current endpoints

---

## 11. File-level impact

Primary implementation is expected in:
- `server/main.py`
  - new route/page/API and response shaping for stock profile and source metadata
- `vendor/TradingAgents/tradingagents/agents/analysts/market_analyst.py`
  - AkShare market-signal tool usage and prompt updates
- `vendor/TradingAgents/tradingagents/agents/analysts/fundamentals_analyst.py`
  - AkShare profile/institution tool usage and prompt updates
- `vendor/TradingAgents/tradingagents/agents/utils/agent_utils.py`
  - export new AkShare-related tools
- `vendor/TradingAgents/tradingagents/graph/trading_graph.py`
  - register tool nodes / tool availability updates
- `CHANGE.md`
  - append implementation results after code is done

If the AkShare tool wrappers grow beyond a few focused helpers, they should be placed in dedicated utility files under the TradingAgents utils area rather than bloating one existing file.

---

## 12. Testing strategy

### 12.1 Backend shaping tests
Add behavior checks for:
- A-share detection
- Yahoo-only success
- Yahoo+AkShare success
- Yahoo success + AkShare failure
- profile response schema shape
- reconciliation status logic

### 12.2 Analyst integration checks
Verify:
- A-share inputs expose AkShare-enhanced evidence to Market Analyst and Fundamentals Analyst
- non-A-share inputs do not incorrectly invoke A-share-only logic
- downstream reports still complete normally

### 12.3 UI checks
Verify:
- `/stock/{ticker}` renders all major sections
- unavailable sections show explicit state
- mismatch / warning states are understandable
- main workbench still runs when AkShare enhancement is unavailable

### 12.4 User-facing verification targets
At minimum test with representative symbols such as:
- Shanghai main board
- Shenzhen main board
- ChiNext
- STAR Market
- non-A-share symbol to confirm no accidental enhancement path

---

## 13. Future extension point

If the first version proves that capital-flow and special-trading evidence are high-value and stable, a later phase may introduce a dedicated analyst such as `flow` or `capital_flow`.

That later split is justified only when the evidence model is mature enough that it deserves:
- independent analyst selection
- independent prompt budget
- independent report surface

Until then, the simpler and safer design is to enrich the two existing analysts.

---

## 14. Modification document summary

This design implies the following modification package:

1. **Main workflow enhancement**
   - keep Yahoo as primary source
   - inject AkShare A-share enhancement into analyst layer

2. **Agent enhancement**
   - expand Market Analyst with flow/board/block-trade evidence
   - expand Fundamentals Analyst with profile/ownership/institution evidence

3. **Profile experience**
   - add `/stock/{ticker}` page
   - add `POST /stock/profile` API
   - add structured source reconciliation blocks

4. **Robust degradation**
   - main workflow remains available when AkShare is unavailable
   - errors and unavailable sections remain explicit

5. **Documentation**
   - record implementation in `CHANGE.md` after code lands

This section serves as the requested modification-document summary for the approved design.
