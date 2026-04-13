# AkShare-Enhanced A-Share Research Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Add AkShare-backed A-share enhancement to the TradingAgents workflow, expose a dedicated `/stock/{ticker}` detail page, and keep Yahoo as the primary cross-market source for the main research flow.

**Architecture:** Keep the current system shape: `server/main.py` remains the single-file FastAPI/UI surface, while the TradingAgents vendor package remains the analyst/tool layer. Add A-share detection, profile shaping, and stock-detail UI in `server/main.py`; add AkShare tool wrappers and wire them only into `Market Analyst` and `Fundamentals Analyst`; enrich `/run` with structured source metadata instead of introducing a new analyst node.

**Tech Stack:** FastAPI, Pydantic, inline HTML/CSS/JavaScript in `server/main.py`, yfinance, AkShare, LangChain tool decorators, TradingAgents vendor routing, Python standard library, `py_compile`, one-off Python assertions via project `.venv`

---

## File structure

- Modify: `server/main.py`
  - add A-share market classification helpers if needed by profile flow
  - add AkShare/Yahoo reconciliation helpers
  - extend `RunResponse` shaping with `symbol_sources` and `market_context`
  - add stock profile request/response models
  - add `POST /stock/profile`
  - add `GET /stock/{ticker}` route and inline stock-detail page markup/script
- Modify: `vendor/TradingAgents/tradingagents/agents/utils/agent_utils.py`
  - export new AkShare tool wrappers
- Create: `vendor/TradingAgents/tradingagents/agents/utils/akshare_data_tools.py`
  - focused AkShare tool wrappers for board context, capital flow, block trades, and institution/profile data
- Modify: `vendor/TradingAgents/tradingagents/agents/analysts/market_analyst.py`
  - add AkShare market-signal tools and prompt instructions
- Modify: `vendor/TradingAgents/tradingagents/agents/analysts/fundamentals_analyst.py`
  - add AkShare profile/ownership/institution tools and prompt instructions
- Modify: `vendor/TradingAgents/tradingagents/graph/trading_graph.py`
  - register AkShare tools on `market` and `fundamentals` tool nodes
- Update: `CHANGE.md`
  - append implemented behavior after code is complete

---

### Task 1: Add AkShare tool wrappers for A-share market and profile signals

**Files:**
- Create: `vendor/TradingAgents/tradingagents/agents/utils/akshare_data_tools.py`
- Modify: `vendor/TradingAgents/tradingagents/agents/utils/agent_utils.py:1-20`
- Test: one-off Python assertions via `"/home/cow/code/tradingagents-server/.venv/bin/python" - <<'PY' ... PY`

- [ ] **Step 1: Write the failing test**

```bash
"/home/cow/code/tradingagents-server/.venv/bin/python" - <<'PY'
from tradingagents.agents.utils.agent_utils import (
    get_akshare_board_context,
    get_akshare_capital_flow,
    get_akshare_block_trades,
    get_akshare_institutional_profile,
)

print(get_akshare_board_context.name)
print(get_akshare_capital_flow.name)
print(get_akshare_block_trades.name)
print(get_akshare_institutional_profile.name)
PY
```

- [ ] **Step 2: Run test to verify it fails**

Run:

```bash
"/home/cow/code/tradingagents-server/.venv/bin/python" - <<'PY'
from tradingagents.agents.utils.agent_utils import get_akshare_board_context
PY
```

Expected: FAIL with `ImportError` because the AkShare tool wrappers do not exist yet.

- [ ] **Step 3: Write minimal implementation**

Create `vendor/TradingAgents/tradingagents/agents/utils/akshare_data_tools.py` with focused wrappers that preserve clear responsibilities:

```python
from langchain_core.tools import tool
from typing import Annotated
from tradingagents.dataflows.interface import route_to_vendor


@tool
def get_akshare_board_context(
    ticker: Annotated[str, "A-share ticker symbol"],
) -> str:
    """Retrieve board / concept / industry context for an A-share ticker."""
    return route_to_vendor("get_akshare_board_context", ticker)


@tool
def get_akshare_capital_flow(
    ticker: Annotated[str, "A-share ticker symbol"],
    lookback_days: Annotated[int, "Number of recent trading days"] = 5,
) -> str:
    """Retrieve recent stock and board capital-flow summaries for an A-share ticker."""
    return route_to_vendor("get_akshare_capital_flow", ticker, lookback_days)


@tool
def get_akshare_block_trades(
    ticker: Annotated[str, "A-share ticker symbol"],
    lookback_days: Annotated[int, "Number of recent trading days"] = 30,
) -> str:
    """Retrieve recent block-trade style summaries for an A-share ticker."""
    return route_to_vendor("get_akshare_block_trades", ticker, lookback_days)


@tool
def get_akshare_institutional_profile(
    ticker: Annotated[str, "A-share ticker symbol"],
) -> str:
    """Retrieve institution / ownership / company profile supplements for an A-share ticker."""
    return route_to_vendor("get_akshare_institutional_profile", ticker)
```

Then update `vendor/TradingAgents/tradingagents/agents/utils/agent_utils.py` to export them:

```python
from tradingagents.agents.utils.akshare_data_tools import (
    get_akshare_board_context,
    get_akshare_capital_flow,
    get_akshare_block_trades,
    get_akshare_institutional_profile,
)
```

- [ ] **Step 4: Run test to verify it passes**

Run:

```bash
"/home/cow/code/tradingagents-server/.venv/bin/python" - <<'PY'
from tradingagents.agents.utils.agent_utils import (
    get_akshare_board_context,
    get_akshare_capital_flow,
    get_akshare_block_trades,
    get_akshare_institutional_profile,
)

assert get_akshare_board_context.name == "get_akshare_board_context"
assert get_akshare_capital_flow.name == "get_akshare_capital_flow"
assert get_akshare_block_trades.name == "get_akshare_block_trades"
assert get_akshare_institutional_profile.name == "get_akshare_institutional_profile"
print("PASS")
PY
```

Expected: `PASS`

- [ ] **Step 5: Commit**

```bash
git add vendor/TradingAgents/tradingagents/agents/utils/akshare_data_tools.py vendor/TradingAgents/tradingagents/agents/utils/agent_utils.py
git commit -m "feat: add akshare tool wrappers for a-share signals"
```

---

### Task 2: Wire AkShare tools into Market Analyst and Fundamentals Analyst

**Files:**
- Modify: `vendor/TradingAgents/tradingagents/agents/analysts/market_analyst.py:1-88`
- Modify: `vendor/TradingAgents/tradingagents/agents/analysts/fundamentals_analyst.py:1-69`
- Modify: `vendor/TradingAgents/tradingagents/graph/trading_graph.py:24-34`
- Modify: `vendor/TradingAgents/tradingagents/graph/trading_graph.py:158-192`
- Test: one-off Python assertions via `"/home/cow/code/tradingagents-server/.venv/bin/python" - <<'PY' ... PY`

- [ ] **Step 1: Write the failing test**

```bash
"/home/cow/code/tradingagents-server/.venv/bin/python" - <<'PY'
from tradingagents.graph.trading_graph import TradingAgentsGraph

graph = TradingAgentsGraph(selected_analysts=["market", "fundamentals"], debug=False)
market_tools = [tool.name for tool in graph.tool_nodes["market"].tools_by_name.values()]
fundamental_tools = [tool.name for tool in graph.tool_nodes["fundamentals"].tools_by_name.values()]

assert "get_akshare_capital_flow" in market_tools
assert "get_akshare_board_context" in market_tools
assert "get_akshare_block_trades" in market_tools
assert "get_akshare_institutional_profile" in fundamental_tools
print("PASS")
PY
```

- [ ] **Step 2: Run test to verify it fails**

Run the same command.

Expected: FAIL because the graph does not yet register the new AkShare tools.

- [ ] **Step 3: Write minimal implementation**

Update `market_analyst.py` imports and tools list:

```python
from tradingagents.agents.utils.agent_utils import (
    build_instrument_context,
    get_indicators,
    get_language_instruction,
    get_stock_data,
    get_akshare_board_context,
    get_akshare_capital_flow,
    get_akshare_block_trades,
)
```

```python
tools = [
    get_stock_data,
    get_indicators,
    get_akshare_board_context,
    get_akshare_capital_flow,
    get_akshare_block_trades,
]
```

Add to the market analyst prompt guidance:

```python
" When the instrument is a China A-share, supplement technical analysis with AkShare-derived board context, capital-flow evidence, and block-trade signals. Treat Yahoo as the primary source, and explicitly note whether AkShare confirms or conflicts with the Yahoo-based price/trend picture. Organize the report with sections for Price and trend, Technical signals, Board / sector context, Capital-flow signals, Block-trade / special-trading signals, Source reconciliation, and Trading implications."
```

Update `fundamentals_analyst.py` imports and tools list:

```python
from tradingagents.agents.utils.agent_utils import (
    build_instrument_context,
    get_balance_sheet,
    get_cashflow,
    get_fundamentals,
    get_income_statement,
    get_insider_transactions,
    get_language_instruction,
    get_akshare_institutional_profile,
    get_akshare_board_context,
)
```

```python
tools = [
    get_fundamentals,
    get_balance_sheet,
    get_cashflow,
    get_income_statement,
    get_akshare_institutional_profile,
    get_akshare_board_context,
]
```

Add to the fundamentals analyst prompt guidance:

```python
" When the instrument is a China A-share, supplement Yahoo fundamentals with AkShare company-profile, ownership, institution, and industry/concept evidence. Treat Yahoo as the baseline source and use AkShare as an enhancement and reconciliation layer. Organize the report with sections for Company overview, Financial health, Ownership / institutional structure, Industry / concept positioning, Source reconciliation, and Fundamental implications."
```

Update `trading_graph.py` imports:

```python
from tradingagents.agents.utils.agent_utils import (
    get_stock_data,
    get_indicators,
    get_fundamentals,
    get_balance_sheet,
    get_cashflow,
    get_income_statement,
    get_news,
    get_insider_transactions,
    get_global_news,
    get_akshare_board_context,
    get_akshare_capital_flow,
    get_akshare_block_trades,
    get_akshare_institutional_profile,
)
```

Update `_create_tool_nodes()`:

```python
"market": ToolNode(
    [
        get_stock_data,
        get_indicators,
        get_akshare_board_context,
        get_akshare_capital_flow,
        get_akshare_block_trades,
    ]
),
```

```python
"fundamentals": ToolNode(
    [
        get_fundamentals,
        get_balance_sheet,
        get_cashflow,
        get_income_statement,
        get_akshare_board_context,
        get_akshare_institutional_profile,
    ]
),
```

- [ ] **Step 4: Run test to verify it passes**

Run:

```bash
"/home/cow/code/tradingagents-server/.venv/bin/python" - <<'PY'
from tradingagents.graph.trading_graph import TradingAgentsGraph

graph = TradingAgentsGraph(selected_analysts=["market", "fundamentals"], debug=False)
market_tools = set(graph.tool_nodes["market"].tools_by_name.keys())
fundamental_tools = set(graph.tool_nodes["fundamentals"].tools_by_name.keys())

assert {"get_akshare_board_context", "get_akshare_capital_flow", "get_akshare_block_trades"}.issubset(market_tools)
assert {"get_akshare_board_context", "get_akshare_institutional_profile"}.issubset(fundamental_tools)
print("PASS")
PY
```

Expected: `PASS`

- [ ] **Step 5: Commit**

```bash
git add vendor/TradingAgents/tradingagents/agents/analysts/market_analyst.py vendor/TradingAgents/tradingagents/agents/analysts/fundamentals_analyst.py vendor/TradingAgents/tradingagents/graph/trading_graph.py
git commit -m "feat: wire akshare signals into analyst toolchains"
```

---

### Task 3: Add backend A-share profile shaping and source reconciliation helpers

**Files:**
- Modify: `server/main.py:1783-2082`
- Test: one-off Python assertions via `"/home/cow/code/tradingagents-server/.venv/bin/python" - <<'PY' ... PY`

- [ ] **Step 1: Write the failing test**

```bash
"/home/cow/code/tradingagents-server/.venv/bin/python" - <<'PY'
from server.main import _quote_crosscheck_payload, _market_context_payload

crosscheck = _quote_crosscheck_payload(
    yahoo_price=29.8,
    akshare_price=29.79,
    tolerance_percent=0.5,
)
market = _market_context_payload(
    ticker="600356.SH",
    yahoo_info={"industry": "化学制药", "exchange": "SHH"},
    akshare_board={"board": "上海主板", "concepts": ["创新药"]},
)

assert crosscheck["status"] == "matched"
assert market["market_type"] == "CN_A"
assert market["board"] == "上海主板"
print("PASS")
PY
```

- [ ] **Step 2: Run test to verify it fails**

Run the same command.

Expected: FAIL with `ImportError` because the helper functions do not exist yet.

- [ ] **Step 3: Write minimal implementation**

Add helpers near the existing symbol validation helpers in `server/main.py`:

```python
def _is_a_share_ticker(ticker: str) -> bool:
    code, _ = _ticker_code_and_suffix(ticker)
    return bool(code) and bool(_market_hint_for_ticker(ticker).get("suggested_symbol"))


def _quote_crosscheck_payload(
    yahoo_price: Optional[float],
    akshare_price: Optional[float],
    tolerance_percent: float = 0.5,
) -> Dict[str, Any]:
    difference = None
    difference_percent = None
    status = "unavailable"

    if yahoo_price is not None and akshare_price is not None:
        difference = round(abs(yahoo_price - akshare_price), 4)
        if yahoo_price not in (None, 0):
            difference_percent = round((difference / yahoo_price) * 100, 4)
        status = "matched" if (difference_percent is not None and difference_percent <= tolerance_percent) else "mismatch"

    return {
        "yahoo_price": yahoo_price,
        "akshare_price": akshare_price,
        "difference": difference,
        "difference_percent": difference_percent,
        "status": status,
    }


def _market_context_payload(
    ticker: str,
    yahoo_info: Dict[str, Any],
    akshare_board: Dict[str, Any],
) -> Dict[str, Any]:
    hint = _market_hint_for_ticker(ticker)
    return {
        "market_type": "CN_A" if _is_a_share_ticker(ticker) else "GLOBAL",
        "exchange": str(yahoo_info.get("exchange") or hint.get("exchange_label") or ""),
        "board": str(akshare_board.get("board") or hint.get("market_label") or ""),
        "industry": str(akshare_board.get("industry") or yahoo_info.get("industry") or ""),
        "concepts": akshare_board.get("concepts") or [],
    }
```

Also add a small AkShare-safe wrapper for backend shaping so later tasks can reuse it:

```python
def _safe_akshare_vendor(name: str, *args: Any) -> Any:
    try:
        from tradingagents.dataflows.interface import route_to_vendor
        return route_to_vendor(name, *args)
    except Exception:
        return None
```

- [ ] **Step 4: Run test to verify it passes**

Run:

```bash
"/home/cow/code/tradingagents-server/.venv/bin/python" - <<'PY'
from server.main import _quote_crosscheck_payload, _market_context_payload

crosscheck = _quote_crosscheck_payload(29.8, 29.79, tolerance_percent=0.5)
market = _market_context_payload(
    ticker="600356.SH",
    yahoo_info={"industry": "化学制药", "exchange": "SHH"},
    akshare_board={"board": "上海主板", "concepts": ["创新药"]},
)

assert crosscheck["status"] == "matched"
assert crosscheck["difference"] == 0.01
assert market["market_type"] == "CN_A"
assert market["board"] == "上海主板"
assert market["concepts"] == ["创新药"]
print("PASS")
PY
```

Expected: `PASS`

- [ ] **Step 5: Commit**

```bash
git add server/main.py
git commit -m "feat: add backend helpers for akshare source shaping"
```

---

### Task 4: Extend `/run` response with source metadata and A-share enhancement blocks

**Files:**
- Modify: `server/main.py:1742-1755`
- Modify: `server/main.py:2051-2188`
- Modify: `server/main.py` run handler near `@app.post("/run")`
- Test: one-off Python assertions via `"/home/cow/code/tradingagents-server/.venv/bin/python" - <<'PY' ... PY`

- [ ] **Step 1: Write the failing test**

```bash
"/home/cow/code/tradingagents-server/.venv/bin/python" - <<'PY'
from server.main import RunResponse

payload = RunResponse(
    decision="HOLD",
    request={},
    symbol={},
    config_used={},
    run_meta={},
    decision_summary={},
    stages=[],
    workflow=[],
    dataflows=[],
    node_outputs=[],
    trace=[],
    final_state={},
    error={},
    symbol_sources={"primary_quote_source": "yahoo"},
    market_context={"market_type": "CN_A"},
)
print(payload.model_dump())
PY
```

- [ ] **Step 2: Run test to verify it fails**

Run the same command.

Expected: FAIL because `RunResponse` does not yet define `symbol_sources` or `market_context`.

- [ ] **Step 3: Write minimal implementation**

Extend `RunResponse`:

```python
class RunResponse(BaseModel):
    decision: Any
    request: Dict[str, Any]
    symbol: Dict[str, Any]
    config_used: Dict[str, Any]
    run_meta: Dict[str, Any]
    decision_summary: Dict[str, Any]
    stages: List[Dict[str, Any]]
    workflow: List[Dict[str, Any]]
    dataflows: List[Dict[str, Any]]
    node_outputs: List[Dict[str, Any]]
    trace: List[Dict[str, Any]]
    final_state: Dict[str, Any]
    error: Dict[str, Any]
    symbol_sources: Dict[str, Any]
    market_context: Dict[str, Any]
```

Enhance `_dataflows()` to document AkShare-backed flows:

```python
{
    "name": "akshare_market_data",
    "description": "A股板块、资金流与大宗交易增强数据。",
    "default_vendor": "akshare",
    "tools": ["get_akshare_board_context", "get_akshare_capital_flow", "get_akshare_block_trades"],
    "used_by": ["Market Analyst"],
},
{
    "name": "akshare_profile_data",
    "description": "A股公司画像、股东与机构增强信息。",
    "default_vendor": "akshare",
    "tools": ["get_akshare_board_context", "get_akshare_institutional_profile"],
    "used_by": ["Fundamentals Analyst"],
},
```

In the `/run` handler, after symbol validation / final-state shaping, compute and include:

```python
symbol_sources = {
    "primary_quote_source": "yahoo",
    "a_share_enhanced": _is_a_share_ticker(request.ticker),
    "akshare_used": _is_a_share_ticker(request.ticker),
    "quote_crosscheck": _quote_crosscheck_payload(
        yahoo_price=_safe_float(symbol_payload.get("latest_price")),
        akshare_price=_safe_float((akshare_quote or {}).get("latest_price")),
    ),
}

market_context = _market_context_payload(
    ticker=request.ticker,
    yahoo_info=symbol_info,
    akshare_board=akshare_board or {},
)
```

Return them in the response payload.

- [ ] **Step 4: Run test to verify it passes**

Run:

```bash
"/home/cow/code/tradingagents-server/.venv/bin/python" - <<'PY'
from server.main import RunResponse

payload = RunResponse(
    decision="HOLD",
    request={},
    symbol={},
    config_used={},
    run_meta={},
    decision_summary={},
    stages=[],
    workflow=[],
    dataflows=[],
    node_outputs=[],
    trace=[],
    final_state={},
    error={},
    symbol_sources={"primary_quote_source": "yahoo"},
    market_context={"market_type": "CN_A"},
)

assert payload.symbol_sources["primary_quote_source"] == "yahoo"
assert payload.market_context["market_type"] == "CN_A"
print("PASS")
PY
```

Expected: `PASS`

- [ ] **Step 5: Commit**

```bash
git add server/main.py
git commit -m "feat: enrich run responses with source metadata"
```

---

### Task 5: Add stock profile request/response models and backend payload shaping

**Files:**
- Modify: `server/main.py:1715-1755`
- Modify: `server/main.py:1783-2082`
- Test: one-off Python assertions via `"/home/cow/code/tradingagents-server/.venv/bin/python" - <<'PY' ... PY`

- [ ] **Step 1: Write the failing test**

```bash
"/home/cow/code/tradingagents-server/.venv/bin/python" - <<'PY'
from server.main import StockProfileResponse, _stock_profile_payload

payload = _stock_profile_payload(
    ticker="600356.SH",
    normalized_symbol="600356.SS",
    yahoo_symbol={"name_en": "恒瑞医药", "latest_price": 29.8, "currency": "CNY"},
    akshare_board={"board": "上海主板", "concepts": ["创新药"]},
    akshare_flow={"net_inflow": "positive"},
    akshare_block={"summary": "recent block trade observed"},
    akshare_inst={"institutions": "active"},
)

response = StockProfileResponse(**payload)
assert response.market_type == "CN_A"
assert response.board_context["board"] == "上海主板"
print("PASS")
PY
```

- [ ] **Step 2: Run test to verify it fails**

Run the same command.

Expected: FAIL because `StockProfileResponse` and `_stock_profile_payload` do not exist yet.

- [ ] **Step 3: Write minimal implementation**

Add new models near the existing request/response classes:

```python
class StockProfileRequest(BaseModel):
    ticker: str = Field(..., description="Stock ticker, e.g. 600356.SH")


class StockProfileResponse(BaseModel):
    ticker: str
    normalized_symbol: str
    market_type: str
    basic_profile: Dict[str, Any]
    quote_snapshot: Dict[str, Any]
    source_reconciliation: Dict[str, Any]
    board_context: Dict[str, Any]
    capital_flow: Dict[str, Any]
    block_trades: Dict[str, Any]
    ownership_profile: Dict[str, Any]
    institutional_profile: Dict[str, Any]
    risk_flags: List[str]
    error: str
```

Add payload builder:

```python
def _stock_profile_payload(
    ticker: str,
    normalized_symbol: str,
    yahoo_symbol: Dict[str, Any],
    akshare_board: Dict[str, Any],
    akshare_flow: Dict[str, Any],
    akshare_block: Dict[str, Any],
    akshare_inst: Dict[str, Any],
) -> Dict[str, Any]:
    market_context = _market_context_payload(ticker, yahoo_symbol, akshare_board)
    quote_snapshot = {
        "yahoo_latest_price": yahoo_symbol.get("latest_price"),
        "currency": yahoo_symbol.get("currency", ""),
        "price_timestamp": yahoo_symbol.get("price_timestamp", ""),
    }
    source_reconciliation = _quote_crosscheck_payload(
        yahoo_price=_safe_float(yahoo_symbol.get("latest_price")),
        akshare_price=_safe_float(akshare_flow.get("latest_price")),
    )
    return {
        "ticker": _clean_ticker(ticker),
        "normalized_symbol": normalized_symbol,
        "market_type": market_context["market_type"],
        "basic_profile": {
            "name_en": yahoo_symbol.get("name_en", ""),
            "name_zh": yahoo_symbol.get("name_zh", ""),
            "exchange": yahoo_symbol.get("exchange", ""),
            "industry": market_context.get("industry", ""),
            "summary": yahoo_symbol.get("summary", ""),
        },
        "quote_snapshot": quote_snapshot,
        "source_reconciliation": source_reconciliation,
        "board_context": {
            "board": market_context.get("board", ""),
            "concepts": market_context.get("concepts", []),
            "raw": akshare_board,
        },
        "capital_flow": akshare_flow or {},
        "block_trades": akshare_block or {},
        "ownership_profile": akshare_inst.get("ownership_profile", {}) if isinstance(akshare_inst, dict) else {},
        "institutional_profile": akshare_inst or {},
        "risk_flags": [],
        "error": "",
    }
```

- [ ] **Step 4: Run test to verify it passes**

Run:

```bash
"/home/cow/code/tradingagents-server/.venv/bin/python" - <<'PY'
from server.main import StockProfileResponse, _stock_profile_payload

payload = _stock_profile_payload(
    ticker="600356.SH",
    normalized_symbol="600356.SS",
    yahoo_symbol={"name_en": "Hengrui", "latest_price": 29.8, "currency": "CNY", "summary": "drug maker"},
    akshare_board={"board": "上海主板", "concepts": ["创新药"]},
    akshare_flow={"latest_price": 29.79, "net_inflow": "positive"},
    akshare_block={"summary": "recent block trade observed"},
    akshare_inst={"ownership_profile": {"top_holder": "sample"}, "institutions": "active"},
)
response = StockProfileResponse(**payload)
assert response.market_type == "CN_A"
assert response.board_context["board"] == "上海主板"
assert response.source_reconciliation["status"] == "matched"
print("PASS")
PY
```

Expected: `PASS`

- [ ] **Step 5: Commit**

```bash
git add server/main.py
git commit -m "feat: add stock profile response shaping"
```

---

### Task 6: Add `POST /stock/profile` backend endpoint with graceful AkShare degradation

**Files:**
- Modify: `server/main.py` near existing API routes
- Test: one-off Python assertions via `"/home/cow/code/tradingagents-server/.venv/bin/python" - <<'PY' ... PY`

- [ ] **Step 1: Write the failing test**

```bash
"/home/cow/code/tradingagents-server/.venv/bin/python" - <<'PY'
from fastapi.routing import APIRoute
from server.main import app

paths = {(route.path, tuple(route.methods)) for route in app.routes if isinstance(route, APIRoute)}
assert any(path == "/stock/profile" and "POST" in methods for path, methods in paths)
print("PASS")
PY
```

- [ ] **Step 2: Run test to verify it fails**

Run the same command.

Expected: FAIL because `/stock/profile` does not exist yet.

- [ ] **Step 3: Write minimal implementation**

Add the route:

```python
@app.post("/stock/profile", response_model=StockProfileResponse)
def stock_profile(request: StockProfileRequest) -> StockProfileResponse:
    ticker = _clean_ticker(request.ticker)
    normalized_symbol = _normalize_lookup_symbol(ticker)
    yahoo_symbol = _validate_symbol_payload(ticker)

    akshare_board = {}
    akshare_flow = {}
    akshare_block = {}
    akshare_inst = {}
    risk_flags: List[str] = []

    if _is_a_share_ticker(ticker):
        board_result = _safe_akshare_vendor("get_akshare_board_context", ticker)
        flow_result = _safe_akshare_vendor("get_akshare_capital_flow", ticker, 5)
        block_result = _safe_akshare_vendor("get_akshare_block_trades", ticker, 30)
        inst_result = _safe_akshare_vendor("get_akshare_institutional_profile", ticker)

        akshare_board = board_result if isinstance(board_result, dict) else {}
        akshare_flow = flow_result if isinstance(flow_result, dict) else {}
        akshare_block = block_result if isinstance(block_result, dict) else {}
        akshare_inst = inst_result if isinstance(inst_result, dict) else {}

        if not any([akshare_board, akshare_flow, akshare_block, akshare_inst]):
            risk_flags.append("AkShare enhancement unavailable")

    payload = _stock_profile_payload(
        ticker=ticker,
        normalized_symbol=normalized_symbol,
        yahoo_symbol=yahoo_symbol,
        akshare_board=akshare_board,
        akshare_flow=akshare_flow,
        akshare_block=akshare_block,
        akshare_inst=akshare_inst,
    )
    payload["risk_flags"] = risk_flags
    if not yahoo_symbol.get("valid") and not _is_a_share_ticker(ticker):
        payload["error"] = yahoo_symbol.get("error_message", "unable to load stock profile")
    return StockProfileResponse(**payload)
```

- [ ] **Step 4: Run test to verify it passes**

Run:

```bash
"/home/cow/code/tradingagents-server/.venv/bin/python" - <<'PY'
from fastapi.routing import APIRoute
from server.main import app

paths = {(route.path, tuple(route.methods)) for route in app.routes if isinstance(route, APIRoute)}
assert any(path == "/stock/profile" and "POST" in methods for path, methods in paths)
print("PASS")
PY
```

Expected: `PASS`

- [ ] **Step 5: Commit**

```bash
git add server/main.py
git commit -m "feat: add stock profile api endpoint"
```

---

### Task 7: Add `/stock/{ticker}` secondary page in the existing single-file UI

**Files:**
- Modify: `server/main.py:17-1710`
- Modify: `server/main.py` near the root/index routes
- Test: `py_compile` + local browser verification at `http://127.0.0.1:18080/stock/600356.SH`

- [ ] **Step 1: Write the failing test**

Use the running app as the failing test case:
1. Open `http://127.0.0.1:18080/stock/600356.SH`
2. Observe current failure: no dedicated stock detail page is served

- [ ] **Step 2: Run test to verify it fails**

Run:

```bash
"/home/cow/code/tradingagents-server/.venv/bin/python" - <<'PY'
from fastapi.routing import APIRoute
from server.main import app

paths = {(route.path, tuple(route.methods)) for route in app.routes if isinstance(route, APIRoute)}
assert any(path == "/stock/{ticker}" and "GET" in methods for path, methods in paths)
print("PASS")
PY
```

Expected: FAIL because the page route does not exist yet.

- [ ] **Step 3: Write minimal implementation**

Add a dedicated stock-detail HTML template string near `INDEX_HTML`, keeping the same inline-file pattern. Include sections and ids for:

```html
<header class="stock-shell-header">
  <div id="stockTicker"></div>
  <div id="stockName"></div>
  <div id="stockMeta"></div>
</header>
<section id="stockOverview"></section>
<section id="stockReconciliation"></section>
<section id="stockCapitalFlow"></section>
<section id="stockBlockTrades"></section>
<section id="stockOwnership"></section>
<section id="stockResearchImpact"></section>
```

Add a small loader script that fetches `/stock/profile`:

```javascript
async function loadStockProfile(ticker) {
  const res = await fetch("/stock/profile", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ ticker }),
  });
  const data = await res.json();
  renderStockProfile(data);
}
```

Add a route:

```python
@app.get("/stock/{ticker}", response_class=HTMLResponse)
def stock_detail_page(ticker: str) -> HTMLResponse:
    return HTMLResponse(STOCK_DETAIL_HTML.replace("__TICKER__", _clean_ticker(ticker)))
```

- [ ] **Step 4: Run test to verify it passes**

Run:

```bash
"/home/cow/code/tradingagents-server/.venv/bin/python" -m py_compile "/home/cow/code/tradingagents-server/server/main.py"
```

Expected: no output, exit code 0.

Then verify in the browser:
1. Start/restart the local app
2. Open `http://127.0.0.1:18080/stock/600356.SH`
3. Confirm the page renders dedicated sections for overview, reconciliation, capital flow, block trades, ownership, and research impact
4. Confirm the page requests `/stock/profile` and renders explicit unavailable/error states when AkShare data is missing

- [ ] **Step 5: Commit**

```bash
git add server/main.py
git commit -m "feat: add stock detail page for akshare profile view"
```

---

### Task 8: Link the main workbench to the stock detail page and surface source metadata

**Files:**
- Modify: `server/main.py:17-1710`
- Test: local browser verification at `http://127.0.0.1:18080/`

- [ ] **Step 1: Write the failing test**

Use the running app as the failing test case:
1. Open `http://127.0.0.1:18080/`
2. Validate an A-share ticker
3. Observe current failure: no obvious link to a dedicated stock detail page and no clear source-metadata block for Yahoo/AkShare responsibility

- [ ] **Step 2: Run test to verify it fails**

Run:

```bash
python - <<'PY'
from pathlib import Path
text = Path('/home/cow/code/tradingagents-server/server/main.py').read_text()
assert '/stock/' in text
assert 'symbol_sources' in text
print('PASS')
PY
```

Expected: FAIL if either the link pattern or the frontend rendering for source metadata is still missing.

- [ ] **Step 3: Write minimal implementation**

In the existing workbench UI, add:
- a “View stock detail” link/button in the symbol validation card
- a small source-metadata card in the run summary area

Suggested render addition:

```javascript
function renderSourceMeta(result) {
  const sources = result?.symbol_sources || {};
  const market = result?.market_context || {};
  return `
    <div class="summary-card">
      <div class="summary-label">Data sources</div>
      <div class="summary-value">${sources.primary_quote_source || 'yahoo'}</div>
      <div class="summary-copy">A-share enhanced: ${sources.a_share_enhanced ? 'yes' : 'no'}</div>
      <div class="summary-copy">Board: ${market.board || '—'}</div>
    </div>
  `;
}
```

And in `renderSymbolCard(symbol)` add a detail-page link:

```javascript
const detailHref = symbol?.ticker ? `/stock/${encodeURIComponent(symbol.ticker)}` : '#';
symbolSummaryEl.innerHTML = `${escapeHtml(symbol.summary || '')} <a href="${detailHref}">查看股票详情页</a>`;
```

If summary HTML escaping is already text-only, use a dedicated link element instead of replacing the summary content.

- [ ] **Step 4: Run test to verify it passes**

Run:

```bash
"/home/cow/code/tradingagents-server/.venv/bin/python" -m py_compile "/home/cow/code/tradingagents-server/server/main.py"
```

Expected: no output, exit code 0.

Then verify in the browser:
1. Open `http://127.0.0.1:18080/`
2. Validate `600356.SH`
3. Confirm a stock-detail link appears
4. Run analysis
5. Confirm the summary area shows Yahoo/AkShare source metadata and market context

- [ ] **Step 5: Commit**

```bash
git add server/main.py
git commit -m "feat: connect workbench to stock detail experience"
```

---

### Task 9: Record the implemented AkShare behavior in `CHANGE.md`

**Files:**
- Modify: `CHANGE.md`
- Test: readback verification

- [ ] **Step 1: Write the failing test**

Open `CHANGE.md` and confirm it does not yet describe the implemented AkShare workflow, stock detail page, and analyst enhancements as completed code.

- [ ] **Step 2: Run test to verify it fails**

Run:

```bash
python - <<'PY'
from pathlib import Path
text = Path('/home/cow/code/tradingagents-server/CHANGE.md').read_text()
assert 'POST /stock/profile' in text
assert 'Market Analyst' in text
assert 'Fundamentals Analyst' in text
print('PASS')
PY
```

Expected: FAIL because the implementation entry has not been appended yet.

- [ ] **Step 3: Write minimal implementation**

Append a dated implementation section like this:

```markdown
## 2026-04-12

### AkShare-enhanced A-share research workflow
- 为 A 股标的引入 AkShare 增强层，但保持 Yahoo 继续作为 `/run` 主流程的主信息源。
- 扩展 `Market Analyst`，新增板块/概念、资金流、大宗交易等 A 股交易结构信号。
- 扩展 `Fundamentals Analyst`，新增公司画像、机构/股东、行业概念等增强信息。
- 在 `/run` 返回中增加 `symbol_sources` 与 `market_context`，用于前端显示数据源责任与市场上下文。
- 新增 `POST /stock/profile` 与 `/stock/{ticker}`，展示股票详情、双源校验、资金流、大宗交易、机构信息和研究影响摘要。
- 当 AkShare 不可用时，不阻断主流程，而是在详情页和前端显式显示 unavailable / warning 状态。
```

- [ ] **Step 4: Run test to verify it passes**

Run:

```bash
python - <<'PY'
from pathlib import Path
text = Path('/home/cow/code/tradingagents-server/CHANGE.md').read_text()
assert 'POST /stock/profile' in text
assert 'Market Analyst' in text
assert 'Fundamentals Analyst' in text
assert 'symbol_sources' in text
print('PASS')
PY
```

Expected: `PASS`

- [ ] **Step 5: Commit**

```bash
git add CHANGE.md
git commit -m "docs: record akshare enhancement implementation"
```

---

## Self-review

- Spec coverage: covers Yahoo/AkShare responsibility split, analyst enhancement, `/run` source metadata, `POST /stock/profile`, `/stock/{ticker}` page, degradation behavior, and changelog update.
- Placeholder scan: no TBD/TODO markers remain; each task includes concrete files, code blocks, commands, and expected outcomes.
- Type consistency: uses the same names throughout — `symbol_sources`, `market_context`, `StockProfileRequest`, `StockProfileResponse`, `_quote_crosscheck_payload`, `_market_context_payload`, `_stock_profile_payload`, `get_akshare_board_context`, `get_akshare_capital_flow`, `get_akshare_block_trades`, `get_akshare_institutional_profile`.
