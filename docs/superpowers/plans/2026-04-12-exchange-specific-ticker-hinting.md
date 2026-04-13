# Exchange-Specific Ticker Hinting Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Add clear Shanghai / Shenzhen / ChiNext / STAR Market ticker guidance so symbol validation never fails silently and always tells the user what format to use.

**Architecture:** Keep the work inside `server/main.py`. Add a small ticker-normalization and market-hint layer before `yfinance` lookup, extend the validation response schema with hint fields, and render those hints prominently in the existing symbol validation card and status area.

**Tech Stack:** FastAPI, Pydantic, inline HTML/CSS/JavaScript in `server/main.py`, yfinance, Python standard library, py_compile for syntax verification

---

## File structure

- Modify: `server/main.py`
  - Add helper(s) to classify ticker families and produce market-specific hints
  - Add helper(s) to normalize Yahoo-compatible symbols (e.g. `.SH` → `.SS`)
  - Tighten symbol validation so empty-shell Yahoo responses are treated as invalid
  - Extend `SymbolValidateResponse` payload with hint / normalization metadata
  - Update frontend rendering so the symbol panel and status area show explicit guidance
- Update: `CHANGE.md`
  - Append one dated section describing the ticker-hinting improvement after implementation

---

### Task 1: Add backend ticker classification and normalization helpers

**Files:**
- Modify: `server/main.py:1591-1671`
- Test: one-off Python assertions via `"/home/cow/code/tradingagents-server/.venv/bin/python" - <<'PY' ... PY`

- [ ] **Step 1: Write the failing test**

Run this one-off test first to define the behavior that does not exist yet:

```bash
"/home/cow/code/tradingagents-server/.venv/bin/python" - <<'PY'
from server.main import _normalize_lookup_symbol, _market_hint_for_ticker

assert _normalize_lookup_symbol('600356.SH') == '600356.SS'
assert _normalize_lookup_symbol('600356.sh') == '600356.SS'
assert _normalize_lookup_symbol('000001.SZ') == '000001.SZ'
assert _normalize_lookup_symbol('300750') == '300750.SZ'
assert _normalize_lookup_symbol('688041') == '688041.SS'

hint = _market_hint_for_ticker('688041')
assert hint['market_label'] == '科创板'
assert hint['suggested_symbol'] == '688041.SS'
assert '科创板' in hint['hint_message']
PY
```

- [ ] **Step 2: Run test to verify it fails**

Run:

```bash
"/home/cow/code/tradingagents-server/.venv/bin/python" - <<'PY'
from server.main import _normalize_lookup_symbol, _market_hint_for_ticker
PY
```

Expected: FAIL with `ImportError` because the helper functions do not exist yet.

- [ ] **Step 3: Write minimal implementation**

Add these helpers near the existing symbol validation helpers in `server/main.py`:

```python
from typing import Tuple


def _clean_ticker(ticker: str) -> str:
    return (ticker or "").strip().upper()


def _ticker_code_and_suffix(ticker: str) -> Tuple[str, str]:
    normalized = _clean_ticker(ticker)
    if "." in normalized:
        code, suffix = normalized.split(".", 1)
        return code, suffix
    return normalized, ""


def _market_hint_for_ticker(ticker: str) -> Dict[str, str]:
    code, suffix = _ticker_code_and_suffix(ticker)

    market_label = ""
    exchange_label = ""
    suggested_suffix = ""

    if code.startswith(("600", "601", "603", "605")):
        market_label = "上海主板"
        exchange_label = "上海证券交易所"
        suggested_suffix = "SS"
    elif code.startswith("688"):
        market_label = "科创板"
        exchange_label = "上海证券交易所"
        suggested_suffix = "SS"
    elif code.startswith(("000", "001", "002", "003")):
        market_label = "深圳主板"
        exchange_label = "深圳证券交易所"
        suggested_suffix = "SZ"
    elif code.startswith("300"):
        market_label = "创业板"
        exchange_label = "深圳证券交易所"
        suggested_suffix = "SZ"
    elif code.startswith(("430", "830", "831", "832", "833", "835", "836", "837", "838")):
        market_label = "北交所 / 新三板相关代码"
        exchange_label = "北京证券交易所"
        suggested_suffix = "BJ"

    suggested_symbol = f"{code}.{suggested_suffix}" if code and suggested_suffix else code
    hint_message = ""
    if market_label and suggested_suffix:
        hint_message = (
            f"已识别为{market_label}（{exchange_label}）股票。"
            f"当前数据源建议使用 {suggested_symbol} 格式。"
        )

    normalized_from_input = ""
    if suffix and suggested_suffix and suffix != suggested_suffix:
        normalized_from_input = f"已将 {code}.{suffix} 识别为 {suggested_symbol} 的候选格式。"

    return {
        "market_label": market_label,
        "exchange_label": exchange_label,
        "suggested_symbol": suggested_symbol,
        "hint_message": hint_message,
        "normalization_note": normalized_from_input,
    }


def _normalize_lookup_symbol(ticker: str) -> str:
    code, suffix = _ticker_code_and_suffix(ticker)
    hint = _market_hint_for_ticker(ticker)
    suggested = hint.get("suggested_symbol") or code

    if suffix:
        if suffix == "SH":
            return f"{code}.SS"
        return f"{code}.{suffix}"
    return suggested or code
```

- [ ] **Step 4: Run test to verify it passes**

Run:

```bash
"/home/cow/code/tradingagents-server/.venv/bin/python" - <<'PY'
from server.main import _normalize_lookup_symbol, _market_hint_for_ticker

assert _normalize_lookup_symbol('600356.SH') == '600356.SS'
assert _normalize_lookup_symbol('600356.sh') == '600356.SS'
assert _normalize_lookup_symbol('000001.SZ') == '000001.SZ'
assert _normalize_lookup_symbol('300750') == '300750.SZ'
assert _normalize_lookup_symbol('688041') == '688041.SS'

hint = _market_hint_for_ticker('688041')
assert hint['market_label'] == '科创板'
assert hint['suggested_symbol'] == '688041.SS'
assert '科创板' in hint['hint_message']
print('PASS')
PY
```

Expected: `PASS`

- [ ] **Step 5: Commit**

```bash
git add server/main.py
git commit -m "feat: classify and normalize exchange tickers"
```

---

### Task 2: Tighten validation payloads so empty Yahoo responses become explicit errors

**Files:**
- Modify: `server/main.py:1621-1671`
- Test: one-off Python assertions via `"/home/cow/code/tradingagents-server/.venv/bin/python" - <<'PY' ... PY`

- [ ] **Step 1: Write the failing test**

```bash
"/home/cow/code/tradingagents-server/.venv/bin/python" - <<'PY'
from server.main import _symbol_payload

payload = _symbol_payload('600356.SH', {'symbol': '600356.SH'}, None)
assert payload['valid'] is False
assert payload['error_message']
assert payload['market_hint']
PY
```

- [ ] **Step 2: Run test to verify it fails**

Run:

```bash
"/home/cow/code/tradingagents-server/.venv/bin/python" - <<'PY'
from server.main import _symbol_payload

payload = _symbol_payload('600356.SH', {'symbol': '600356.SH'}, None)
print(payload)
assert payload['valid'] is False
PY
```

Expected: FAIL because `_symbol_payload(...)` currently always returns `valid=True`.

- [ ] **Step 3: Write minimal implementation**

Update the response model and payload helpers in `server/main.py`.

First, extend `SymbolValidateResponse`:

```python
class SymbolValidateResponse(BaseModel):
    valid: bool
    ticker: str
    name_en: str
    name_zh: str
    exchange: str
    market: str
    sector: str
    industry: str
    currency: str
    latest_price: Optional[float]
    change_percent: Optional[float]
    price_timestamp: str
    summary: str
    error_message: str
    market_hint: str = ""
    exchange_hint: str = ""
    suggested_symbol: str = ""
    normalized_symbol: str = ""
    hint_message: str = ""
    normalization_note: str = ""
```

Then update `_symbol_payload(...)` so it can surface hint metadata and reject empty-shell responses:

```python
def _symbol_payload(
    ticker: str,
    info: Dict[str, Any],
    history_row: Optional[Dict[str, Any]] = None,
    normalized_symbol: str = "",
) -> Dict[str, Any]:
    hint = _market_hint_for_ticker(ticker)
    latest_price = None
    change_percent = None
    price_timestamp = ""

    if history_row:
        close_price = _safe_float(history_row.get("Close"))
        open_price = _safe_float(history_row.get("Open"))
        latest_price = close_price
        if close_price is not None and open_price not in (None, 0):
            change_percent = round(((close_price - open_price) / open_price) * 100, 2)
        if history_row.get("Date") is not None:
            price_timestamp = str(history_row["Date"])

    name_en = str(info.get("longName") or info.get("shortName") or "")
    has_metadata = any(
        [
            name_en,
            info.get("exchange"),
            info.get("market"),
            info.get("quoteType"),
            info.get("sector"),
            latest_price is not None,
        ]
    )

    if not has_metadata:
        return _empty_symbol_payload(
            ticker=_clean_ticker(ticker),
            message=hint.get("hint_message") or f"unable to validate symbol: {_clean_ticker(ticker)}",
            market_hint=hint.get("market_label", ""),
            exchange_hint=hint.get("exchange_label", ""),
            suggested_symbol=hint.get("suggested_symbol", ""),
            normalized_symbol=normalized_symbol,
            hint_message=hint.get("hint_message", ""),
            normalization_note=hint.get("normalization_note", ""),
        )

    final_name = name_en or _clean_ticker(ticker)
    summary = str(info.get("longBusinessSummary") or hint.get("hint_message") or "")[:280]
    return {
        "valid": True,
        "ticker": _clean_ticker(ticker),
        "name_en": final_name,
        "name_zh": str(info.get("shortName") or final_name),
        "exchange": str(info.get("exchange") or hint.get("exchange_label") or ""),
        "market": str(info.get("market") or info.get("quoteType") or hint.get("market_label") or ""),
        "sector": str(info.get("sector") or ""),
        "industry": str(info.get("industry") or ""),
        "currency": str(info.get("currency") or ""),
        "latest_price": latest_price,
        "change_percent": change_percent,
        "price_timestamp": price_timestamp,
        "summary": summary,
        "error_message": "",
        "market_hint": hint.get("market_label", ""),
        "exchange_hint": hint.get("exchange_label", ""),
        "suggested_symbol": hint.get("suggested_symbol", ""),
        "normalized_symbol": normalized_symbol,
        "hint_message": hint.get("hint_message", ""),
        "normalization_note": hint.get("normalization_note", ""),
    }
```

Finally, update `_empty_symbol_payload(...)` to accept and return the same hint fields, and update `_validate_symbol_payload(...)` to call `_normalize_lookup_symbol(ticker)` before `yf.Ticker(...)`:

```python
def _validate_symbol_payload(ticker: str) -> Dict[str, Any]:
    ticker = _clean_ticker(ticker)
    if not ticker:
        return _empty_symbol_payload(message="ticker is required")

    normalized_symbol = _normalize_lookup_symbol(ticker)

    try:
        stock = yf.Ticker(normalized_symbol)
        info = stock.info or {}
        history = stock.history(period="2d")
        row = None
        if history is not None and not history.empty:
            last = history.tail(1).reset_index().to_dict("records")
            row = last[0] if last else None
        return _symbol_payload(ticker, info, row, normalized_symbol=normalized_symbol)
    except Exception as exc:
        hint = _market_hint_for_ticker(ticker)
        return _empty_symbol_payload(
            ticker=ticker,
            message=f"unable to validate symbol: {ticker} ({exc})",
            market_hint=hint.get("market_label", ""),
            exchange_hint=hint.get("exchange_label", ""),
            suggested_symbol=hint.get("suggested_symbol", ""),
            normalized_symbol=normalized_symbol,
            hint_message=hint.get("hint_message", ""),
            normalization_note=hint.get("normalization_note", ""),
        )
```

- [ ] **Step 4: Run test to verify it passes**

Run:

```bash
"/home/cow/code/tradingagents-server/.venv/bin/python" - <<'PY'
from server.main import _symbol_payload

payload = _symbol_payload('600356.SH', {'symbol': '600356.SH'}, None, normalized_symbol='600356.SS')
assert payload['valid'] is False
assert payload['market_hint'] == '上海主板'
assert payload['suggested_symbol'] == '600356.SS'
assert payload['normalized_symbol'] == '600356.SS'
assert payload['error_message']
print('PASS')
PY
```

Expected: `PASS`

- [ ] **Step 5: Commit**

```bash
git add server/main.py
git commit -m "fix: return explicit exchange hints for invalid symbols"
```

---

### Task 3: Render exchange hints clearly in the existing UI

**Files:**
- Modify: `server/main.py:860-917`
- Modify: `server/main.py:1122-1386`
- Test: local page verification at `http://127.0.0.1:18080/`

- [ ] **Step 1: Write the failing test**

Use the running app as the failing test case. In the browser:
1. Open `http://127.0.0.1:18080/`
2. Enter `600356.sh`
3. Click `Validate symbol`
4. Observe current failure: no clear Shanghai / Shenzhen / ChiNext hint is shown in the symbol card

- [ ] **Step 2: Run test to verify it fails**

Run this request directly to confirm the current payload lacks the new guidance fields:

```bash
python - <<'PY'
import json, urllib.request
req = urllib.request.Request(
    'http://127.0.0.1:18080/symbol/validate',
    data=json.dumps({'ticker': '600356.sh'}).encode(),
    headers={'Content-Type': 'application/json'},
)
with urllib.request.urlopen(req, timeout=60) as resp:
    data = json.loads(resp.read().decode())
print(data)
assert data.get('hint_message')
assert data.get('suggested_symbol') == '600356.SS'
PY
```

Expected: FAIL because the current API does not yet provide the new hint fields.

- [ ] **Step 3: Write minimal implementation**

Update the symbol card markup to make room for explicit hints, for example directly under `symbolSummary`:

```html
<p class="meta-copy" id="symbolSummary">校验通过后会展示公司名、板块、市场和基础行情。</p>
<div class="symbol-hint" id="symbolHint">如输入 A 股代码，将自动提示上海 / 深圳 / 创业板 / 科创板格式。</div>
```

Add CSS near the symbol card styles:

```css
.symbol-hint {
  padding: 10px 12px;
  border-radius: 12px;
  border: 1px solid rgba(201, 172, 115, 0.18);
  background: rgba(201, 172, 115, 0.08);
  color: #e7d9bf;
  font-size: 13px;
  line-height: 1.6;
}

.symbol-hint.error {
  border-color: rgba(213,143,143,0.28);
  background: rgba(213,143,143,0.12);
  color: #f5d7d7;
}

.symbol-hint.success {
  border-color: rgba(134,184,149,0.28);
  background: rgba(134,184,149,0.12);
  color: #dcefdc;
}
```

Bind the element in JavaScript:

```javascript
const symbolHintEl = document.getElementById("symbolHint");
```

Then update `renderSymbolCard(symbol)` so hints always surface:

```javascript
function renderSymbolCard(symbol = null) {
  if (!symbol) {
    symbolTickerEl.textContent = "—";
    symbolNameEl.textContent = "请先校验股票代码";
    symbolSummaryEl.textContent = "校验通过后会展示公司名、板块、市场和基础行情。";
    symbolHintEl.textContent = "如输入 A 股代码，将自动提示上海 / 深圳 / 创业板 / 科创板格式。";
    symbolHintEl.className = "symbol-hint";
    ...
  } else {
    ...
    const hintParts = [symbol.hint_message, symbol.normalization_note].filter(Boolean);
    if (symbol.valid) {
      symbolHintEl.textContent = hintParts.length
        ? hintParts.join(' ')
        : `已完成标的校验。当前使用 ${symbol.normalized_symbol || symbol.ticker || '原始代码'} 拉取数据。`;
      symbolHintEl.className = "symbol-hint success";
    } else {
      symbolHintEl.textContent = hintParts.length
        ? hintParts.join(' ')
        : (symbol.error_message || '无法识别该股票代码。');
      symbolHintEl.className = "symbol-hint error";
    }
  }
}
```

Also update `validateSymbol()` status copy so users get the same guidance in the top status box:

```javascript
if (!res.ok || !data.valid) {
  runBtn.disabled = true;
  setStatus(
    "Validation failed",
    data.hint_message || data.normalization_note || data.error_message || "无法识别该 ticker。"
  );
  return;
}
setStatus(
  "Symbol validated",
  data.normalization_note || data.hint_message || `已确认 ${data.ticker}，可以开始分析。`
);
```

- [ ] **Step 4: Run test to verify it passes**

Run:

```bash
"/home/cow/code/tradingagents-server/.venv/bin/python" -m py_compile "/home/cow/code/tradingagents-server/server/main.py"
```

Then restart the app and verify in the browser:
1. Open `http://127.0.0.1:18080/`
2. Enter `600356.sh`
3. Click `Validate symbol`
4. Expected result:
   - Symbol card shows Shanghai-market guidance
   - Hint text mentions `600356.SS`
   - If lookup succeeds, the card shows company basics and a success-style hint
   - If lookup fails, the card shows an error-style hint instead of blank metadata
5. Also test:
   - `300750` should guide to `300750.SZ`
   - `688041` should guide to `688041.SS`
   - `000001.SZ` should continue to validate normally

- [ ] **Step 5: Commit**

```bash
git add server/main.py
git commit -m "feat: show exchange-specific ticker hints in validation UI"
```

---

### Task 4: Record the new behavior in CHANGE.md

**Files:**
- Modify: `CHANGE.md`
- Test: readback verification

- [ ] **Step 1: Write the failing test**

Open `CHANGE.md` and confirm it does not yet mention exchange-specific ticker hints, normalization, or `.SH` → `.SS` mapping.

- [ ] **Step 2: Run test to verify it fails**

Run:

```bash
python - <<'PY'
from pathlib import Path
text = Path('/home/cow/code/tradingagents-server/CHANGE.md').read_text()
assert '600356.SS' in text
PY
```

Expected: FAIL because the change has not been documented yet.

- [ ] **Step 3: Write minimal implementation**

Append a dated section like this to `CHANGE.md`:

```markdown
## 2026-04-12

### Exchange-specific ticker guidance
- 为 A 股 ticker 校验增加市场识别提示，覆盖上海主板、深圳主板、创业板、科创板等常见代码模式。
- 在后端增加 Yahoo 兼容 symbol 规范化逻辑，例如将 `.SH` 自动映射为 `.SS`。
- 当数据源返回空壳 metadata 时，不再误判为有效标的，而是明确返回错误和建议格式。
- 在前端 symbol 校验区域增加显式提示，告诉用户当前代码属于哪个市场、推荐使用什么 symbol 格式。
```

- [ ] **Step 4: Run test to verify it passes**

Run:

```bash
python - <<'PY'
from pathlib import Path
text = Path('/home/cow/code/tradingagents-server/CHANGE.md').read_text()
assert '600356.SS' in text
assert '创业板' in text
assert '科创板' in text
print('PASS')
PY
```

Expected: `PASS`

- [ ] **Step 5: Commit**

```bash
git add CHANGE.md
git commit -m "docs: record exchange ticker hint improvements"
```

---

## Self-review

- Spec coverage: covers exchange classification, symbol normalization, explicit invalid-symbol handling, frontend hint rendering, and changelog update.
- Placeholder scan: no TBD/TODO markers remain; each task includes concrete code or commands.
- Type consistency: uses the same response field names throughout — `market_hint`, `exchange_hint`, `suggested_symbol`, `normalized_symbol`, `hint_message`, `normalization_note`.
