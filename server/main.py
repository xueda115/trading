import json
import os
import re
import sys
import threading
import uuid
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple
from zoneinfo import ZoneInfo

from dotenv import load_dotenv
from server.ui_templates import (
    ENHANCED_HISTORY_DETAIL_HTML,
    ENHANCED_HISTORY_HTML,
    ENHANCED_STOCK_DETAIL_HTML,
    HOME_HTML,
)

VENDOR_TRADINGAGENTS_PATH = Path(__file__).resolve().parent.parent / "vendor" / "TradingAgents"
if str(VENDOR_TRADINGAGENTS_PATH) not in sys.path:
    sys.path.insert(0, str(VENDOR_TRADINGAGENTS_PATH))

load_dotenv(Path(__file__).resolve().parent.parent / ".env")

try:
    import yfinance as yf  # type: ignore
except Exception:  # pragma: no cover - optional dependency in tests
    yf = None  # type: ignore

try:
    from fastapi import FastAPI, HTTPException  # type: ignore
    from fastapi.responses import HTMLResponse  # type: ignore
except Exception:  # pragma: no cover - minimal stubs for HTML-only tests
    class HTTPException(Exception):
        pass

    class HTMLResponse(str):
        pass

    class FastAPI:  # minimal decorator stubs
        def __init__(self, *args, **kwargs) -> None:
            pass

        def get(self, *args, **kwargs):
            def _wrap(fn):
                return fn
            return _wrap

        def post(self, *args, **kwargs):
            def _wrap(fn):
                return fn
            return _wrap

        def delete(self, *args, **kwargs):
            def _wrap(fn):
                return fn
            return _wrap

try:
    from pydantic import BaseModel, Field  # type: ignore
except Exception:  # pragma: no cover
    class BaseModel:  # type: ignore
        pass

    def Field(default=None, *args, **kwargs):  # type: ignore
        return default

try:
    from tradingagents.dataflows.interface import route_to_vendor  # type: ignore
    from tradingagents.default_config import DEFAULT_CONFIG  # type: ignore
    from tradingagents.graph.trading_graph import TradingAgentsGraph  # type: ignore
except Exception:  # pragma: no cover
    def route_to_vendor(*args, **kwargs):  # type: ignore
        return {}

    DEFAULT_CONFIG = {}  # type: ignore

    class TradingAgentsGraph:  # type: ignore
        def __init__(self, *args, **kwargs) -> None:
            pass

        def run(self, *args, **kwargs):
            return {}


app = FastAPI(title="TradingAgents API", version="0.3.0")
RUN_JOBS: Dict[str, Dict[str, Any]] = {}
RUN_JOBS_LOCK = threading.Lock()
WATCHLIST_LOCK = threading.Lock()
SCHEDULER_STATE: Dict[str, Any] = {
    "started": False,
    "last_tick_at": "",
    "last_run_at": "",
    "active_task_id": "",
    "message": "scheduler idle",
}
DEFAULT_AUTO_ANALYSTS = ["market", "news", "fundamentals"]

if hasattr(app, "on_event"):
    @app.on_event("startup")
    def _startup_scheduler() -> None:
        _start_scheduler_once()


def _history_dir() -> Path:
    path = Path(__file__).resolve().parent.parent / "data" / "run_history"
    path.mkdir(parents=True, exist_ok=True)
    return path


def _data_dir() -> Path:
    path = Path(__file__).resolve().parent.parent / "data"
    path.mkdir(parents=True, exist_ok=True)
    return path


def _watchlist_path() -> Path:
    return _data_dir() / "watchlist.json"


def _history_index_path() -> Path:
    return _history_dir() / "index.json"


def _history_summary_from_payload(payload: Dict[str, Any]) -> str:
    decision_summary = payload.get("decision_summary") or {}
    return _ui_safe_message(decision_summary.get("rationale") or payload.get("decision") or "暂无摘要")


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
        row_tickers = {
            str(row.get("ticker", "")).strip().lower(),
            str(row.get("normalized_symbol", "")).strip().lower(),
        }
        if target_ticker in row_tickers and str(row.get("analysis_date", "")).strip() == target_date:
            rows.append(row)
    rows.sort(key=lambda item: item.get("created_at", ""), reverse=True)
    return rows


def _load_history_payload(history_id: str) -> Dict[str, Any]:
    path = _history_dir() / f"{history_id}.json"
    if not path.exists():
        raise HTTPException(status_code=404, detail="history record not found")
    return json.loads(path.read_text(encoding="utf-8"))


def _plain_text(value: Any, limit: int = 220) -> str:
    text = re.sub(r"[*_`#>\-]+", " ", str(value or ""))
    text = re.sub(r"\s+", " ", text).strip()
    if len(text) <= limit:
        return text
    return f"{text[: max(limit - 1, 0)].rstrip()}…"


def _ui_safe_message(value: Any, fallback: str = "当前摘要暂不可用") -> str:
    text = _plain_text(value, 280)
    lowered = text.lower()
    unsafe_patterns = (
        "api key",
        "traceback",
        "exception",
        "tradingagents run failed",
        "status_code",
        "connection refused",
        "openai",
        "anthropic",
        "gemini",
        "token",
        "unauthorized",
        "forbidden",
        "internal server error",
    )
    if not text:
        return fallback
    if any(pattern in lowered for pattern in unsafe_patterns):
        return fallback
    return text


def _decision_score(label: str) -> int:
    normalized = str(label or "").upper()
    if "BUY" in normalized:
        return 84
    if "SELL" in normalized:
        return 28
    if "HOLD" in normalized:
        return 56
    return 50


def _decision_cn(label: str) -> str:
    normalized = str(label or "").upper()
    if "BUY" in normalized:
        return "看多"
    if "SELL" in normalized:
        return "谨慎"
    if "HOLD" in normalized:
        return "观望"
    if "ERROR" in normalized:
        return "异常"
    return "待定"


def _safe_date_label(value: str) -> str:
    try:
        parsed = datetime.fromisoformat(str(value))
        return parsed.strftime("%Y-%m-%d")
    except Exception:
        return str(value or "")


def _safe_time_label(value: str) -> str:
    try:
        parsed = datetime.fromisoformat(str(value))
        return parsed.astimezone().strftime("%m-%d %H:%M")
    except Exception:
        return str(value or "")


def _latest_history_rows_by_ticker(limit: int = 12) -> List[Dict[str, Any]]:
    seen = set()
    latest = []
    for row in _read_history_index():
        ticker = str(row.get("normalized_symbol") or row.get("ticker") or "").strip().upper()
        if not ticker or ticker in seen:
            continue
        latest.append(row)
        seen.add(ticker)
        if len(latest) >= limit:
            break
    return latest


def _history_rows_for_ticker(ticker: str) -> List[Dict[str, Any]]:
    target = str(ticker or "").strip().lower()
    rows = []
    for row in _read_history_index():
        row_tickers = {
            str(row.get("ticker", "")).strip().lower(),
            str(row.get("normalized_symbol", "")).strip().lower(),
        }
        if target in row_tickers:
            rows.append(row)
    rows.sort(key=lambda item: item.get("created_at", ""), reverse=True)
    return rows


def _history_signal_change(ticker: str, latest_history_id: str = "") -> Dict[str, Any]:
    rows = _history_rows_for_ticker(ticker)
    if latest_history_id:
        rows = [row for row in rows if str(row.get("history_id") or "") != latest_history_id] + [
            row for row in rows if str(row.get("history_id") or "") == latest_history_id
        ]
        rows.sort(key=lambda item: item.get("created_at", ""), reverse=True)
    if len(rows) < 2:
        return {
            "has_major_change": False,
            "change_flag": "维持原判断",
            "change_kind": "stable",
            "change_reason": "暂无上一期可比分析，当前结果作为首份参考。",
        }
    latest_label = str(rows[0].get("decision") or "").upper()
    prior_label = str(rows[1].get("decision") or "").upper()
    if latest_label and prior_label and latest_label != prior_label:
        return {
            "has_major_change": True,
            "change_flag": "建议变更",
            "change_kind": "changed",
            "change_reason": "与上一期相比，综合判断方向已发生变化。",
        }
    latest_summary = str(rows[0].get("summary") or "")
    prior_summary = str(rows[1].get("summary") or "")
    if latest_summary and prior_summary and latest_summary != prior_summary:
        return {
            "has_major_change": True,
            "change_flag": "有新信号",
            "change_kind": "changed",
            "change_reason": "结论方向未变，但理由与观察重点出现更新。",
        }
    return {
        "has_major_change": False,
        "change_flag": "维持原判断",
        "change_kind": "stable",
        "change_reason": "本期观点与上一期保持一致。",
    }


def _history_brief(payload: Dict[str, Any], row: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    decision_summary = payload.get("decision_summary") or {}
    symbol = payload.get("symbol") or {}
    market_context = payload.get("market_context") or {}
    label = str(payload.get("decision") or decision_summary.get("label") or "UNKNOWN").upper()
    thesis = [_ui_safe_message(item, "建议原因暂不可用") for item in (decision_summary.get("thesis_bullets") or []) if item][:3]
    risks = [_ui_safe_message(item, "风险提示暂不可用") for item in (decision_summary.get("risk_bullets") or []) if item][:2]
    rationale = _ui_safe_message(decision_summary.get("rationale") or payload.get("decision") or "暂无摘要", "当前摘要暂不可用")
    ticker = symbol.get("normalized_symbol") or symbol.get("ticker") or (row or {}).get("normalized_symbol") or (row or {}).get("ticker") or ""
    change_meta = _history_signal_change(ticker, str((row or {}).get("history_id") or payload.get("history_id") or ""))
    market_type = "A股" if _is_a_share_ticker(ticker) else "美股"
    return {
        "history_id": (row or {}).get("history_id") or payload.get("history_id"),
        "ticker": ticker,
        "company_name": symbol.get("name_zh") or symbol.get("name_en") or "",
        "analysis_date": (row or {}).get("analysis_date") or payload.get("request", {}).get("date") or "",
        "created_at": (row or {}).get("created_at") or payload.get("stored_at") or "",
        "status": (row or {}).get("status") or payload.get("status") or "",
        "decision": label,
        "decision_cn": _decision_cn(label),
        "confidence": str(decision_summary.get("confidence") or "medium").upper(),
        "score": _decision_score(label),
        "summary": rationale,
        "thesis": thesis,
        "risks": risks,
        "time_horizon": decision_summary.get("time_horizon") or "短中期",
        "sector": market_context.get("industry") or symbol.get("industry") or symbol.get("sector") or "未分类",
        "board": market_context.get("board") or symbol.get("market_hint") or "",
        "market_type": market_type,
        "concepts": (market_context.get("concepts") or [])[:3],
        "price": symbol.get("latest_price"),
        "price_change": symbol.get("change_percent"),
        "has_major_change": change_meta["has_major_change"],
        "change_flag": change_meta["change_flag"],
        "change_kind": change_meta["change_kind"],
        "change_reason": change_meta["change_reason"],
        "detail_url": f"/history/{(row or {}).get('history_id') or payload.get('history_id', '')}",
    }


def _history_daily_groups(ticker: str = "") -> List[Dict[str, Any]]:
    filtered = _history_rows_for_ticker(ticker) if ticker else _read_history_index()
    groups: Dict[str, Dict[str, Any]] = {}
    for row in filtered:
        date = str(row.get("analysis_date") or "").strip() or "未标注日期"
        groups.setdefault(date, {"date": date, "entries": []})
        try:
            payload = _load_history_payload(str(row.get("history_id")))
            brief = _history_brief(payload, row)
        except Exception:
            brief = {
                "history_id": row.get("history_id"),
                "ticker": row.get("normalized_symbol") or row.get("ticker") or "",
                "company_name": "",
                "analysis_date": date,
                "created_at": row.get("created_at") or "",
                "status": row.get("status") or "",
                "decision": row.get("decision") or "UNKNOWN",
                "decision_cn": _decision_cn(str(row.get("decision") or "")),
                "confidence": "MEDIUM",
                "score": _decision_score(str(row.get("decision") or "")),
                "summary": _plain_text(row.get("summary") or "暂无摘要", 240),
                "thesis": [],
                "risks": [],
                "time_horizon": "短中期",
                "sector": "未分类",
                "board": "",
                "concepts": [],
                "price": None,
                "price_change": None,
                "detail_url": f"/history/{row.get('history_id')}",
            }
        groups[date]["entries"].append(brief)

    ordered = sorted(groups.values(), key=lambda item: item["date"], reverse=True)
    for group in ordered:
        group["entries"].sort(key=lambda item: item.get("created_at") or "", reverse=True)
        tickers = [item.get("ticker") for item in group["entries"] if item.get("ticker")]
        group["count"] = len(group["entries"])
        group["tickers"] = tickers[:6]
        group["headline"] = _ui_safe_message(group["entries"][0].get("summary") if group["entries"] else "暂无摘要", "当前摘要暂不可用")
        group["has_major_change"] = any(bool(item.get("has_major_change")) for item in group["entries"])
        group["change_count"] = sum(1 for item in group["entries"] if item.get("has_major_change"))
        group["risk_count"] = sum(1 for item in group["entries"] if "SELL" in str(item.get("decision") or "").upper() or "风险" in str(item.get("change_flag") or ""))
        group["decision_change_count"] = sum(1 for item in group["entries"] if str(item.get("change_flag") or "") in {"建议变更", "结论变更"})
    return ordered


def _watchlist_snapshot(limit: int = 6) -> List[Dict[str, Any]]:
    cards = []
    for row in _latest_history_rows_by_ticker(limit=limit):
        payload = _load_history_payload(str(row.get("history_id")))
        current = _history_brief(payload, row)
        history = _history_rows_for_ticker(current["ticker"])
        prior_label = None
        if len(history) > 1:
            try:
                prior_payload = _load_history_payload(str(history[1].get("history_id")))
                prior_label = str((prior_payload.get("decision_summary") or {}).get("label") or prior_payload.get("decision") or "").upper()
            except Exception:
                prior_label = None
        current["change_flag"] = "观点变化" if prior_label and prior_label != current["decision"] else "延续跟踪"
        current["change_kind"] = "changed" if current["change_flag"] == "观点变化" else "stable"
        current["detail_url"] = f"/stock/{current['ticker']}"
        cards.append(current)
    return cards


def _recommendation_snapshot(limit: int = 6) -> List[Dict[str, Any]]:
    sector_counter: Counter[str] = Counter()
    sector_samples: Dict[str, Dict[str, Any]] = {}
    for row in _latest_history_rows_by_ticker(limit=18):
        try:
            payload = _load_history_payload(str(row.get("history_id")))
            brief = _history_brief(payload, row)
        except Exception:
            continue
        sector = str(brief.get("sector") or "未分类")
        sector_counter[sector] += 1
        if sector not in sector_samples:
            sector_samples[sector] = brief
    cards = []
    for sector, count in sector_counter.most_common(limit):
        sample = sector_samples[sector]
        cards.append(
            {
                "sector": sector,
                "heat": count,
                "ticker": sample.get("ticker"),
                "decision": sample.get("decision"),
                "decision_cn": sample.get("decision_cn"),
                "summary": sample.get("summary"),
                "detail_url": f"/stock/{sample.get('ticker')}",
            }
        )
    return cards


def _watchlist_market_profile(ticker: str) -> Dict[str, Any]:
    normalized = _clean_ticker(ticker)
    code, suffix = _ticker_code_and_suffix(normalized)
    if suffix in {"SS", "SH", "SZ", "BJ"} or code.startswith(("000", "001", "002", "003", "300", "600", "601", "603", "605", "688", "430", "830", "831", "832", "833", "835", "836", "837", "838")):
        return {
            "market_type": "cn",
            "timezone": "Asia/Shanghai",
            "close_hour": 15,
            "close_minute": 10,
        }
    return {
        "market_type": "us",
        "timezone": "America/New_York",
        "close_hour": 16,
        "close_minute": 10,
    }


def _read_watchlist() -> List[Dict[str, Any]]:
    path = _watchlist_path()
    if not path.exists():
        return []
    try:
        rows = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        return []
    return [row for row in rows if isinstance(row, dict)]


def _write_watchlist(rows: List[Dict[str, Any]]) -> None:
    _watchlist_path().write_text(json.dumps(rows, ensure_ascii=False, indent=2), encoding="utf-8")


def _watchlist_entry_payload(ticker: str, selected_analysts: Optional[List[str]] = None, notes: str = "") -> Dict[str, Any]:
    normalized = _normalize_lookup_symbol(ticker)
    symbol = _validate_symbol_payload(normalized)
    profile = _watchlist_market_profile(normalized)
    return {
        "ticker": normalized,
        "display_ticker": symbol.get("ticker") or normalized,
        "company_name": symbol.get("name_zh") or symbol.get("name_en") or "",
        "market_type": profile["market_type"],
        "timezone": profile["timezone"],
        "close_hour": profile["close_hour"],
        "close_minute": profile["close_minute"],
        "enabled": True,
        "notes": notes or "",
        "selected_analysts": selected_analysts or list(DEFAULT_AUTO_ANALYSTS),
        "created_at": datetime.now(timezone.utc).isoformat(),
        "updated_at": datetime.now(timezone.utc).isoformat(),
        "last_auto_run_date": "",
        "last_auto_status": "",
        "last_history_id": "",
        "last_task_id": "",
    }


def _upsert_watchlist_entry(ticker: str, selected_analysts: Optional[List[str]] = None, notes: str = "") -> Dict[str, Any]:
    normalized = _normalize_lookup_symbol(ticker)
    with WATCHLIST_LOCK:
        rows = _read_watchlist()
        for row in rows:
            if _clean_ticker(str(row.get("ticker") or "")) == normalized:
                row["enabled"] = True
                if selected_analysts:
                    row["selected_analysts"] = selected_analysts
                if notes:
                    row["notes"] = notes
                row["updated_at"] = datetime.now(timezone.utc).isoformat()
                _write_watchlist(rows)
                return row
        entry = _watchlist_entry_payload(normalized, selected_analysts=selected_analysts, notes=notes)
        rows.append(entry)
        rows.sort(key=lambda item: item.get("created_at", ""), reverse=True)
        _write_watchlist(rows)
        return entry


def _remove_watchlist_entry(ticker: str) -> bool:
    normalized = _normalize_lookup_symbol(ticker)
    with WATCHLIST_LOCK:
        rows = _read_watchlist()
        updated = [row for row in rows if _clean_ticker(str(row.get("ticker") or "")) != normalized]
        changed = len(updated) != len(rows)
        if changed:
            _write_watchlist(updated)
        return changed


def _update_watchlist_run_state(ticker: str, **updates: Any) -> None:
    normalized = _normalize_lookup_symbol(ticker)
    with WATCHLIST_LOCK:
        rows = _read_watchlist()
        changed = False
        for row in rows:
            if _clean_ticker(str(row.get("ticker") or "")) == normalized:
                row.update({key: value for key, value in updates.items() if value is not None})
                row["updated_at"] = datetime.now(timezone.utc).isoformat()
                changed = True
                break
        if changed:
            _write_watchlist(rows)


def _watchlist_snapshot(limit: int = 6) -> List[Dict[str, Any]]:
    cards = []
    rows = _read_watchlist()
    for row in rows[:limit]:
        ticker = str(row.get("ticker") or "")
        history = _history_rows_for_ticker(ticker)
        if history:
            payload = _load_history_payload(str(history[0].get("history_id")))
            current = _history_brief(payload, history[0])
            current["day_state"] = "收盘后自动分析"
            current["status_label"] = "已更新"
        else:
            current = {
                "ticker": ticker,
                "company_name": row.get("company_name") or "",
                "decision": "",
                "decision_cn": "待分析",
                "score": "--",
                "summary": "尚未生成自动分析，收盘后会自动触发一次。",
                "analysis_date": "",
                "change_flag": "等待首跑",
                "change_kind": "stable",
                "change_reason": "收盘后自动生成首份分析结果。",
                "day_state": "等待收盘",
                "status_label": "待更新",
            }
        current["detail_url"] = f"/stock/{ticker}"
        current["notes"] = row.get("notes") or ""
        current["auto_meta"] = f"{row.get('timezone')} {int(row.get('close_hour', 0)):02d}:{int(row.get('close_minute', 0)):02d}"
        cards.append(current)
    return cards


def _weekday_in_zone(dt: datetime, tz_name: str) -> int:
    return dt.astimezone(ZoneInfo(tz_name)).weekday()


def _queue_run(req: "RunRequest", source: str = "manual", watchlist_ticker: Optional[str] = None) -> Dict[str, Any]:
    symbol = _validate_symbol_payload((req.ticker or "").strip())
    if not symbol.get("valid"):
        raise HTTPException(status_code=400, detail=symbol.get("error_message") or "invalid ticker")

    task_id = uuid.uuid4().hex
    seed = _run_progress_seed(req, symbol)
    with RUN_JOBS_LOCK:
        RUN_JOBS[task_id] = {
            "task_id": task_id,
            "status": "queued",
            "source": source,
            "watchlist_ticker": watchlist_ticker or "",
            **seed,
            "updated_at": datetime.now(timezone.utc).isoformat(),
        }

    thread = threading.Thread(
        target=_run_analysis_job,
        args=(task_id, req, source, watchlist_ticker),
        daemon=True,
    )
    thread.start()
    return {"task_id": task_id, "status": "queued", "source": source}


def _auto_analysis_loop() -> None:
    while True:
        try:
            now_utc = datetime.now(timezone.utc)
            SCHEDULER_STATE["last_tick_at"] = now_utc.isoformat()
            rows = _read_watchlist()
            for row in rows:
                if not row.get("enabled"):
                    continue
                ticker = str(row.get("ticker") or "").strip()
                tz_name = str(row.get("timezone") or "America/New_York")
                local_now = now_utc.astimezone(ZoneInfo(tz_name))
                if local_now.weekday() >= 5:
                    continue
                close_hour = int(row.get("close_hour") or 16)
                close_minute = int(row.get("close_minute") or 10)
                analysis_date = local_now.strftime("%Y-%m-%d")
                if (local_now.hour, local_now.minute) < (close_hour, close_minute):
                    continue
                if str(row.get("last_auto_run_date") or "") == analysis_date:
                    continue
                req = RunRequest(
                    ticker=ticker,
                    date=analysis_date,
                    debug=False,
                    config=None,
                    selected_analysts=list(row.get("selected_analysts") or DEFAULT_AUTO_ANALYSTS),
                )
                task = _queue_run(req, source="watchlist_auto", watchlist_ticker=ticker)
                _update_watchlist_run_state(
                    ticker,
                    last_auto_run_date=analysis_date,
                    last_auto_status="queued",
                    last_task_id=task["task_id"],
                )
                SCHEDULER_STATE["last_run_at"] = datetime.now(timezone.utc).isoformat()
                SCHEDULER_STATE["active_task_id"] = task["task_id"]
                SCHEDULER_STATE["message"] = f"queued auto analysis for {ticker}"
        except Exception as exc:
            SCHEDULER_STATE["message"] = f"scheduler error: {exc}"
        finally:
            threading.Event().wait(60)


def _start_scheduler_once() -> None:
    if SCHEDULER_STATE.get("started"):
        return
    SCHEDULER_STATE["started"] = True
    thread = threading.Thread(target=_auto_analysis_loop, daemon=True, name="watchlist-auto-analysis")
    thread.start()
    SCHEDULER_STATE["message"] = "scheduler started"


STOCK_DETAIL_HTML = """
<!doctype html>
<html lang="zh-CN">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>TradingAgents 股票详情</title>
  <style>
    :root {
      --bg: #071019;
      --panel: #0f1924;
      --panel-2: #142131;
      --line: rgba(188, 199, 214, 0.14);
      --text: #edf3f8;
      --muted: #96a6b8;
      --buy: #8fbd9c;
      --sell: #d29595;
      --hold: #d3b07a;
      --radius: 16px;
      --shadow: 0 14px 42px rgba(0, 0, 0, 0.24);
      --sans: system-ui, -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif;
      --mono: ui-monospace, SFMono-Regular, Menlo, Consolas, monospace;
    }
    * { box-sizing: border-box; }
    body {
      margin: 0;
      min-height: 100vh;
      background: var(--bg);
      color: var(--text);
      font-family: var(--sans);
    }
    .stock-shell {
      width: min(1200px, calc(100% - 32px));
      margin: 0 auto;
      padding: 24px 0 48px;
    }
    .stock-shell-header, .stock-card {
      background: linear-gradient(180deg, rgba(255,255,255,0.025), rgba(255,255,255,0.01)), var(--panel);
      border: 1px solid var(--line);
      border-radius: var(--radius);
      box-shadow: var(--shadow);
    }
    .stock-shell-header {
      padding: 24px;
      margin-bottom: 18px;
    }
    .stock-grid {
      display: grid;
      grid-template-columns: repeat(2, minmax(0, 1fr));
      gap: 16px;
    }
    .stock-card {
      padding: 18px;
    }
    .stock-card.full {
      grid-column: 1 / -1;
    }
    h1, h2, h3, p { margin: 0; }
    h1 { font-size: 30px; margin-bottom: 8px; }
    h2 { font-size: 18px; margin-bottom: 14px; }
    .stock-name { color: var(--muted); margin-bottom: 10px; }
    .stock-meta, .kv, .risk-list, .tag-list, .mono-block {
      color: var(--muted);
      font-size: 14px;
      line-height: 1.65;
    }
    .kv strong { color: var(--text); }
    .tag-list {
      display: flex;
      flex-wrap: wrap;
      gap: 8px;
      margin-top: 10px;
    }
    .tag {
      padding: 6px 10px;
      border-radius: 999px;
      border: 1px solid var(--line);
      background: var(--panel-2);
      color: var(--text);
      font-size: 12px;
    }
    .mono-block {
      font-family: var(--mono);
      white-space: pre-wrap;
      word-break: break-word;
    }
    .status {
      display: inline-block;
      padding: 6px 10px;
      border-radius: 999px;
      font-size: 12px;
      margin-top: 8px;
      background: var(--panel-2);
      border: 1px solid var(--line);
    }
    .status.buy { color: var(--buy); }
    .status.sell { color: var(--sell); }
    .status.hold, .status.matched { color: var(--hold); }
    .status.close { color: #b8c58c; }
    .status.mismatch { color: var(--sell); }
    .status.unavailable { color: var(--muted); }
    .risk-list { padding-left: 18px; }
    .top-actions { margin-bottom: 16px; display: flex; gap: 10px; }
    .top-actions a {
      color: var(--text);
      text-decoration: none;
      border: 1px solid var(--line);
      border-radius: 999px;
      padding: 8px 12px;
      background: var(--panel);
    }
    @media (max-width: 860px) {
      .stock-grid { grid-template-columns: 1fr; }
    }
  </style>
</head>
<body>
  <main class="stock-shell">
    <div class="top-actions">
      <a href="/">返回研究台</a>
      <a id="stockHistoryLink" href="/history">历史查询</a>
    </div>
    <header class="stock-shell-header">
      <h1 id="stockTicker">—</h1>
      <p class="stock-name" id="stockName">加载中...</p>
      <div class="stock-meta" id="stockMeta">正在获取股票详情。</div>
      <div class="status unavailable" id="stockSourceStatus">等待加载</div>
    </header>

    <section class="stock-grid">
      <article class="stock-card full">
        <h2>概览</h2>
        <div id="stockOverview" class="kv">加载中...</div>
      </article>
      <article class="stock-card">
        <h2>双源校验</h2>
        <div id="stockReconciliation" class="kv">加载中...</div>
      </article>
      <article class="stock-card">
        <h2>资金流</h2>
        <div id="stockCapitalFlow" class="kv">加载中...</div>
      </article>
      <article class="stock-card">
        <h2>大宗交易</h2>
        <div id="stockBlockTrades" class="kv">加载中...</div>
      </article>
      <article class="stock-card">
        <h2>股东 / 机构</h2>
        <div id="stockOwnership" class="kv">加载中...</div>
      </article>
      <article class="stock-card full">
        <h2>研究影响</h2>
        <div id="stockResearchImpact" class="kv">加载中...</div>
      </article>
    </section>
  </main>

  <script>
    const ticker = decodeURIComponent(window.location.pathname.split('/').pop() || '');
    const stockTickerEl = document.getElementById('stockTicker');
    const stockNameEl = document.getElementById('stockName');
    const stockMetaEl = document.getElementById('stockMeta');
    const stockSourceStatusEl = document.getElementById('stockSourceStatus');
    const stockHistoryLinkEl = document.getElementById('stockHistoryLink');
    const stockOverviewEl = document.getElementById('stockOverview');
    const stockReconciliationEl = document.getElementById('stockReconciliation');
    const stockCapitalFlowEl = document.getElementById('stockCapitalFlow');
    const stockBlockTradesEl = document.getElementById('stockBlockTrades');
    const stockOwnershipEl = document.getElementById('stockOwnership');
    const stockResearchImpactEl = document.getElementById('stockResearchImpact');

    function escapeHtml(value) {
      return String(value ?? '')
        .replace(/&/g, '&amp;')
        .replace(/</g, '&lt;')
        .replace(/>/g, '&gt;')
        .replace(/"/g, '&quot;')
        .replace(/'/g, '&#39;');
    }

    function renderObject(obj) {
      if (!obj) return '—';
      if (typeof obj === 'string') return escapeHtml(obj);
      return `<div class="mono-block">${escapeHtml(JSON.stringify(obj, null, 2))}</div>`;
    }

    function setHistoryLink(symbol) {
      const trimmed = String(symbol || '').trim();
      stockHistoryLinkEl.href = trimmed ? `/history?ticker=${encodeURIComponent(trimmed)}` : '/history';
    }

    async function loadStockProfile(symbol) {
      const res = await fetch('/stock/profile', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ ticker: symbol }),
      });
      if (!res.ok) {
        const text = await res.text();
        throw new Error(text || 'load failed');
      }
      return res.json();
    }

    function renderStockProfile(data) {
      const symbolForHistory = data.normalized_symbol || data.ticker || ticker;
      setHistoryLink(symbolForHistory);
      stockTickerEl.textContent = data.normalized_symbol || data.ticker || '—';
      stockNameEl.textContent = [data.basic_profile?.name_zh, data.basic_profile?.name_en].filter(Boolean).join(' / ') || '未识别名称';
      stockMetaEl.textContent = [
        data.basic_profile?.exchange,
        data.basic_profile?.market,
        data.board_context?.board,
        data.basic_profile?.industry,
      ].filter(Boolean).join(' · ') || '暂无市场信息';

      const status = data.source_reconciliation?.status || 'unavailable';
      stockSourceStatusEl.textContent = `Yahoo 主源 / AkShare 增强 · ${status}`;
      stockSourceStatusEl.className = `status ${status}`;

      const concepts = Array.isArray(data.board_context?.concepts) ? data.board_context.concepts : [];
      const conceptTags = concepts.length ? `<div class="tag-list">${concepts.map(tag => `<span class="tag">${escapeHtml(tag)}</span>`).join('')}</div>` : '';
      stockOverviewEl.innerHTML = `
        <div><strong>公司简介：</strong>${escapeHtml(data.basic_profile?.summary || '—')}</div>
        <div><strong>交易所：</strong>${escapeHtml(data.basic_profile?.exchange || '—')}</div>
        <div><strong>行业：</strong>${escapeHtml(data.basic_profile?.industry || '—')}</div>
        <div><strong>板块：</strong>${escapeHtml(data.board_context?.board || '—')}</div>
        <div><strong>最新价：</strong>${escapeHtml(data.quote_snapshot?.yahoo_latest_price || '—')} ${escapeHtml(data.quote_snapshot?.currency || '')}</div>
        ${conceptTags}
      `;

      stockReconciliationEl.innerHTML = `
        <div><strong>Yahoo 价格：</strong>${escapeHtml(data.source_reconciliation?.yahoo_price || '—')}</div>
        <div><strong>AkShare 价格：</strong>${escapeHtml(data.source_reconciliation?.akshare_price || '—')}</div>
        <div><strong>差值：</strong>${escapeHtml(data.source_reconciliation?.difference || '—')}</div>
        <div><strong>差异比例：</strong>${escapeHtml(data.source_reconciliation?.difference_percent || '—')}</div>
        <div><strong>状态：</strong>${escapeHtml(status)}</div>
      `;

      stockCapitalFlowEl.innerHTML = renderObject(data.capital_flow);
      stockBlockTradesEl.innerHTML = renderObject(data.block_trades);
      stockOwnershipEl.innerHTML = renderObject({
        ownership_profile: data.ownership_profile,
        institutional_profile: data.institutional_profile,
      });

      const risks = Array.isArray(data.risk_flags) ? data.risk_flags : [];
      stockResearchImpactEl.innerHTML = `
        <div><strong>市场结论：</strong>Market Analyst 将吸收板块、资金流和大宗交易信号。</div>
        <div><strong>基本面结论：</strong>Fundamentals Analyst 将吸收公司画像、机构和股东信息。</div>
        <div><strong>风险提示：</strong></div>
        ${risks.length ? `<ul class="risk-list">${risks.map(item => `<li>${escapeHtml(item)}</li>`).join('')}</ul>` : '<div>暂无额外风险提示。</div>'}
      `;
    }

    setHistoryLink(ticker);
    loadStockProfile(ticker)
      .then(renderStockProfile)
      .catch((err) => {
        setHistoryLink(ticker);
        stockTickerEl.textContent = ticker || '—';
        stockNameEl.textContent = '加载失败';
        stockMetaEl.textContent = err?.message || '无法获取股票详情';
        stockSourceStatusEl.textContent = '加载失败';
        stockOverviewEl.textContent = '请检查 ticker 或后端数据源状态。';
        stockReconciliationEl.textContent = '无法生成双源校验。';
        stockCapitalFlowEl.textContent = '无法加载资金流。';
        stockBlockTradesEl.textContent = '无法加载大宗交易。';
        stockOwnershipEl.textContent = '无法加载股东 / 机构信息。';
        stockResearchImpactEl.textContent = '无法生成研究影响摘要。';
      });
  </script>
</body>
</html>
"""


HISTORY_HTML = """
<!doctype html>
<html lang="zh-CN">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>TradingAgents 历史记录</title>
  <style>
    body { margin: 0; min-height: 100vh; background: #071019; color: #edf3f8; font-family: system-ui, sans-serif; }
    .shell { width: min(1100px, calc(100% - 32px)); margin: 0 auto; padding: 24px 0 48px; }
    .panel { background: #0f1924; border: 1px solid rgba(188, 199, 214, 0.14); border-radius: 18px; padding: 20px; margin-bottom: 16px; }
    .row { display: grid; gap: 12px; grid-template-columns: 1fr 220px 140px; }
    input, button { border-radius: 12px; border: 1px solid rgba(188, 199, 214, 0.18); background: #142131; color: #edf3f8; padding: 12px; }
    button { cursor: pointer; }
    .result-card { border: 1px solid rgba(188, 199, 214, 0.12); border-radius: 14px; padding: 16px; background: #142131; margin-top: 12px; }
    a { color: #edf3f8; }
    .muted { color: #96a6b8; }
  </style>
</head>
<body>
  <main class="shell">
    <div class="panel"><a href="/">返回研究台</a></div>
    <section class="panel">
      <h1>历史记录</h1>
      <p class="muted">按 ticker + 日期查询已保存的研究快照。</p>
      <div class="row">
        <input id="historyTicker" placeholder="输入 ticker，如 000550.sz" />
        <input id="historyDate" type="date" />
        <button id="historySearchBtn" type="button">查询</button>
      </div>
    </section>
    <section class="panel">
      <div id="historyResults">请输入 ticker 和日期进行查询。</div>
    </section>
  </main>
  <script>
    const tickerEl = document.getElementById('historyTicker');
    const dateEl = document.getElementById('historyDate');
    const resultsEl = document.getElementById('historyResults');
    const params = new URLSearchParams(window.location.search);

    function escapeHtml(value) {
      return String(value ?? '')
        .replace(/&/g, '&amp;')
        .replace(/</g, '&lt;')
        .replace(/>/g, '&gt;')
        .replace(/"/g, '&quot;')
        .replace(/'/g, '&#39;');
    }

    async function searchHistory() {
      const url = `/history/search?ticker=${encodeURIComponent(tickerEl.value)}&date=${encodeURIComponent(dateEl.value)}`;
      const res = await fetch(url);
      const rows = await res.json();
      if (!rows.length) {
        resultsEl.textContent = '该 ticker/date 暂无历史记录。';
        return;
      }
      resultsEl.innerHTML = rows.map((row) => `
        <article class="result-card">
          <h2>${escapeHtml(row.normalized_symbol || row.ticker)}</h2>
          <div class="muted">${escapeHtml(row.analysis_date)} · ${escapeHtml(row.created_at)}</div>
          <div>${escapeHtml(row.decision)} · ${escapeHtml(row.status)}</div>
          <p>${escapeHtml(row.summary || '暂无摘要')}</p>
          <a href="${row.detail_url}">查看详情</a>
        </article>
      `).join('');
    }

    const initialTicker = (params.get('ticker') || '').trim();
    const initialDate = (params.get('date') || '').trim();
    if (initialTicker) {
      tickerEl.value = initialTicker;
      resultsEl.textContent = `已带入 ticker ${initialTicker}，请选择日期后查询。`;
    }
    if (initialDate) {
      dateEl.value = initialDate;
    }

    document.getElementById('historySearchBtn').addEventListener('click', searchHistory);
    if (initialTicker && initialDate) {
      searchHistory();
    }
  </script>
</body>
</html>
"""


HISTORY_DETAIL_HTML = """
<!doctype html>
<html lang="zh-CN">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>TradingAgents 历史详情</title>
  <style>
    body { margin: 0; min-height: 100vh; background: #071019; color: #edf3f8; font-family: system-ui, sans-serif; }
    .shell { width: min(1100px, calc(100% - 32px)); margin: 0 auto; padding: 24px 0 48px; }
    .panel { background: #0f1924; border: 1px solid rgba(188, 199, 214, 0.14); border-radius: 18px; padding: 20px; margin-bottom: 16px; }
    pre { white-space: pre-wrap; word-break: break-word; color: #96a6b8; }
    a { color: #edf3f8; }
  </style>
</head>
<body>
  <main class="shell">
    <div class="panel"><a href="/history">返回历史记录</a></div>
    <section class="panel">
      <h1>历史记录</h1>
      <div id="historyBanner">当前页面展示的是已保存的历史快照。</div>
    </section>
    <section class="panel">
      <pre id="historyPayload">加载中...</pre>
    </section>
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


INDEX_HTML = """
<!doctype html>
<html lang="zh-CN">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>TradingAgents 研究台</title>
  <style>
    @import url('https://fonts.googleapis.com/css2?family=Fraunces:wght@500;700&family=Source+Sans+3:wght@400;600;700&display=swap');

    :root {
      --bg: #0b0e11;
      --bg-2: #12161c;
      --panel: #171c23;
      --panel-2: #1d232b;
      --panel-3: #20262f;
      --panel-elevated: rgba(23, 28, 35, 0.96);
      --line: rgba(39, 48, 58, 0.92);
      --line-strong: rgba(66, 76, 88, 0.92);
      --text: #f3f5f7;
      --muted: #aab4c0;
      --muted-2: #7e8996;
      --accent: #d8dee6;
      --accent-2: #8e9984;
      --accent-gold: #c6a56a;
      --buy: #3fa36b;
      --sell: #c96060;
      --hold: #c6a56a;
      --warn: #b69463;
      --danger: #c96060;
      --radius: 18px;
      --radius-sm: 12px;
      --shadow: 0 14px 28px rgba(0, 0, 0, 0.22);
      --shadow-soft: 0 10px 20px rgba(0, 0, 0, 0.18);
      --display: "Fraunces", Georgia, serif;
      --sans: "Source Sans 3", system-ui, sans-serif;
      --mono: ui-monospace, SFMono-Regular, Menlo, Consolas, monospace;
      --ease: cubic-bezier(0.16, 1, 0.3, 1);
    }

    * { box-sizing: border-box; }
    html { color-scheme: dark; }

    body {
      margin: 0;
      min-height: 100vh;
      color: var(--text);
      font-family: var(--sans);
      background:
        radial-gradient(circle at 85% 0%, rgba(198, 165, 106, 0.06), transparent 18%),
        linear-gradient(180deg, var(--bg-2), var(--bg));
    }

    .shell {
      position: relative;
      width: min(1480px, calc(100% - 30px));
      margin: 0 auto;
      padding: 18px 0 30px;
    }

    .topbar {
      display: flex;
      justify-content: space-between;
      gap: 16px;
      align-items: center;
      margin-bottom: 16px;
      padding: 14px 18px;
      border: 1px solid var(--line);
      border-radius: var(--radius-sm);
      background: linear-gradient(180deg, rgba(23, 28, 35, 0.98), rgba(18, 22, 28, 0.98));
      box-shadow: var(--shadow);
    }

    .topbar-nav-wrap { margin-left: auto; }
    .topbar-nav { display: flex; gap: 12px; align-items: center; }
    .nav-action {
      display: inline-flex;
      align-items: center;
      gap: 8px;
      padding: 8px 12px;
      border-radius: 999px;
      border: 1px solid var(--line);
      background: rgba(255,255,255,0.03);
      color: var(--text);
      text-decoration: none;
      font-weight: 700;
      font-size: 12px;
    }
    .nav-action:hover { background: rgba(255,255,255,0.06); border-color: var(--line-strong); }
    .nav-meta { display: inline-flex; align-items: center; gap: 8px; color: var(--muted); font-size: 12px; }

    .brand {
      display: flex;
      align-items: center;
      gap: 14px;
    }

    .brand-mark {
      width: 42px;
      height: 42px;
      border-radius: 12px;
      display: grid;
      place-items: center;
      color: var(--bg);
      background: linear-gradient(135deg, #d7bc87, #c6a56a);
      font: 700 12px/1 var(--sans);
      letter-spacing: 0.16em;
      text-transform: uppercase;
    }

    .brand-copy h1 {
      margin: 0;
      font: 700 clamp(24px, 4vw, 34px)/1 var(--display);
      letter-spacing: -0.03em;
    }

    .brand-copy p {
      margin: 3px 0 0;
      color: var(--muted);
      font-size: 13px;
    }

    .topbar-nav-wrap {
      display: flex;
      align-items: center;
      justify-content: flex-end;
    }

    .topbar-nav {
      display: flex;
      flex-wrap: wrap;
      align-items: center;
      justify-content: flex-end;
      gap: 10px;
    }

    .nav-action,
    .nav-meta {
      display: inline-flex;
      align-items: center;
      gap: 8px;
      min-height: 38px;
      padding: 0 14px;
      border-radius: 999px;
      border: 1px solid var(--line);
    }

    .nav-action {
      text-decoration: none;
      color: var(--text);
      background: rgba(198, 165, 106, 0.12);
      border-color: rgba(198, 165, 106, 0.34);
      font-size: 12px;
      font-weight: 800;
      letter-spacing: 0.04em;
    }

    .nav-action:hover {
      background: rgba(198, 165, 106, 0.16);
    }

    .nav-meta {
      color: var(--muted);
      background: rgba(255,255,255,0.03);
      font-size: 12px;
    }

    .status-strip {
      display: none;
    }

    .pill, .chip, .badge, .state-tag {
      display: inline-flex;
      align-items: center;
      gap: 8px;
      border-radius: 999px;
      border: 1px solid var(--line);
      background: rgba(255,255,255,0.03);
      color: var(--muted);
    }

    .pill { padding: 9px 12px; font-size: 12px; }
    .chip { padding: 6px 9px; font-size: 11px; }
    .badge, .state-tag { padding: 8px 11px; font-size: 11px; text-transform: uppercase; letter-spacing: 0.12em; font-weight: 700; }

    .dot {
      width: 8px;
      height: 8px;
      border-radius: 999px;
      background: var(--muted-2);
    }

    .pill.live .dot { background: var(--buy); }
    .pill.warn .dot { background: var(--hold); }
    .pill.fail .dot { background: var(--sell); }

    .layout {
      display: grid;
      grid-template-columns: 360px minmax(0, 1fr);
      gap: 16px;
      align-items: start;
    }

    .panel {
      border: 1px solid var(--line);
      border-radius: var(--radius);
      background: linear-gradient(180deg, rgba(23, 28, 35, 0.98), rgba(18, 22, 28, 0.98));
      box-shadow: var(--shadow-soft);
      overflow: hidden;
    }

    .rail { position: sticky; top: 16px; }

    .panel-head, .workspace-block {
      padding: 18px 20px;
    }

    .panel-head {
      display: flex;
      justify-content: space-between;
      align-items: center;
      gap: 12px;
      border-bottom: 1px solid var(--line);
    }

    .panel-head h2, .workspace-header h2 {
      margin: 0;
      font: 700 19px/1.1 var(--display);
      letter-spacing: -0.03em;
    }
    .workspace-kicker {
      margin: 0 0 6px;
      color: var(--muted-2);
      font-size: 11px;
      font-weight: 700;
      letter-spacing: 0.16em;
      text-transform: uppercase;
    }

    .command-rail .panel-head p,
    .command-rail .supporting,
    .run-cta-note {
      font-size: 12px;
    }

    .panel-head p, .workspace-header p, .supporting, .empty-state p, .error-state p, .summary-card p, .decision-column li, .stage-summary, .meta-copy {
      color: var(--muted);
    }

    .meta-copy,
    .recommendation-subline,
    .decision-rationale {
      display: -webkit-box;
      -webkit-box-orient: vertical;
      overflow: hidden;
    }

    .meta-copy {
      min-height: 44px;
      line-clamp: 3;
      -webkit-line-clamp: 3;
    }

    .rail-body, .field-grid, .workspace, .meta-grid, .summary-grid, .symbol-meta-grid, .agent-grid, .data-grid, .trace-list, .stage-list {
      display: grid;
      gap: 14px;
    }

    .rail-body { padding: 18px 20px 20px; }
    .meta-grid, .summary-grid, .symbol-meta-grid, .agent-grid, .data-grid { grid-template-columns: repeat(2, minmax(0, 1fr)); }

    .block, .summary-card, .stage-card, .agent-card, .data-card, .trace-card, .metric, .symbol-card, .decision-card, .status-box, .empty-state, .error-state {
      border: 1px solid var(--line);
      border-radius: 16px;
      background: linear-gradient(180deg, rgba(255,255,255,0.018), rgba(255,255,255,0.012));
      box-shadow: inset 0 1px 0 rgba(255,255,255,0.012);
    }

    .block, .summary-card, .stage-card, .agent-card, .data-card, .trace-card, .metric, .symbol-card, .decision-card, .status-box, .empty-state, .error-state {
      padding: 16px;
    }

    .block h3, .summary-card h3, .metric h3, .symbol-card h2, .decision-card h2, .stage-card h3, .agent-card h3, .data-card h3 {
      margin: 0 0 8px;
    }

    .eyebrow {
      margin: 0 0 10px;
      color: #bbc6d0;
      font-size: 11px;
      font-weight: 700;
      letter-spacing: 0.16em;
      text-transform: uppercase;
    }

    .field label, .label-row {
      display: flex;
      justify-content: space-between;
      align-items: center;
      gap: 10px;
      margin-bottom: 8px;
      color: #dde4ec;
      font-size: 12px;
      font-weight: 700;
      text-transform: uppercase;
      letter-spacing: 0.04em;
    }

    .hint {
      color: var(--muted);
      font-weight: 400;
      text-transform: none;
      letter-spacing: 0;
      white-space: nowrap;
      overflow: hidden;
      text-overflow: ellipsis;
    }
    .field-label-plain {
      margin-bottom: 8px;
      color: #dde4ec;
      font-size: 12px;
      font-weight: 700;
      text-transform: uppercase;
      letter-spacing: 0.04em;
    }

    input, textarea, button {
      font: inherit;
    }

    input, textarea {
      width: 100%;
      border: 1px solid var(--line);
      border-radius: 12px;
      padding: 12px 14px;
      background: #0f141a;
      color: var(--text);
      outline: none;
      transition: border-color 180ms var(--ease), box-shadow 180ms var(--ease);
    }

    input:focus, textarea:focus {
      border-color: rgba(198, 165, 106, 0.4);
      box-shadow: 0 0 0 3px rgba(198, 165, 106, 0.1);
    }

    textarea {
      min-height: 128px;
      resize: vertical;
      font-family: var(--mono);
      font-size: 12px;
      line-height: 1.55;
    }

    .grid-2, .summary-columns {
      display: grid;
      grid-template-columns: repeat(2, minmax(0, 1fr));
      gap: 12px;
    }

    .checkbox-grid {
      display: grid;
      grid-template-columns: repeat(2, minmax(0, 1fr));
      gap: 10px;
    }

    .choice {
      position: relative;
      display: flex;
      gap: 10px;
      align-items: flex-start;
      min-height: 58px;
      padding: 12px 14px;
      border-radius: 16px;
      border: 1px solid rgba(39, 48, 58, 0.92);
      background: rgba(255,255,255,0.02);
      cursor: pointer;
      transition: border-color 160ms var(--ease), background 160ms var(--ease), transform 160ms var(--ease), box-shadow 160ms var(--ease);
    }

    .choice:hover {
      transform: translateY(-1px);
      border-color: rgba(198, 165, 106, 0.28);
      background: rgba(255,255,255,0.032);
    }

    .choice input { width: 16px; height: 16px; margin-top: 3px; accent-color: #c6a56a; }
    .choice strong { display: block; font-size: 13px; color: var(--text); }
    .choice span { display: none; }
    .choice.active {
      border-color: rgba(198, 165, 106, 0.42);
      background: linear-gradient(180deg, rgba(198, 165, 106, 0.12), rgba(255,255,255,0.02));
      box-shadow: 0 8px 18px rgba(0, 0, 0, 0.16);
    }
    .choice.active strong { color: #f4ede0; }
    .choice.active span { color: #dce3eb; }

    .actions, .tabs, .meta-list {
      display: flex;
      gap: 10px;
      flex-wrap: wrap;
    }

    .actions.primary-actions {
      display: grid;
      grid-template-columns: repeat(3, minmax(0, 1fr));
      gap: 10px;
      align-items: stretch;
    }

    button {
      border-radius: 12px;
      border: 1px solid transparent;
      padding: 12px 14px;
      cursor: pointer;
      transition: transform 160ms var(--ease), opacity 160ms var(--ease), background 160ms var(--ease);
    }

    button:hover:not(:disabled) { transform: translateY(-1px); }
    button:disabled { cursor: not-allowed; opacity: 0.48; }

    .btn-primary {
      color: #12161c;
      background: linear-gradient(135deg, #d8c08f, #c6a56a 62%, #b89459);
      font-weight: 900;
      font-size: 15px;
      min-height: 52px;
      box-shadow: 0 10px 22px rgba(198, 165, 106, 0.18);
    }

    .btn-primary.cta {
      grid-column: 1 / -1;
      min-height: 58px;
      font-size: 16px;
      letter-spacing: 0.02em;
    }

    .btn-secondary, .tab {
      color: var(--text);
      background: rgba(255,255,255,0.02);
      border-color: var(--line);
      min-height: 44px;
      font-weight: 700;
    }

    .btn-secondary:hover:not(:disabled), .tab:hover:not(:disabled) {
      background: rgba(255,255,255,0.032);
      border-color: var(--line-strong);
    }

    .tab.active {
      border-color: rgba(198, 165, 106, 0.45);
      background: rgba(198, 165, 106, 0.12);
      color: #f1e5cf;
    }

    .status-box strong, .metric strong {
      display: block;
      color: var(--text);
    }

    .metric strong {
      margin-top: 10px;
      font: 700 24px/1 var(--display);
      letter-spacing: -0.04em;
      font-variant-numeric: tabular-nums;
    }

    .metric p {
      margin: 0;
      color: var(--muted);
      font-size: 12px;
      letter-spacing: 0.08em;
      text-transform: uppercase;
    }

    .metric.compact {
      padding: 14px;
      min-height: 96px;
    }

    .metric.compact strong {
      margin-top: 8px;
      font-size: 22px;
    }

    .focus-card {
      display: grid;
      gap: 14px;
      padding: 18px;
      border: 1px solid rgba(198, 165, 106, 0.18);
      border-radius: 18px;
      background:
        linear-gradient(180deg, rgba(198, 165, 106, 0.08), rgba(255,255,255,0.014)),
        rgba(23, 28, 35, 0.98);
    }

    .focus-main {
      display: flex;
      justify-content: space-between;
      gap: 16px;
      align-items: start;
    }

    .focus-kicker {
      margin: 0;
      color: #d5c4a1;
      font-size: 11px;
      font-weight: 700;
      letter-spacing: 0.16em;
      text-transform: uppercase;
    }

    .focus-stage {
      margin: 8px 0 0;
      font: 700 clamp(26px, 4vw, 34px)/1 var(--display);
      letter-spacing: -0.04em;
    }

    .focus-summary {
      margin: 8px 0 0;
      color: var(--text);
      font-size: 15px;
      line-height: 1.75;
      max-width: 74ch;
    }

    .focus-meta {
      display: grid;
      grid-template-columns: repeat(4, minmax(0, 1fr));
      gap: 12px;
    }

    .hero-grid {
      display: grid;
      grid-template-columns: 1.2fr 0.8fr;
      gap: 16px;
      align-items: stretch;
    }

    .workspace {
      display: grid;
      gap: 16px;
    }

    .workspace > .panel:first-of-type {
      order: 2;
    }

    .overview-shell {
      display: grid;
      grid-template-rows: minmax(0, auto);
      order: 1;
    }

    .symbol-card,
    .decision-card {
      display: grid;
      gap: 14px;
    }

    .symbol-top, .stage-head, .trace-head, .workspace-header {
      display: flex;
      justify-content: space-between;
      align-items: start;
      gap: 12px;
    }

    .terminal-strip {
      display: grid;
      grid-template-columns: 1.15fr 0.85fr;
      gap: 12px;
      align-items: stretch;
    }

    .terminal-price,
    .terminal-context,
    .recommendation-bar {
      padding: 14px;
      border-radius: 16px;
      border: 1px solid rgba(255,255,255,0.06);
      background: rgba(6, 12, 18, 0.54);
    }

    .terminal-price-label,
    .recommendation-label {
      margin: 0 0 8px;
      color: #d5c4a1;
      font-size: 11px;
      font-weight: 700;
      letter-spacing: 0.16em;
      text-transform: uppercase;
    }

    .terminal-price-value {
      margin: 0;
      font: 700 clamp(40px, 6vw, 48px)/0.95 var(--display);
      letter-spacing: -0.05em;
      font-variant-numeric: tabular-nums;
    }

    .terminal-price-change {
      margin-top: 8px;
      width: fit-content;
      padding: 8px 12px;
      border-radius: 999px;
      border: 1px solid rgba(255,255,255,0.08);
      font-size: 12px;
      font-weight: 700;
      letter-spacing: 0.08em;
      font-variant-numeric: tabular-nums;
      display: inline-flex;
      align-items: center;
      gap: 6px;
    }

    .terminal-price-change.up {
      color: #ffe1e1;
      background: rgba(213,143,143,0.22);
      border-color: rgba(213,143,143,0.45);
    }

    .terminal-price-change.down {
      color: #dcfce7;
      background: rgba(34, 197, 94, 0.18);
      border-color: rgba(34, 197, 94, 0.38);
    }

    .terminal-price-change.flat {
      color: #f0e0c1;
      background: rgba(208,176,127,0.12);
      border-color: rgba(208,176,127,0.28);
    }

    .terminal-context-grid,
    .recommendation-meta,
    .summary-strip {
      display: grid;
      grid-template-columns: repeat(2, minmax(0, 1fr));
      gap: 10px;
    }

    .terminal-context-item,
    .recommendation-meta-item,
    .summary-strip-item {
      padding: 10px 12px;
      border-radius: 12px;
      border: 1px solid rgba(255,255,255,0.05);
      background: rgba(255,255,255,0.025);
    }

    .terminal-context-item span,
    .recommendation-meta-item span,
    .summary-strip-item span {
      display: block;
      color: var(--muted);
      font-size: 11px;
      letter-spacing: 0.08em;
      text-transform: uppercase;
    }

    .terminal-context-item strong,
    .recommendation-meta-item strong,
    .summary-strip-item strong {
      display: block;
      margin-top: 6px;
      color: var(--text);
      font-size: 14px;
      font-weight: 700;
    }

    .symbol-title {
      display: flex;
      flex-wrap: wrap;
      align-items: baseline;
      gap: 10px;
      margin-bottom: 6px;
    }

    .symbol-title h2 {
      font: 700 clamp(30px, 5vw, 44px)/0.95 var(--display);
      letter-spacing: -0.05em;
      margin: 0;
    }

    .symbol-name {
      font-size: 15px;
      color: var(--muted);
      margin: 0;
      min-height: 24px;
    }

    .state-tag.valid { color: #dcefdc; border-color: rgba(134,184,149,0.35); background: rgba(134,184,149,0.12); }
    .state-tag.invalid { color: #f7d7d7; border-color: rgba(213,143,143,0.35); background: rgba(213,143,143,0.14); }
    .state-tag.neutral { color: #e8dfc8; border-color: rgba(208,176,127,0.35); background: rgba(208,176,127,0.14); }

    .symbol-hint {
      padding: 10px 12px;
      border-radius: 12px;
      border: 1px solid rgba(198, 165, 106, 0.18);
      background: rgba(198, 165, 106, 0.08);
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

    .decision-pill.buy, .badge.completed, .recommendation-bar.buy { color: #dcefdc; border-color: rgba(134,184,149,0.35); background: rgba(134,184,149,0.12); }
    .decision-pill.sell, .badge.failed, .recommendation-bar.sell { color: #f7d7d7; border-color: rgba(213,143,143,0.35); background: rgba(213,143,143,0.14); }
    .decision-pill.hold, .badge.running, .recommendation-bar.hold { color: #f2e4c8; border-color: rgba(208,176,127,0.35); background: rgba(208,176,127,0.14); }
    .badge.pending { color: var(--muted); }

    .decision-pill {
      width: fit-content;
      padding: 10px 14px;
      border-radius: 999px;
      border: 1px solid var(--line);
      background: rgba(255,255,255,0.03);
      font: 700 12px/1 var(--sans);
      text-transform: uppercase;
      letter-spacing: 0.14em;
      margin-bottom: 12px;
    }

    .recommendation-bar {
      display: grid;
      gap: 12px;
    }

    .recommendation-main {
      display: flex;
      justify-content: space-between;
      gap: 12px;
      align-items: start;
    }

    .recommendation-action {
      margin: 0;
      font: 700 clamp(24px, 4vw, 34px)/0.98 var(--display);
      letter-spacing: -0.04em;
    }

    .recommendation-subline {
      margin: 6px 0 0;
      color: var(--muted);
      font-size: 14px;
      min-height: 48px;
      line-clamp: 3;
      -webkit-line-clamp: 3;
    }

    .confidence-pill {
      padding: 8px 10px;
      border-radius: 999px;
      border: 1px solid rgba(255,255,255,0.08);
      background: rgba(255,255,255,0.04);
      color: #f0e4cb;
      font-size: 11px;
      font-weight: 700;
      letter-spacing: 0.14em;
      text-transform: uppercase;
      white-space: nowrap;
    }

    .summary-strip {
      margin-top: 14px;
      grid-template-columns: repeat(4, minmax(0, 1fr));
    }

    .summary-strip-item {
      min-height: 74px;
    }

    .summary-strip-item strong {
      font-variant-numeric: tabular-nums;
    }

    .progress-stepper {
      display: none;
      grid-template-columns: repeat(5, minmax(0, 1fr));
      gap: 10px;
      margin-top: 14px;
    }

    .progress-step {
      padding: 10px 12px;
      border-radius: 12px;
      border: 1px solid rgba(255,255,255,0.05);
      background: rgba(255,255,255,0.025);
      color: var(--muted);
    }

    .progress-step.active {
      border-color: rgba(79, 142, 247, 0.32);
      background: rgba(79, 142, 247, 0.12);
      color: #dbe8ff;
    }

    .progress-step.completed {
      border-color: rgba(34, 197, 94, 0.28);
      background: rgba(34, 197, 94, 0.12);
      color: #dcfce7;
    }

    .progress-step span {
      display: block;
      font-size: 11px;
      letter-spacing: 0.08em;
      text-transform: uppercase;
    }

    .progress-step strong {
      display: block;
      margin-top: 6px;
      font-size: 13px;
    }

    .symbol-facts {
      display: flex;
      flex-wrap: wrap;
      gap: 8px;
      margin-top: 12px;
    }

    .result-summary-grid,
    .symbol-detail-grid,
    .factor-score-grid {
      display: grid;
      gap: 10px;
    }

    .result-summary-grid,
    .symbol-detail-grid {
      grid-template-columns: repeat(3, minmax(0, 1fr));
    }

    .factor-score-grid {
      grid-template-columns: repeat(4, minmax(0, 1fr));
      margin-top: 12px;
    }

    .result-tile,
    .factor-tile {
      padding: 12px;
      border-radius: 14px;
      border: 1px solid rgba(255,255,255,0.06);
      background: rgba(6, 12, 18, 0.34);
      display: grid;
      gap: 6px;
    }

    .result-tile span,
    .factor-tile span {
      color: var(--muted);
      font-size: 11px;
      letter-spacing: 0.08em;
      text-transform: uppercase;
    }

    .result-tile strong,
    .factor-tile strong {
      font-size: 16px;
      color: var(--text);
      font-weight: 700;
      font-variant-numeric: tabular-nums;
    }

    .factor-tile strong {
      font-size: 20px;
    }

    .process-shell {
      border: 1px solid rgba(255,255,255,0.06);
      border-radius: 16px;
      background: rgba(10, 16, 24, 0.54);
      overflow: hidden;
    }

    .process-shell > summary {
      list-style: none;
      padding: 16px 18px;
      cursor: pointer;
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 12px;
      min-width: 0;
    }

    .process-shell > summary::-webkit-details-marker {
      display: none;
    }

    .process-shell[open] > summary {
      border-bottom: 1px solid rgba(255,255,255,0.05);
    }

    .process-shell summary strong {
      display: block;
      font-size: 15px;
    }

    .process-shell summary span {
      display: block;
      color: var(--muted);
      font-size: 12px;
      line-height: 1.45;
      overflow-wrap: anywhere;
    }
    .process-shell summary > div {
      min-width: 0;
    }
    .process-summary-meta {
      display: flex;
      align-items: center;
      gap: 8px;
      flex-wrap: wrap;
      justify-content: flex-end;
      flex-shrink: 0;
    }
    .process-summary-meta .chip {
      max-width: 180px;
      overflow: hidden;
      text-overflow: ellipsis;
      white-space: nowrap;
    }

    .workflow-shell {
      padding: 0 0 18px;
    }

    .fact-pill {
      display: inline-flex;
      align-items: center;
      min-height: 30px;
      padding: 0 10px;
      border-radius: 999px;
      border: 1px solid rgba(255,255,255,0.08);
      background: rgba(255,255,255,0.03);
      color: #d6dee8;
      font-size: 12px;
      font-weight: 700;
    }

    .localized-error {
      text-align: left;
      place-content: stretch;
      gap: 12px;
      padding: 16px;
      border-radius: 16px;
      border: 1px solid rgba(213,143,143,0.28);
      background: rgba(213,143,143,0.10);
    }

    .localized-error h3 {
      margin: 0;
    }

    .localized-error details {
      margin-top: 0;
    }

    .decision-rationale {
      margin: 0 0 14px;
      line-height: 1.78;
      color: var(--text);
      font-size: 15px;
      max-width: 68ch;
      min-height: 54px;
      line-clamp: 3;
      -webkit-line-clamp: 3;
    }

    .symbol-meta-grid .metric,
    .recommendation-meta-item,
    .terminal-context-item {
      min-height: 78px;
    }

    #sourceMetaList {
      min-height: 34px;
      align-content: start;
    }

    .decision-column {
      padding: 14px 14px 12px;
      border: 1px solid rgba(255,255,255,0.06);
      border-radius: 14px;
      background: rgba(7, 12, 18, 0.34);
    }

    .decision-column h4 {
      margin: 0 0 8px;
      font-size: 13px;
      text-transform: uppercase;
      letter-spacing: 0.08em;
      color: #d6dde5;
    }

    .decision-column ul {
      margin: 0;
      padding-left: 18px;
    }
    .decision-column.empty ul {
      padding-left: 0;
      list-style: none;
    }

    .panel-view[hidden] { display: none; }

    .stage-card {
      position: relative;
      overflow: hidden;
      display: grid;
      gap: 12px;
    }

    .stage-card::before {
      content: "";
      position: absolute;
      left: 0;
      top: 0;
      bottom: 0;
      width: 3px;
      background: rgba(255,255,255,0.08);
    }

    .stage-card.completed::before { background: var(--buy); }
    .stage-card.running::before { background: var(--hold); }

    .stage-card.pending {
      opacity: 0.88;
    }

    .stage-card details {
      margin-top: 0;
    }

    .stage-card summary {
      list-style: none;
    }

    .stage-card summary::-webkit-details-marker {
      display: none;
    }

    .stage-index {
      margin: 0 0 6px;
      color: #c9d4de;
      font-size: 11px;
      font-weight: 700;
      letter-spacing: 0.14em;
      text-transform: uppercase;
    }

    .stage-summary {
      margin: 6px 0 0;
      line-height: 1.72;
      color: #dce4ec;
      max-width: 74ch;
    }

    .stage-highlights {
      display: grid;
      grid-template-columns: repeat(3, minmax(0, 1fr));
      gap: 10px;
    }

    .stage-highlight {
      padding: 12px;
      border-radius: 14px;
      border: 1px solid rgba(255,255,255,0.06);
      background: rgba(5, 10, 16, 0.45);
      display: grid;
      gap: 6px;
      min-height: 108px;
    }

    .stage-highlight-label {
      margin: 0;
      font-size: 11px;
      letter-spacing: 0.14em;
      text-transform: uppercase;
      color: #e2d4b8;
      font-weight: 700;
    }

    .stage-highlight-text {
      color: #d7e0e8;
      font-size: 13px;
      line-height: 1.6;
    }

    .stage-meta-row {
      display: flex;
      flex-wrap: wrap;
      gap: 8px;
      align-items: center;
    }

    .stage-detail-grid {
      display: grid;
      gap: 10px;
      margin-top: 12px;
    }

    .stage-detail-item {
      padding: 12px;
      border-radius: 12px;
      border: 1px solid rgba(255,255,255,0.06);
      background: rgba(8, 13, 20, 0.56);
    }

    .stage-detail-item h4 {
      margin: 0 0 6px;
      font-size: 12px;
      letter-spacing: 0.08em;
      text-transform: uppercase;
      color: #e2d4b8;
    }

    .stage-detail-item p {
      margin: 0;
      color: var(--muted);
      font-size: 13px;
      line-height: 1.6;
    }

    .rail .block,
    .symbol-card,
    .decision-card {
      background: linear-gradient(180deg, rgba(255,255,255,0.018), rgba(255,255,255,0.01)), var(--panel-elevated);
    }

    .status-box {
      background: linear-gradient(180deg, rgba(198, 165, 106, 0.08), rgba(255,255,255,0.018));
      border-color: rgba(198, 165, 106, 0.22);
    }

    .chip {
      background: rgba(255,255,255,0.03);
      color: #d8dee6;
    }

    .stack-sm {
      display: grid;
      gap: 10px;
    }

    .preset-row, .example-row {
      display: grid;
      grid-template-columns: repeat(3, minmax(0, 1fr));
      gap: 8px;
    }
    .helper-label {
      color: var(--muted-2);
      font-size: 11px;
      font-weight: 700;
      letter-spacing: 0.12em;
      text-transform: uppercase;
    }
    .value-skeleton {
      position: relative;
      overflow: hidden;
      display: inline-flex;
      width: 100%;
      min-height: 16px;
      border-radius: 999px;
      background: rgba(255,255,255,0.04);
    }
    .value-skeleton::after {
      content: "";
      position: absolute;
      inset: 0;
      transform: translateX(-100%);
      background: linear-gradient(90deg, transparent, rgba(255,255,255,0.08), transparent);
      animation: shimmer 1.4s infinite;
    }
    .value-skeleton.short { max-width: 96px; }
    .value-skeleton.medium { max-width: 148px; }
    .value-skeleton.long { max-width: 220px; }
    .signal-muted { color: var(--muted-2); }
    .signal-warn { color: #d9c08d; }
    .signal-risk { color: #d98585; }

    .mini-btn, .ghost-chip {
      display: inline-flex;
      align-items: center;
      justify-content: center;
      min-height: 34px;
      width: 100%;
      padding: 0 12px;
      border-radius: 999px;
      border: 1px solid rgba(39, 48, 58, 0.92);
      background: rgba(255,255,255,0.02);
      color: var(--text);
      font-size: 12px;
      font-weight: 700;
      white-space: nowrap;
      cursor: pointer;
      transition: border-color 160ms var(--ease), background 160ms var(--ease), transform 160ms var(--ease);
    }

    .mini-btn:hover, .ghost-chip:hover {
      border-color: rgba(198, 165, 106, 0.34);
      background: rgba(255,255,255,0.032);
      transform: translateY(-1px);
    }

    .ghost-chip {
      text-decoration: none;
    }

    .mini-btn strong {
      color: #f1e5cf;
    }

    .advanced-panel {
      border: 1px solid rgba(39, 48, 58, 0.92);
      border-radius: 16px;
      background: rgba(15, 20, 26, 0.78);
      overflow: hidden;
    }

    .advanced-panel summary {
      list-style: none;
      display: grid;
      grid-template-columns: minmax(0, 1fr) auto;
      align-items: center;
      gap: 12px;
      padding: 16px;
      cursor: pointer;
      min-width: 0;
    }

    .advanced-panel summary::-webkit-details-marker {
      display: none;
    }

    .advanced-panel .summary-copy strong {
      display: inline-flex;
      align-items: center;
      min-height: 28px;
      margin-bottom: 4px;
      color: #f3f5f7;
      font-size: 13px;
    }

    .advanced-panel .summary-copy span {
      color: var(--muted);
      font-size: 12px;
      line-height: 1.45;
    }

    .advanced-badge {
      display: inline-flex;
      align-items: center;
      justify-content: center;
      min-width: 52px;
      padding: 6px 10px;
      border-radius: 999px;
      border: 1px solid rgba(198, 165, 106, 0.24);
      background: rgba(198, 165, 106, 0.1);
      color: #f1e5cf;
      font-size: 11px;
      font-weight: 700;
      letter-spacing: 0.08em;
      text-transform: uppercase;
    }

    .advanced-body {
      padding: 0 16px 16px;
      border-top: 1px solid rgba(39, 48, 58, 0.92);
    }

    .run-cta-note {
      margin: 0;
      color: var(--muted);
      font-size: 12px;
      line-height: 1.5;
    }

    .cta-caption {
      display: block;
      margin-top: 4px;
      color: rgba(18, 22, 28, 0.76);
      font-size: 12px;
      font-weight: 700;
      letter-spacing: 0;
      text-transform: none;
    }

    .example-grid {
      display: grid;
      gap: 14px;
      grid-template-columns: repeat(2, minmax(0, 1fr));
    }

    .guide-card {
      padding: 16px;
      border-radius: 16px;
      border: 1px solid rgba(39, 48, 58, 0.92);
      background: linear-gradient(180deg, rgba(255,255,255,0.018), rgba(255,255,255,0.012));
      text-align: left;
    }

    .guide-card h3 {
      margin: 0 0 6px;
      font-size: 16px;
    }

    .guide-card p {
      margin: 0;
      color: var(--muted);
      font-size: 13px;
      line-height: 1.6;
    }

    .flow-preview {
      display: grid;
      gap: 10px;
      margin-top: 14px;
    }

    .flow-step {
      display: grid;
      grid-template-columns: 28px 1fr;
      gap: 12px;
      align-items: start;
      padding: 12px;
      border-radius: 14px;
      border: 1px solid rgba(39, 48, 58, 0.92);
      background: rgba(255,255,255,0.018);
    }

    .flow-step-index {
      width: 28px;
      height: 28px;
      border-radius: 999px;
      display: grid;
      place-items: center;
      background: rgba(198, 165, 106, 0.16);
      color: #f1e5cf;
      font: 700 12px/1 var(--mono);
    }

    .flow-step strong {
      display: block;
      margin-bottom: 4px;
      color: #f3f5f7;
      font-size: 13px;
    }

    .flow-step span {
      color: var(--muted);
      font-size: 12px;
      line-height: 1.5;
    }

    .inline-diagram {
      display: grid;
      gap: 8px;
      margin-top: 12px;
      padding: 14px;
      border-radius: 14px;
      border: 1px dashed rgba(198, 165, 106, 0.24);
      background: rgba(198, 165, 106, 0.05);
    }

    .diagram-row {
      display: flex;
      align-items: center;
      gap: 8px;
      flex-wrap: wrap;
    }

    .diagram-node {
      padding: 6px 10px;
      border-radius: 999px;
      background: rgba(7, 16, 25, 0.72);
      border: 1px solid rgba(255,255,255,0.08);
      color: #edf3f8;
      font-size: 11px;
      font-weight: 700;
    }

    .diagram-arrow {
      color: #c9ac73;
      font-size: 12px;
      letter-spacing: 0.08em;
      text-transform: uppercase;
    }

    .muted-note {
      color: var(--muted);
      font-size: 12px;
      line-height: 1.5;
    }

    details { margin-top: 12px; }
    details summary { cursor: pointer; color: #dbe3eb; font-size: 12px; font-weight: 700; text-transform: uppercase; letter-spacing: 0.08em; }

    .workspace-tabs {
      gap: 8px;
    }

    .terminal-empty {
      min-height: 150px;
    }

    .compact-empty-grid {
      grid-template-columns: repeat(2, minmax(0, 1fr));
    }

    .empty-state, .error-state {
      min-height: 180px;
      display: grid;
      place-content: center;
      text-align: center;
      gap: 8px;
    }

    .trace-card { padding: 0; overflow: hidden; }
    .trace-head { padding: 14px 16px; border-bottom: 1px solid var(--line); }

    .workspace-header {
      margin-bottom: 14px;
    }

    .overview-shell {
      display: grid;
      grid-template-columns: 1.2fr 0.8fr;
      grid-template-rows: minmax(0, auto);
      gap: 16px;
      align-items: stretch;
    }

    .overview-card {
      min-height: 100%;
    }

    .overview-card-head {
      display: flex;
      align-items: center;
      justify-content: space-between;
      min-height: 20px;
    }

    @media (max-width: 720px) {
      .shell { width: min(100% - 16px, 1480px); }
      .meta-grid, .summary-grid, .symbol-meta-grid, .agent-grid, .data-grid, .checkbox-grid, .grid-2, .summary-columns, .terminal-strip, .terminal-context-grid, .recommendation-meta, .focus-meta, .preset-row, .example-row, .actions.primary-actions, .result-summary-grid, .symbol-detail-grid, .factor-score-grid { grid-template-columns: 1fr; }
      .stage-highlights { grid-template-columns: 1fr; }
      .topbar, .panel-head, .rail-body, .workspace-block { padding-left: 14px; padding-right: 14px; }
      .status-strip { justify-content: flex-start; }
      .recommendation-main, .symbol-top, .stage-head, .trace-head, .workspace-header { flex-direction: column; align-items: stretch; }
      .confidence-pill, .decision-pill, .terminal-price-change { width: fit-content; }
    }
  </style>
</head>
<body>
  <div class="shell">
    <div class="topbar">
      <div class="brand">
        <div class="brand-mark">TA</div>
        <div class="brand-copy">
          <h1>TradingAgents 研究台</h1>
          <p>发起分析是辅助动作，结果阅读才是主任务。</p>
        </div>
      </div>
      <div class="topbar-nav-wrap">
        <nav class="topbar-nav">
          <a class="nav-action" href="/">返回首页</a>
          <a class="nav-action" href="/history">历史记录 / 查看历史研究</a>
          <button class="nav-action" id="developerToggleBtn" type="button">开发者视图</button>
          <div class="nav-meta pill warn" id="servicePill"><span class="dot"></span><span id="servicePillText">服务状态未知</span></div>
          <div class="nav-meta"><span class="dot"></span><span>左侧发起分析，右侧优先阅读结果</span></div>
        </nav>
      </div>
    </div>

    <div class="layout">
      <aside class="panel rail command-rail">
        <div class="panel-head">
          <div>
            <h2>发起分析</h2>
            <p>重新输入代码是辅助入口，建议优先从首页关注池或推荐列表进入结果页。</p>
          </div>
        </div>
        <div class="rail-body">
          <div class="block stack-sm">
            <div>
              <h3>研究标的</h3>
              <p class="supporting">输入 ticker 与日期，作为手动发起分析的补充入口。</p>
            </div>
            <div class="grid-2">
              <div class="field">
                <div class="field-label-plain">股票代码</div>
                <input id="ticker" name="ticker" value="NVDA" autocomplete="off" required />
              </div>
              <div class="field">
                <div class="field-label-plain">分析日期</div>
                <input id="date" name="date" type="date" required />
              </div>
            </div>
            <div class="helper-label">热门分析</div>
            <div class="example-row">
              <button class="mini-btn" type="button" data-example-ticker="NVDA">NVDA 示例</button>
              <button class="mini-btn" type="button" data-example-ticker="TSLA">TSLA 示例</button>
              <button class="mini-btn" type="button" data-example-ticker="600519.SH">600519.SH</button>
            </div>
          </div>

          <form id="runForm" class="field-grid">
            <div class="block stack-sm">
              <div class="label-row">
                <span>分析视角</span>
                <span class="hint" id="analystCount">已选 0 项</span>
              </div>
              <div class="checkbox-grid">
                <label class="choice"><input type="checkbox" name="analyst" value="market" checked /><div><strong>市场分析</strong><span>价格趋势、技术指标、A 股板块与资金信号。</span></div></label>
                <label class="choice"><input type="checkbox" name="analyst" value="news" checked /><div><strong>新闻事件</strong><span>新闻、宏观催化与事件脉冲。</span></div></label>
                <label class="choice"><input type="checkbox" name="analyst" value="social" /><div><strong>社媒情绪</strong><span>话题热度、情绪偏向与短线催化。</span></div></label>
                <label class="choice"><input type="checkbox" name="analyst" value="fundamentals" /><div><strong>基本面</strong><span>财务质量、行业位置与机构补充信息。</span></div></label>
              </div>
              <div class="preset-row">
                <button class="mini-btn" type="button" data-preset="fast">快速扫描</button>
                <button class="mini-btn" type="button" data-preset="balanced">平衡研究</button>
                <button class="mini-btn" type="button" data-preset="deep">深度研究</button>
              </div>
            </div>

            <details class="advanced-panel">
              <summary>
                <div class="summary-copy">
                  <strong>基础配置</strong>
                  <span>模型环境、运行配置与高级项默认折叠，需要时再展开。</span>
                </div>
                <span class="advanced-badge">基础</span>
              </summary>
              <div class="advanced-body stack-sm">
                <div class="meta-grid">
                  <div class="metric"><p>模型提供方</p><strong id="providerValue">—</strong></div>
                  <div class="metric"><p>深度 / 快速模型</p><strong id="modelValue">—</strong></div>
                </div>
              </div>
            </details>

            <details class="advanced-panel" id="advancedPanel">
              <summary>
                <div class="summary-copy">
                  <strong>高级设置</strong>
                  <span>仅在需要覆盖默认轮次或传入额外参数时展开。普通使用可忽略。</span>
                </div>
                <span class="advanced-badge">JSON</span>
              </summary>
              <div class="advanced-body stack-sm">
                <textarea id="config" spellcheck="false">{
  "max_debate_rounds": 1,
  "max_risk_discuss_rounds": 1
}</textarea>
                <p class="supporting" id="jsonState">可选。用于覆盖默认配置。</p>
              </div>
            </details>

            <div class="actions primary-actions">
              <button class="btn-secondary" id="validateBtn" type="button">校验</button>
              <button class="btn-secondary" id="healthBtn" type="button">状态</button>
              <button class="btn-secondary" id="resetBtn" type="button">重置</button>
              <button class="btn-primary cta" id="runBtn" type="submit" disabled>
                开始分析
                <span class="cta-caption">生成结论后，右侧优先显示完整结果。</span>
              </button>
            </div>
            <p class="run-cta-note">默认只保留基础入口；运行配置与 JSON 保持折叠，不抢首屏视觉。</p>
          </form>

          <div class="status-box">
            <strong id="statusTitle">待开始</strong>
            <p id="statusText">完成校验后将在右侧展示标的信息、综合建议与风险摘要。</p>
          </div>
        </div>
      </aside>

      <main class="workspace">
        <section class="panel">
          <div class="workspace-block">
            <div class="workspace-header">
              <div>
                <p class="workspace-kicker">过程降级区</p>
                <h2>过程状态</h2>
                <p>过程用于复核，不再与结果区争夺主视觉。</p>
              </div>
            </div>
            <article class="focus-card">
              <div class="focus-main">
                <div>
                  <p class="focus-kicker">当前状态</p>
                  <h3 class="focus-stage" id="currentStageName">待开始</h3>
                  <p class="focus-summary" id="currentStageSummary">先确认标的，再把结果中心填充完整。</p>
                </div>
                <span class="badge pending" id="currentStageBadge">待开始</span>
              </div>
              <div class="summary-strip" id="summaryStrip">
                <div class="summary-strip-item"><span>分析阶段</span><strong id="summaryStageValue">1 / 5</strong></div>
                <div class="summary-strip-item"><span>当前状态</span><strong id="summaryStatusValue">待开始</strong></div>
                <div class="summary-strip-item"><span>分析视角</span><strong id="summaryAnalystValue">0 项</strong></div>
                <div class="summary-strip-item"><span>置信度</span><strong id="summaryConfidenceValue">MEDIUM</strong></div>
              </div>
              <div class="progress-stepper" id="progressStepper">
                <div class="progress-step active"><span>步骤 1</span><strong>标的确认</strong></div>
                <div class="progress-step"><span>步骤 2</span><strong>信息采集</strong></div>
                <div class="progress-step"><span>步骤 3</span><strong>研究辩论</strong></div>
                <div class="progress-step"><span>步骤 4</span><strong>风险讨论</strong></div>
                <div class="progress-step"><span>步骤 5</span><strong>组合决策</strong></div>
              </div>
              <div class="focus-meta">
                <div class="metric compact"><p>阶段进度</p><strong id="stageProgressValue">0 / 5</strong></div>
                <div class="metric compact"><p>跟踪步数</p><strong id="traceStepsValue">0</strong></div>
                <div class="metric compact"><p>分析视角</p><strong id="enabledAnalystsValue">0</strong></div>
                <div class="metric compact"><p>耗时</p><strong id="durationValue">—</strong></div>
              </div>
            </article>
          </div>
        </section>

        <section class="overview-shell hero-grid">
          <article class="symbol-card overview-card">
            <div class="overview-card-head">
              <p class="eyebrow">行情信息卡</p>
            </div>
            <div class="symbol-top">
              <div>
                <div class="symbol-title">
                  <h2 id="symbolTicker">—</h2>
                  <span class="state-tag neutral" id="symbolState">未校验</span>
                </div>
                <p class="symbol-name" id="symbolName">完成校验后显示公司名称与市场信息</p>
                <p class="meta-copy" id="symbolSummary">这里固定展示公司名称、市场、交易所、板块、当前价、涨跌幅与支撑阻力位。</p>
                <div class="symbol-hint" id="symbolHint">手动输入仅作为辅助入口，更推荐从首页关注池、推荐区或历史纪要进入详情阅读。</div>
              </div>
            </div>
            <div class="terminal-strip">
              <div class="terminal-price">
                <p class="terminal-price-label">行情快照</p>
                <p class="terminal-price-value" id="symbolPrice">—</p>
                <div class="terminal-price-change flat" id="symbolChange">等待行情</div>
              </div>
              <div class="terminal-context">
                <div class="terminal-context-grid" id="terminalContextGrid">
                  <div class="terminal-context-item"><span>交易所</span><strong>—</strong></div>
                  <div class="terminal-context-item"><span>板块</span><strong>—</strong></div>
                  <div class="terminal-context-item"><span>市场</span><strong>—</strong></div>
                  <div class="terminal-context-item"><span>更新时间</span><strong>—</strong></div>
                </div>
              </div>
            </div>
            <div class="symbol-detail-grid" id="symbolDetailGrid">
              <div class="result-tile"><span>公司名称</span><strong id="companyMetaValue">待校验</strong></div>
              <div class="result-tile"><span>所属板块</span><strong id="boardMetaValue">—</strong></div>
              <div class="result-tile"><span>行情状态</span><strong id="quoteStateValue">数据不足</strong></div>
              <div class="result-tile"><span>市场 / 交易所</span><strong id="marketMetaValue">—</strong></div>
              <div class="result-tile"><span>支撑位</span><strong id="supportLevelValue">待生成</strong></div>
              <div class="result-tile"><span>阻力位</span><strong id="resistanceLevelValue">待生成</strong></div>
            </div>
            <div class="symbol-facts" id="symbolFacts">
              <span class="fact-pill">NMS</span>
              <span class="fact-pill">Technology</span>
              <span class="fact-pill">Semiconductors</span>
              <span class="fact-pill">USD</span>
            </div>
            <div class="meta-list" id="sourceMetaList"></div>
            <div class="actions" style="margin-top: 12px;">
              <a class="btn-secondary" id="detailLink" href="#" target="_blank" rel="noreferrer" style="text-decoration:none;pointer-events:none;opacity:.5;">查看完整分析</a>
            </div>
          </article>

          <article class="decision-card overview-card">
            <div class="overview-card-head">
              <p class="eyebrow">结果中心</p>
            </div>
            <div class="recommendation-bar" id="recommendationBar">
              <div class="recommendation-main">
                <div>
                  <p class="recommendation-label">综合建议</p>
                  <h2 class="recommendation-action" id="recommendationAction">等待建议</h2>
                  <p class="recommendation-subline" id="recommendationSubline">运行完成后，这里优先给出推荐动作、核心理由与主要风险。</p>
                </div>
                <span class="confidence-pill" id="confidencePill">置信等级 —</span>
              </div>
              <div class="recommendation-meta" id="recommendationMeta">
                <div class="recommendation-meta-item"><span>综合建议</span><strong>待运行</strong></div>
                <div class="recommendation-meta-item"><span>适用周期</span><strong>—</strong></div>
                <div class="recommendation-meta-item"><span>当前状态</span><strong>待开始</strong></div>
              </div>
            </div>
            <div class="decision-pill" id="decisionPill">待运行</div>
            <p class="decision-rationale" id="summaryDecision">当前还没有生成建议，完成分析后将在这里集中阅读结论。</p>
            <div class="result-summary-grid">
              <div class="result-tile"><span>风险等级</span><strong id="riskLevelValue">数据不足</strong></div>
              <div class="result-tile"><span>推荐动作</span><strong id="actionValue">继续跟踪</strong></div>
              <div class="result-tile"><span>更新时间</span><strong id="resultUpdatedAt">待分析</strong></div>
            </div>
            <div class="factor-score-grid" id="factorScoreGrid">
              <div class="factor-tile"><span>综合评分</span><strong id="overallScoreValue">50</strong></div>
              <div class="factor-tile"><span>趋势</span><strong id="trendScoreValue">50</strong></div>
              <div class="factor-tile"><span>风险</span><strong id="riskScoreValue">50</strong></div>
              <div class="factor-tile"><span>情绪 / 事件</span><strong id="eventScoreValue">50</strong></div>
            </div>
            <div class="summary-columns" id="decisionList">
              <div class="decision-column empty"><h4>建议依据</h4><ul><li class="supporting">完成分析后展示。</li></ul></div>
              <div class="decision-column empty"><h4>主要风险</h4><ul><li class="supporting">完成分析后展示。</li></ul></div>
            </div>
          </article>
        </section>

        <section class="panel">
          <details class="process-shell">
            <summary>
              <div>
                <strong>查看过程</strong>
                <span id="processSummaryText">当前阶段: 待开始</span>
              </div>
              <div class="process-summary-meta">
                <span class="chip" id="processSummaryStage">待开始</span>
                <span class="chip" id="processSummaryProgress">0 / 5</span>
              </div>
            </summary>
            <div class="workspace-block workflow-shell">
              <div class="workspace-header">
                <div class="tabs workspace-tabs">
                  <button class="tab active" type="button" data-panel="stagesPanel">按阶段</button>
                  <button class="tab" type="button" data-panel="agentsPanel">按角色</button>
                  <button class="tab" type="button" data-panel="dataPanel">数据流</button>
                  <button class="tab" type="button" data-panel="tracePanel">执行跟踪</button>
                  <button class="tab" id="rawTabBtn" type="button" data-panel="rawPanel" hidden>原始载荷</button>
                </div>
              </div>

              <div class="panel-view" id="stagesPanel">
                <div class="stage-list" id="stagesView">
                  <div class="empty-state terminal-empty">
                    <div class="example-grid compact-empty-grid">
                      <article class="guide-card">
                        <h3>流程尚未开始</h3>
                        <p>先校验标的，再启动研究。</p>
                      </article>
                      <article class="guide-card">
                        <h3>运行后显示什么</h3>
                        <p>运行后显示真实阶段卡片。</p>
                      </article>
                    </div>
                  </div>
                </div>
              </div>

              <div class="panel-view" id="agentsPanel" hidden>
                <div class="agent-grid" id="agentsView">
                  <div class="empty-state"><h3>暂无角色输出</h3><p>运行后按角色查看。</p></div>
                </div>
              </div>

              <div class="panel-view" id="dataPanel" hidden>
                <div class="data-grid" id="dataView">
                  <div class="empty-state"><h3>暂无数据流</h3><p>运行后显示来源与去向。</p></div>
                </div>
              </div>

              <div class="panel-view" id="tracePanel" hidden>
                <div class="trace-list" id="traceView">
                  <div class="empty-state"><h3>暂无执行跟踪</h3><p>运行后显示节点轨迹。</p></div>
                </div>
              </div>

              <div class="panel-view" id="rawPanel" hidden>
                <pre class="raw-output" id="rawOutput">等待运行。</pre>
              </div>
            </div>
          </details>
        </section>
      </main>
    </div>
  </div>

  <script>
    const DEFAULT_CONFIG = `{
  "max_debate_rounds": 1,
  "max_risk_discuss_rounds": 1
}`;

    const form = document.getElementById("runForm");
    const tickerEl = document.getElementById("ticker");
    const dateEl = document.getElementById("date");
    const configEl = document.getElementById("config");
    const validateBtn = document.getElementById("validateBtn");
    const runBtn = document.getElementById("runBtn");
    const healthBtn = document.getElementById("healthBtn");
    const resetBtn = document.getElementById("resetBtn");
    const developerToggleBtn = document.getElementById("developerToggleBtn");
    const advancedPanelEl = document.getElementById("advancedPanel");
    const servicePill = document.getElementById("servicePill");
    const servicePillText = document.getElementById("servicePillText");
    const analystCountEl = document.getElementById("analystCount");
    const jsonStateEl = document.getElementById("jsonState");
    const statusTitleEl = document.getElementById("statusTitle");
    const statusTextEl = document.getElementById("statusText");
    const symbolTickerEl = document.getElementById("symbolTicker");
    const symbolNameEl = document.getElementById("symbolName");
    const symbolStateEl = document.getElementById("symbolState");
    const symbolSummaryEl = document.getElementById("symbolSummary");
    const symbolHintEl = document.getElementById("symbolHint");
    const symbolFactsEl = document.getElementById("symbolFacts");
    const symbolPriceEl = document.getElementById("symbolPrice");
    const symbolChangeEl = document.getElementById("symbolChange");
    const sourceMetaListEl = document.getElementById("sourceMetaList");
    const detailLinkEl = document.getElementById("detailLink");
    const terminalContextGridEl = document.getElementById("terminalContextGrid");
    const companyMetaValueEl = document.getElementById("companyMetaValue");
    const boardMetaValueEl = document.getElementById("boardMetaValue");
    const quoteStateValueEl = document.getElementById("quoteStateValue");
    const marketMetaValueEl = document.getElementById("marketMetaValue");
    const supportLevelValueEl = document.getElementById("supportLevelValue");
    const resistanceLevelValueEl = document.getElementById("resistanceLevelValue");
    const decisionPillEl = document.getElementById("decisionPill");
    const summaryDecisionEl = document.getElementById("summaryDecision");
    const decisionListEl = document.getElementById("decisionList");
    const recommendationBarEl = document.getElementById("recommendationBar");
    const recommendationActionEl = document.getElementById("recommendationAction");
    const recommendationSublineEl = document.getElementById("recommendationSubline");
    const confidencePillEl = document.getElementById("confidencePill");
    const recommendationMetaEl = document.getElementById("recommendationMeta");
    const riskLevelValueEl = document.getElementById("riskLevelValue");
    const actionValueEl = document.getElementById("actionValue");
    const resultUpdatedAtEl = document.getElementById("resultUpdatedAt");
    const overallScoreValueEl = document.getElementById("overallScoreValue");
    const trendScoreValueEl = document.getElementById("trendScoreValue");
    const riskScoreValueEl = document.getElementById("riskScoreValue");
    const eventScoreValueEl = document.getElementById("eventScoreValue");
    const providerValueEl = document.getElementById("providerValue");
    const modelValueEl = document.getElementById("modelValue");
    const currentStageNameEl = document.getElementById("currentStageName");
    const currentStageSummaryEl = document.getElementById("currentStageSummary");
    const currentStageBadgeEl = document.getElementById("currentStageBadge");
    const processSummaryTextEl = document.getElementById("processSummaryText");
    const processSummaryStageEl = document.getElementById("processSummaryStage");
    const processSummaryProgressEl = document.getElementById("processSummaryProgress");
    const summaryStageValueEl = document.getElementById("summaryStageValue");
    const summaryStatusValueEl = document.getElementById("summaryStatusValue");
    const summaryAnalystValueEl = document.getElementById("summaryAnalystValue");
    const summaryConfidenceValueEl = document.getElementById("summaryConfidenceValue");
    const progressStepperEl = document.getElementById("progressStepper");
    const stageProgressValueEl = document.getElementById("stageProgressValue");
    const traceStepsValueEl = document.getElementById("traceStepsValue");
    const enabledAnalystsValueEl = document.getElementById("enabledAnalystsValue");
    const durationValueEl = document.getElementById("durationValue");
    const stagesViewEl = document.getElementById("stagesView");
    const agentsViewEl = document.getElementById("agentsView");
    const dataViewEl = document.getElementById("dataView");
    const traceViewEl = document.getElementById("traceView");
    const rawOutputEl = document.getElementById("rawOutput");
    const rawTabBtn = document.getElementById("rawTabBtn");

    let pollTimer = null;
    let developerMode = false;

    async function pollRunStatus(taskId) {
      const res = await fetch(`/run/status/${taskId}`);
      const text = await res.text();
      let data;
      try {
        data = JSON.parse(text);
      } catch {
        throw new Error(text);
      }
      if (!res.ok) throw new Error(data.detail || text);

      if (data.run_meta || data.stages) {
        renderRecommendation(data.decision_summary || { label: "RUNNING", confidence: "medium", rationale: "研究流程进行中。", time_horizon: "短中期" }, data.run_meta || {});
        renderProgress(data.run_meta || {}, data.stages || []);
        renderStages(data.stages || []);
      }
      rawOutputEl.textContent = toJson(data);

      if (data.status === "completed") {
        setDecision(data.decision_summary?.label || data.decision);
        renderSummary(data);
        renderStages(data.stages || []);
        renderAgents(data.node_outputs || []);
        renderDataflows(data.dataflows || []);
        renderTrace(data.trace || []);
        setStatus("研究完成", "研究流程已完成，可按阶段阅读并展开细节。");
        return true;
      }

      if (data.status === "failed") {
        throw new Error(data.error?.detail || "研究失败");
      }

      return false;
    }


    function escapeHtml(value) {
      return String(value ?? "")
        .replaceAll("&", "&amp;")
        .replaceAll("<", "&lt;")
        .replaceAll(">", "&gt;")
        .replaceAll('"', "&quot;");
    }

    function toJson(value) {
      return JSON.stringify(value, null, 2);
    }

    function formatNumber(value, digits = 2) {
      const num = Number(value);
      if (!Number.isFinite(num)) return "—";
      return num.toLocaleString("en-US", {
        minimumFractionDigits: digits,
        maximumFractionDigits: digits,
      });
    }

    function formatTimestamp(value) {
      if (!value) return "—";
      const parsed = new Date(value);
      if (Number.isNaN(parsed.getTime())) return String(value);
      return parsed.toLocaleString("en-US", {
        month: "short",
        day: "numeric",
        year: "numeric",
        hour: "2-digit",
        minute: "2-digit",
      });
    }

    function formatDuration(ms) {
      const num = Number(ms);
      if (!Number.isFinite(num) || num <= 0) return "—";
      if (num < 1000) return `${formatNumber(num, 0)} ms`;
      return `${(num / 1000).toFixed(num >= 10000 ? 0 : 1)} s`;
    }

    function humanizeRunError(message) {
      const text = String(message || "研究失败");
      const normalized = text.toLowerCase();
      if (normalized.includes("api_key") || normalized.includes("api key")) {
        return "模型配置缺失：请在运行配置中设置 API Key。";
      }
      if (normalized.includes("permission denied") && normalized.includes("/data")) {
        return "运行目录没有写入权限：请检查项目数据目录配置。";
      }
      if (normalized.includes("invalid json") || normalized.includes("json")) {
        return "高级设置格式无效：请修正 JSON 后重试。";
      }
      return "研究流程执行失败：请展开技术详情继续排查。";
    }

    function userFacingText(message, fallback = "当前摘要暂不可用") {
      const text = String(message || "").trim();
      const lowered = text.toLowerCase();
      if (!text) return fallback;
      if (["api key", "traceback", "exception", "tradingagents run failed", "status_code", "internal server error"].some((item) => lowered.includes(item))) {
        return fallback;
      }
      return text;
    }

    function scoreValue(summary = {}, key = "overall_score", fallback = 50) {
      const value = key === "overall_score" ? summary[key] : summary.factor_scores?.[key];
      const parsed = Number(value);
      return Number.isFinite(parsed) ? String(parsed) : String(fallback);
    }

    function prettyText(value) {
      if (value === null || value === undefined || value === "") return "无输出。";
      return typeof value === "string" ? value : toJson(value);
    }

    function setStatus(title, text) {
      statusTitleEl.textContent = title;
      statusTextEl.textContent = text;
    }

    function setServiceState(kind, text) {
      servicePill.className = `pill ${kind}`;
      servicePillText.textContent = text;
    }

    function toggleDeveloperMode(force) {
      developerMode = typeof force === "boolean" ? force : !developerMode;
      if (developerToggleBtn) {
        developerToggleBtn.textContent = developerMode ? "隐藏开发者视图" : "开发者视图";
      }
      if (rawTabBtn) {
        rawTabBtn.hidden = !developerMode;
      }
      if (!developerMode && document.getElementById("rawPanel") && !document.getElementById("rawPanel").hidden) {
        activatePanel("stagesPanel");
      }
    }

    function skeleton(size = "medium") {
      return `<span class="value-skeleton ${size}"></span>`;
    }

    function renderIdleResultState() {
      recommendationActionEl.textContent = "等待建议";
      recommendationSublineEl.innerHTML = skeleton("long");
      confidencePillEl.textContent = "置信等级 —";
      recommendationMetaEl.innerHTML = `
        <div class="recommendation-meta-item"><span>综合建议</span><strong>${skeleton("short")}</strong></div>
        <div class="recommendation-meta-item"><span>适用周期</span><strong>${skeleton("short")}</strong></div>
        <div class="recommendation-meta-item"><span>当前状态</span><strong>${skeleton("short")}</strong></div>
      `;
      summaryDecisionEl.innerHTML = skeleton("long");
      riskLevelValueEl.className = "signal-muted";
      actionValueEl.className = "signal-muted";
      resultUpdatedAtEl.className = "signal-muted";
      riskLevelValueEl.textContent = "等待分析";
      actionValueEl.textContent = "等待分析";
      resultUpdatedAtEl.textContent = "等待分析";
      decisionListEl.innerHTML = `
        <div class="decision-column empty"><h4>建议依据</h4><ul><li class="supporting">完成分析后展示。</li></ul></div>
        <div class="decision-column empty"><h4>主要风险</h4><ul><li class="supporting">完成分析后展示。</li></ul></div>
      `;
    }

    function applySignal(el, value, mode = "warn") {
      const num = Number(value);
      el.classList.remove("signal-muted", "signal-warn", "signal-risk");
      if (!Number.isFinite(num) || num <= 0) {
        el.classList.add("signal-muted");
        return;
      }
      if (mode === "risk") {
        el.classList.add(num >= 70 ? "signal-risk" : "signal-warn");
        return;
      }
      el.classList.add("signal-warn");
    }

    function selectedAnalysts() {
      return [...document.querySelectorAll('input[name="analyst"]:checked')].map((node) => node.value);
    }

    function syncChoiceCards() {
      document.querySelectorAll('.choice').forEach((label) => {
        const input = label.querySelector('input[name="analyst"]');
        label.classList.toggle('active', Boolean(input?.checked));
      });
    }

    function applyPreset(mode) {
      const presets = {
        fast: ["market", "news"],
        balanced: ["market", "news", "fundamentals"],
        deep: ["market", "news", "social", "fundamentals"],
      };
      const enabled = new Set(presets[mode] || presets.balanced);
      document.querySelectorAll('input[name="analyst"]').forEach((input) => {
        input.checked = enabled.has(input.value);
      });
      updateAnalystCount();
      syncChoiceCards();
      setStatus("已切换研究预设", mode === "fast"
        ? "当前为快速扫描：优先市场与新闻。"
        : mode === "deep"
          ? "当前为深度研究：已启用全部分析视角。"
          : "当前为平衡研究：覆盖市场、新闻与基本面。"
      );
    }

    function applyExampleTicker(ticker) {
      tickerEl.value = ticker;
      validatedSymbol = null;
      runBtn.disabled = true;
      renderSymbolCard(null);
      renderStages([]);
      renderIdleResultState();
      setStatus("示例已填入", `已填入 ${ticker}，现在可先校验标的。`);
    }

    function updateAnalystCount() {
      const count = selectedAnalysts().length;
      analystCountEl.textContent = `已选 ${count} 项`;
      enabledAnalystsValueEl.textContent = String(count);
      summaryAnalystValueEl.textContent = `${count} 项`;
      syncChoiceCards();
    }

    function stageLabel(stageId) {
      const mapping = {
        symbol_validation: "标的确认",
        market_intake: "市场与信息采集",
        research_debate: "研究辩论",
        risk_review: "风险讨论",
        portfolio_decision: "组合决策",
        failed: "运行失败",
        idle: "待开始",
      };
      return mapping[stageId] || stageId || "待开始";
    }

    function categoryLabel(category) {
      const mapping = {
        analyst: "分析",
        research: "研究",
        manager: "管理",
        trader: "交易",
        risk: "风控",
      };
      return mapping[category] || category || "角色";
    }

    function analystLabel(value) {
      const mapping = {
        market: "市场分析",
        news: "新闻事件",
        social: "社媒情绪",
        fundamentals: "基本面",
        system: "系统",
        "Bull Researcher": "多头研究员",
        "Bear Researcher": "空头研究员",
        "Research Manager": "研究经理",
        "Aggressive Analyst": "激进视角",
        "Conservative Analyst": "保守视角",
        "Neutral Analyst": "中性视角",
        Trader: "交易员",
        "Portfolio Manager": "组合经理",
        "Market Analyst": "市场分析师",
        "News Analyst": "新闻分析师",
        "Social Media Analyst": "社媒分析师",
        "Fundamentals Analyst": "基本面分析师",
      };
      return mapping[value] || value || "分析视角";
    }

    function statusLabel(status) {
      const mapping = {
        completed: "已完成",
        running: "进行中",
        pending: "未开始",
        failed: "失败",
        idle: "待开始",
      };
      return mapping[String(status || "").toLowerCase()] || String(status || "待开始");
    }

    function decisionBadgeText(label) {
      const normalized = String(label || "READY").toUpperCase();
      if (normalized.includes("BUY")) return "BUY / 增持";
      if (normalized.includes("SELL")) return "SELL / 减持";
      if (normalized.includes("HOLD")) return "HOLD / 观望";
      if (normalized.includes("RUNNING")) return "进行中";
      if (normalized.includes("ERROR")) return "失败";
      return "待运行";
    }

    function parseConfig() {
      const raw = configEl.value.trim();
      if (!raw) {
        jsonStateEl.textContent = "空配置，将使用默认配置。";
        jsonStateEl.className = "supporting";
        return null;
      }
      try {
        const parsed = JSON.parse(raw);
        jsonStateEl.textContent = "JSON 合法，将与默认配置做浅合并。";
        jsonStateEl.className = "supporting";
        return parsed;
      } catch (err) {
        jsonStateEl.textContent = `JSON 无效：${err.message}`;
        jsonStateEl.className = "supporting";
        return Symbol.for("invalid-json");
      }
    }

    function recommendationLabel(label) {
      const normalized = String(label || "READY").toUpperCase();
      if (normalized.includes("BUY")) return "建议增持";
      if (normalized.includes("SELL")) return "建议减持";
      if (normalized.includes("HOLD")) return "建议观望";
      if (normalized.includes("RUNNING")) return "研究进行中";
      if (normalized.includes("ERROR")) return "建议生成失败";
      return "等待建议";
    }

    function setDecision(value) {
      const label = String(value || "READY").toUpperCase();
      decisionPillEl.textContent = decisionBadgeText(label);
      decisionPillEl.className = "decision-pill";
      recommendationBarEl.className = "recommendation-bar";
      if (label.includes("BUY")) {
        decisionPillEl.classList.add("buy");
        recommendationBarEl.classList.add("buy");
      } else if (label.includes("SELL")) {
        decisionPillEl.classList.add("sell");
        recommendationBarEl.classList.add("sell");
      } else if (label.includes("HOLD")) {
        decisionPillEl.classList.add("hold");
        recommendationBarEl.classList.add("hold");
      }
      recommendationActionEl.textContent = recommendationLabel(label);
    }

    function renderSymbolCard(symbol = null, extras = {}) {
      const sources = extras?.symbol_sources || {};
      const marketContext = extras?.market_context || {};
      const normalizedTicker = symbol?.normalized_symbol || symbol?.ticker || "";
      if (!symbol) {
        symbolTickerEl.textContent = "—";
        symbolNameEl.textContent = "完成校验后显示公司名称与市场信息";
        symbolSummaryEl.innerHTML = skeleton("long");
        symbolHintEl.textContent = "手动输入仅作为辅助入口，更推荐从首页关注池、推荐区或历史纪要进入结果页。";
        symbolHintEl.className = "symbol-hint";
        symbolStateEl.textContent = "未校验";
        symbolStateEl.className = "state-tag neutral";
        symbolPriceEl.textContent = "—";
        symbolChangeEl.textContent = "暂无可用行情摘要";
        symbolChangeEl.className = "terminal-price-change flat";
        companyMetaValueEl.innerHTML = skeleton("medium");
        boardMetaValueEl.innerHTML = skeleton("short");
        quoteStateValueEl.textContent = "等待分析";
        marketMetaValueEl.innerHTML = skeleton("medium");
        supportLevelValueEl.innerHTML = skeleton("short");
        resistanceLevelValueEl.innerHTML = skeleton("short");
        sourceMetaListEl.innerHTML = '<span class="chip">先校验后展示公司、市场与来源信息</span><span class="chip">A 股会提示推荐后缀与增强状态</span>';
        detailLinkEl.href = "#";
        detailLinkEl.style.pointerEvents = "none";
        detailLinkEl.style.opacity = ".5";
      } else {
        symbolTickerEl.textContent = symbol.ticker || "—";
        symbolNameEl.textContent = [symbol.name_zh, symbol.name_en].filter(Boolean).join(" / ") || symbol.ticker || "—";
        symbolSummaryEl.textContent = userFacingText(symbol.summary || (symbol.valid ? "标的已确认，可以进入分析阶段。" : "无法识别该股票代码。"), "当前摘要暂不可用");
        const hintParts = [symbol.hint_message, symbol.normalization_note].filter(Boolean);
        if (symbol.valid) {
          symbolHintEl.textContent = hintParts.length
            ? hintParts.join(" ")
            : `已完成标的校验。当前使用 ${symbol.normalized_symbol || symbol.ticker || "原始代码"} 拉取数据。`;
          symbolHintEl.className = "symbol-hint success";
        } else {
          symbolHintEl.textContent = hintParts.length
            ? hintParts.join(" ")
            : (symbol.error_message || "无法识别该股票代码。");
          symbolHintEl.className = "symbol-hint error";
        }
        symbolStateEl.textContent = symbol.valid ? "有效" : "无效";
        symbolStateEl.className = `state-tag ${symbol.valid ? "valid" : "invalid"}`;
        symbolPriceEl.textContent = symbol.latest_price != null ? `${formatNumber(symbol.latest_price, 2)} ${symbol.currency || ""}`.trim() : "—";
        const change = Number(symbol.change_percent);
        const hasChange = Number.isFinite(change);
        const directionIcon = !hasChange ? "" : change > 0 ? "🔴" : change < 0 ? "🟢" : "";
        const changeText = !hasChange ? "暂无可用行情摘要" : `${directionIcon} ${change > 0 ? "+" : ""}${formatNumber(change, 2)}%`.trim();
        const changeClass = !hasChange ? "flat" : change > 0 ? "up" : change < 0 ? "down" : "flat";
        symbolChangeEl.textContent = changeText;
        symbolChangeEl.className = `terminal-price-change ${changeClass}`;
        companyMetaValueEl.textContent = symbol.name_zh || symbol.name_en || symbol.ticker || "—";
        boardMetaValueEl.textContent = marketContext?.board || symbol?.sector || "—";
        quoteStateValueEl.textContent = symbol.latest_price != null ? "已更新" : "数据不足";
        marketMetaValueEl.textContent = [symbol.market || symbol.market_hint, symbol.exchange || symbol.exchange_hint].filter(Boolean).join(" / ") || "—";
        supportLevelValueEl.textContent = symbol.latest_price != null ? formatNumber(Number(symbol.latest_price) * 0.97, 2) : "待生成";
        resistanceLevelValueEl.textContent = symbol.latest_price != null ? formatNumber(Number(symbol.latest_price) * 1.03, 2) : "待生成";
        if (normalizedTicker) {
          detailLinkEl.href = `/stock/${encodeURIComponent(normalizedTicker)}`;
          detailLinkEl.style.pointerEvents = "auto";
          detailLinkEl.style.opacity = "1";
        }
      }
      quoteStateValueEl.classList.remove("signal-muted", "signal-warn", "signal-risk");
      quoteStateValueEl.classList.add(symbol?.latest_price != null ? "signal-warn" : "signal-muted");
      const contextRows = [
        ["交易所", symbol?.exchange || marketContext?.exchange || symbol?.exchange_hint],
        ["板块", marketContext?.board || symbol?.sector],
        ["市场", marketContext?.market_type || symbol?.market || symbol?.market_hint],
        ["更新时间", formatTimestamp(symbol?.price_timestamp)],
      ];
      terminalContextGridEl.innerHTML = contextRows.map(([label, value]) => `
        <div class="terminal-context-item">
          <span>${escapeHtml(label)}</span>
          <strong>${escapeHtml(value ?? "—")}</strong>
        </div>
      `).join("");
      const factValues = [
        symbol?.exchange || marketContext?.exchange || symbol?.exchange_hint,
        marketContext?.industry || symbol?.industry,
        marketContext?.board || symbol?.sector,
        symbol?.currency,
      ].filter(Boolean);
      symbolFactsEl.innerHTML = factValues.length
        ? factValues.map((value) => `<span class="fact-pill">${escapeHtml(value)}</span>`).join("")
        : '<span class="fact-pill">等待校验</span>';

      const sourceChips = [];
      if (sources?.primary_quote_source) {
        sourceChips.push(`主行情源: ${sources.primary_quote_source}`);
      }
      if (sources?.a_share_enhanced) {
        sourceChips.push(`A 股增强: ${sources.akshare_used ? "AkShare 已接入" : "AkShare 未启用"}`);
      }
      if (sources?.quote_crosscheck?.status) {
        sourceChips.push(`交叉校验: ${sources.quote_crosscheck.status}`);
      }
      if (Array.isArray(marketContext?.concepts) && marketContext.concepts.length) {
        sourceChips.push(`概念: ${marketContext.concepts.slice(0, 3).join(" / ")}`);
      }
      sourceMetaListEl.innerHTML = sourceChips.length
        ? sourceChips.map((chip) => `<span class="chip">${escapeHtml(chip)}</span>`).join("")
        : '<span class="chip">等待研究输出来源信息</span>';
    }

    function renderProgress(runMeta = {}, stages = []) {
      const currentStageId = runMeta.current_stage || stages.find((stage) => stage.status === "running")?.id || (stages.length ? stages[stages.length - 1].id : "idle");
      const currentStage = stages.find((stage) => stage.id === currentStageId);
      const stageStatus = currentStage?.status || (runMeta.status === "COMPLETED" ? "completed" : runMeta.status === "FAILED" ? "failed" : currentStageId === "idle" ? "idle" : "running");
      const completedCount = typeof runMeta.completed_stage_count === "number"
        ? runMeta.completed_stage_count
        : stages.filter((stage) => stage.status === "completed").length;
      const totalStages = runMeta.total_stage_count || stages.length || 5;
      const analystCount = runMeta.enabled_analyst_count ?? selectedAnalysts().length;

      currentStageNameEl.textContent = stageLabel(currentStageId);
      const processStageLabel = stageLabel(currentStageId);
      currentStageSummaryEl.textContent = currentStage?.summary || (runMeta.status === "COMPLETED"
        ? "研究流程已完成，可以按阶段和角色复核所有输出。"
        : "先校验标的，再开始研究流程。");
      currentStageBadgeEl.textContent = statusLabel(stageStatus);
      currentStageBadgeEl.className = `badge ${stageStatus === "failed" ? "failed" : stageStatus === "completed" ? "completed" : stageStatus === "pending" ? "pending" : stageStatus === "idle" ? "pending" : "running"}`;
      stageProgressValueEl.textContent = `${completedCount} / ${totalStages}`;
      traceStepsValueEl.textContent = String(runMeta.trace_steps ?? 0);
      enabledAnalystsValueEl.textContent = String(analystCount);
      durationValueEl.textContent = formatDuration(runMeta.duration_ms);
      summaryStageValueEl.textContent = `${Math.min(completedCount + (stageStatus === "completed" ? 0 : 1), totalStages)} / ${totalStages}`;
      summaryStatusValueEl.textContent = statusLabel(stageStatus);
      summaryAnalystValueEl.textContent = `${analystCount} 项`;
      processSummaryTextEl.textContent = `当前阶段: ${processStageLabel}`;
      processSummaryStageEl.textContent = statusLabel(stageStatus);
      processSummaryProgressEl.textContent = `${completedCount} / ${totalStages}`;

      if (progressStepperEl) {
        [...progressStepperEl.children].forEach((node, index) => {
          node.classList.remove("active", "completed");
          if (index < completedCount) {
            node.classList.add("completed");
          } else if (index === completedCount && stageStatus !== "completed" && stageStatus !== "failed") {
            node.classList.add("active");
          }
        });
      }
    }

    function renderDecisionList(summary = {}) {
      const thesis = summary.thesis_bullets?.length ? summary.thesis_bullets.slice(0, 3) : [];
      const risks = summary.risk_bullets?.length ? summary.risk_bullets.slice(0, 2) : [];
      if (!thesis.length && !risks.length) {
        renderIdleResultState();
        return;
      }
      decisionListEl.innerHTML = `
        <div class="decision-column">
          <h4>建议依据</h4>
          <ul>${thesis.map((item) => `<li>${escapeHtml(item)}</li>`).join("") || '<li class="supporting">暂无结构化依据。</li>'}</ul>
        </div>
        <div class="decision-column">
          <h4>主要风险</h4>
          <ul>${risks.map((item) => `<li>${escapeHtml(item)}</li>`).join("") || '<li class="supporting">暂无结构化风险。</li>'}</ul>
        </div>
      `;
    }

    function renderStages(stages = []) {
      if (!stages.length) {
        stagesViewEl.innerHTML = `<div class="empty-state terminal-empty">
          <div class="example-grid compact-empty-grid">
            <article class="guide-card">
              <h3>流程尚未开始</h3>
              <p>先校验标的，再启动研究。</p>
            </article>
            <article class="guide-card">
              <h3>运行后显示什么</h3>
              <p>运行后显示真实阶段卡片。</p>
            </article>
          </div>
        </div>`;
        return;
      }
      stagesViewEl.innerHTML = stages.map((stage) => {
        const highlights = (stage.details?.highlights || []).filter(Boolean).slice(0, 3);
        const outputs = stage.details?.outputs || [];
        const traceRefs = stage.details?.trace_refs || [];
        const traceLabel = traceRefs.length ? `跟踪 ${traceRefs.join(", ")}` : "";
        return `
          <article class="stage-card ${escapeHtml(stage.status)}">
            <div class="stage-head">
              <div>
                <p class="stage-index">阶段 ${escapeHtml(stage.order)}</p>
                <h3>${escapeHtml(stage.title)}</h3>
                <p class="stage-summary">${escapeHtml(stage.summary || "暂无摘要")}</p>
              </div>
              <span class="badge ${escapeHtml(stage.status)}">${escapeHtml(statusLabel(stage.status))}</span>
            </div>
            <div class="stage-meta-row">
              ${(stage.active_roles || []).map((role) => `<span class="chip">${escapeHtml(analystLabel(role))}</span>`).join("")}
              ${traceRefs.length ? `<span class="chip">${escapeHtml(traceLabel)}</span>` : ""}
            </div>
            ${highlights.length ? `
              <div class="stage-highlights">
                ${highlights.map((item) => `
                  <div class="stage-highlight">
                    <p class="stage-highlight-label">${escapeHtml(item.label || "摘要")}</p>
                    <div class="stage-highlight-text">${escapeHtml(item.text || "暂无内容")}</div>
                  </div>
                `).join("")}
              </div>
            ` : ""}
            <details>
              <summary>查看阶段明细</summary>
              <div class="stage-detail-grid">
                ${outputs.length ? outputs.map((item) => `
                  <div class="stage-detail-item">
                    <h4>${escapeHtml(item.title || item.category || "输出")}</h4>
                    <p>${escapeHtml(item.preview || "暂无摘要")}</p>
                    <details>
                      <summary>展开完整内容</summary>
                      <pre>${escapeHtml(prettyText(item.payload))}</pre>
                    </details>
                  </div>
                `).join("") : `<div class="stage-detail-item"><h4>阶段明细</h4><p>该阶段暂无更多结构化输出。</p></div>`}
              </div>
            </details>
          </article>
        `;
      }).join("");
    }

    function renderAgents(outputs = []) {
      if (!outputs.length) {
        agentsViewEl.innerHTML = `<div class="empty-state"><h3>暂无角色输出</h3><p>运行后按角色查看。</p></div>`;
        return;
      }
      agentsViewEl.innerHTML = outputs.map((item) => `
        <article class="agent-card">
          <h3>${escapeHtml(item.title)}</h3>
          <p class="supporting">${escapeHtml(item.preview || "暂无摘要。")}</p>
          <div class="meta-list">
            <span class="chip">${escapeHtml(categoryLabel(item.category))}</span>
            ${item.stage_id ? `<span class="chip">${escapeHtml(stageLabel(item.stage_id))}</span>` : ""}
            ${item.title ? `<span class="chip">${escapeHtml(analystLabel(item.title))}</span>` : ""}
          </div>
          <details>
            <summary>查看完整输出</summary>
            <pre>${escapeHtml(prettyText(item.payload))}</pre>
          </details>
        </article>
      `).join("");
    }

    function renderDataflows(items = []) {
      if (!items.length) {
        dataViewEl.innerHTML = `<div class="empty-state"><h3>暂无数据流</h3><p>运行后显示来源与去向。</p></div>`;
        return;
      }
      dataViewEl.innerHTML = items.map((item) => `
        <article class="data-card">
          <h3>${escapeHtml(item.name)}</h3>
          <p class="supporting">${escapeHtml(item.description || "")}</p>
          <div class="meta-list">
            <span class="chip">供应方: ${escapeHtml(item.default_vendor || "—")}</span>
            <span class="chip">工具数: ${(item.tools || []).length}</span>
            <span class="chip">使用角色: ${(item.used_by || []).map((role) => analystLabel(role)).join(" / ") || "—"}</span>
          </div>
          <details>
            <summary>查看详情</summary>
            <pre>${escapeHtml(toJson(item))}</pre>
          </details>
        </article>
      `).join("");
    }

    function renderTrace(items = []) {
      if (!items.length) {
        traceViewEl.innerHTML = `<div class="empty-state"><h3>暂无执行跟踪</h3><p>运行后显示节点轨迹。</p></div>`;
        return;
      }
      traceViewEl.innerHTML = items.map((item) => `
        <article class="trace-card">
          <div class="trace-head"><strong>#${escapeHtml(item.step)} · ${escapeHtml(item.node)}</strong><span>${escapeHtml(item.timestamp || "")}</span></div>
          <pre>${escapeHtml(prettyText(item.output))}</pre>
        </article>
      `).join("");
    }

    function renderRecommendation(summary = {}, runMeta = {}) {
      const decisionLabel = String(summary.label || "READY").toUpperCase();
      recommendationActionEl.textContent = recommendationLabel(decisionLabel);
      recommendationSublineEl.textContent = userFacingText(summary.rationale, "完成分析后将在这里集中展示推荐动作、理由与风险。");
      const confidence = String(summary.confidence || "—").toUpperCase();
      confidencePillEl.textContent = `置信等级 ${confidence}`;
      summaryConfidenceValueEl.textContent = confidence;
      riskLevelValueEl.textContent = summary.risk_level || "数据不足";
      actionValueEl.textContent = summary.recommended_action || "继续跟踪";
      resultUpdatedAtEl.textContent = formatTimestamp(runMeta.updated_at || runMeta.completed_at || "");
      overallScoreValueEl.textContent = scoreValue(summary, "overall_score", 50);
      trendScoreValueEl.textContent = scoreValue(summary, "trend", 50);
      riskScoreValueEl.textContent = scoreValue(summary, "risk", 50);
      eventScoreValueEl.textContent = `${scoreValue(summary, "sentiment", 50)} / ${scoreValue(summary, "event", 50)}`;
      const metaItems = [
        ["决策状态", decisionBadgeText(decisionLabel)],
        ["时间范围", summary.time_horizon || "—"],
        ["当前阶段", stageLabel(runMeta.current_stage || "idle")],
      ];
      recommendationMetaEl.innerHTML = metaItems.map(([label, value]) => `
        <div class="recommendation-meta-item">
          <span>${escapeHtml(label)}</span>
          <strong>${escapeHtml(value)}</strong>
        </div>
      `).join("");
      applySignal(riskLevelValueEl, Number(summary.factor_scores?.risk ?? 0), "risk");
      actionValueEl.classList.remove("signal-muted", "signal-warn", "signal-risk");
      actionValueEl.classList.add(decisionLabel.includes("SELL") ? "signal-risk" : decisionLabel.includes("BUY") || decisionLabel.includes("HOLD") ? "signal-warn" : "signal-muted");
      resultUpdatedAtEl.classList.remove("signal-muted", "signal-warn", "signal-risk");
      resultUpdatedAtEl.classList.add(runMeta.updated_at || runMeta.completed_at ? "signal-warn" : "signal-muted");
    }

    function renderLocalizedRunError(message) {
      const friendly = humanizeRunError(message);
      stagesViewEl.innerHTML = `
        <div class="error-state localized-error">
          <h3>服务配置异常</h3>
          <p>${escapeHtml(friendly)}</p>
          <details>
            <summary>展开技术详情</summary>
            <pre>${escapeHtml(String(message || "研究失败"))}</pre>
          </details>
        </div>
      `;
    }

    function renderSummary(data) {
      latestRunResult = data || null;
      providerValueEl.textContent = data.run_meta?.provider || "—";
      modelValueEl.textContent = data.run_meta?.model_summary || "—";
      summaryDecisionEl.textContent = userFacingText(data.decision_summary?.rationale || data.decision || "暂无结论", "当前摘要暂不可用");
      renderDecisionList(data.decision_summary || {});
      renderRecommendation(data.decision_summary || {}, data.run_meta || {});
      renderProgress(data.run_meta || {}, data.stages || []);
      renderSymbolCard(data.symbol || validatedSymbol, {
        symbol_sources: data.symbol_sources || {},
        market_context: data.market_context || {},
      });
    }

    function activatePanel(id) {
      document.querySelectorAll(".tab").forEach((tab) => {
        tab.classList.toggle("active", tab.dataset.panel === id);
      });
      document.querySelectorAll(".panel-view").forEach((panel) => {
        panel.hidden = panel.id !== id;
      });
    }

    async function checkHealth() {
      setStatus("检查服务", "正在请求 /health ...");
      setServiceState("warn", "正在检查 /health");
      try {
        const res = await fetch("/health");
        const data = await res.json();
        setServiceState("live", `服务正常 · ${data.status}`);
        setStatus("服务正常", "API 可用，可以发起分析。`/health` 已返回正常状态。");
      } catch (err) {
        setServiceState("fail", "健康检查失败");
        setStatus("服务不可用", "健康检查暂时失败，请稍后重试。");
      }
    }

    async function validateSymbol() {
      const ticker = tickerEl.value.trim();
      if (!ticker) {
        setStatus("需要股票代码", "请先输入股票代码。");
        return;
      }
      setStatus("校验标的", "正在加载标的基础信息...");
      const res = await fetch("/symbol/validate", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ ticker }),
      });
      const data = await res.json();
      validatedSymbol = data;
      renderSymbolCard(data);
      if (!res.ok || !data.valid) {
        runBtn.disabled = true;
        setStatus("校验失败", userFacingText(data.hint_message || data.normalization_note || data.error_message, "无法识别该 ticker。"));
        return;
      }
      runBtn.disabled = false;
      setStatus(
        "标的已确认",
        data.normalization_note || data.hint_message || `已确认 ${data.ticker}，可以开始分析。`
      );
    }

    function resetForm() {
      validatedSymbol = null;
      latestRunResult = null;
      tickerEl.value = "NVDA";
      const d = new Date();
      d.setDate(d.getDate() - 1);
      dateEl.value = d.toISOString().slice(0, 10);
      configEl.value = DEFAULT_CONFIG;
      if (advancedPanelEl) advancedPanelEl.open = false;
      runBtn.disabled = true;
      setDecision("READY");
      renderRecommendation({}, {});
      renderSymbolCard(null);
      renderDecisionList({});
      renderStages([]);
      renderAgents([]);
      renderDataflows([]);
      renderTrace([]);
      rawOutputEl.textContent = "等待运行。";
      renderProgress();
      providerValueEl.textContent = "—";
      modelValueEl.textContent = "—";
      summaryDecisionEl.textContent = "当前还没有生成建议，完成分析后将在这里集中阅读结论。";
      renderIdleResultState();
      overallScoreValueEl.textContent = "50";
      trendScoreValueEl.textContent = "50";
      riskScoreValueEl.textContent = "50";
      eventScoreValueEl.textContent = "50 / 50";
      updateAnalystCount();
      setStatus("待开始", "完成校验后将在右侧展示标的信息、综合建议与风险摘要。");
      activatePanel("stagesPanel");
    }

    document.querySelectorAll(".tab").forEach((tab) => {
      tab.addEventListener("click", () => activatePanel(tab.dataset.panel));
    });
    document.querySelectorAll('input[name="analyst"]').forEach((input) => {
      input.addEventListener("change", updateAnalystCount);
    });
    document.querySelectorAll('[data-preset]').forEach((button) => {
      button.addEventListener("click", () => applyPreset(button.dataset.preset));
    });
    document.querySelectorAll('[data-example-ticker]').forEach((button) => {
      button.addEventListener("click", () => applyExampleTicker(button.dataset.exampleTicker));
    });
    if (developerToggleBtn) {
      developerToggleBtn.addEventListener("click", () => toggleDeveloperMode());
    }
    configEl.addEventListener("input", parseConfig);
    validateBtn.addEventListener("click", validateSymbol);
    healthBtn.addEventListener("click", checkHealth);
    resetBtn.addEventListener("click", resetForm);

    form.addEventListener("submit", async (event) => {
      event.preventDefault();
      if (!validatedSymbol || !validatedSymbol.valid) {
        setStatus("请先校验标的", "请先完成标的校验，再启动分析。");
        return;
      }
      const config = parseConfig();
      if (config === Symbol.for("invalid-json")) {
        setStatus("配置无效", "请先修复高级配置 JSON。当前请求未提交。");
        return;
      }

      const payload = {
        ticker: tickerEl.value.trim(),
        date: dateEl.value,
        debug: false,
        selected_analysts: selectedAnalysts().length ? selectedAnalysts() : null,
        config,
      };

      runBtn.disabled = true;
      setDecision("RUNNING");
      renderRecommendation({ label: "RUNNING", confidence: "medium", rationale: "研究流程已启动，正在整合多角色输出。", time_horizon: "短中期" }, { current_stage: "market_intake", enabled_analyst_count: selectedAnalysts().length });
      renderProgress(
        {
          status: "RUNNING",
          current_stage: "market_intake",
          trace_steps: 0,
          enabled_analyst_count: selectedAnalysts().length,
          duration_ms: null,
          completed_stage_count: 1,
          total_stage_count: 5,
        },
        [
          { id: "symbol_validation", summary: `已确认 ${validatedSymbol.ticker}。`, status: "completed" },
          { id: "market_intake", summary: "正在收集和整理分析输入。", status: "running" },
          { id: "research_debate", summary: "等待开始。", status: "pending" },
          { id: "risk_review", summary: "等待开始。", status: "pending" },
          { id: "portfolio_decision", summary: "等待开始。", status: "pending" },
        ],
      );
      setStatus("研究进行中", "研究流程已启动，正在分阶段推进。");
      rawOutputEl.textContent = toJson(payload);
      renderStages([
        { order: 1, title: "标的确认", status: "completed", active_roles: ["系统"], summary: `已确认 ${validatedSymbol.ticker}。`, details: { outputs: [validatedSymbol] } },
        { order: 2, title: "市场与信息采集", status: "running", active_roles: selectedAnalysts().map(analystLabel), summary: "正在收集和整理分析输入。", details: {} },
        { order: 3, title: "研究辩论", status: "pending", active_roles: ["多头研究员", "空头研究员", "研究经理"], summary: "等待开始。", details: {} },
        { order: 4, title: "风险讨论", status: "pending", active_roles: ["激进视角", "保守视角", "中性视角"], summary: "等待开始。", details: {} },
        { order: 5, title: "组合决策", status: "pending", active_roles: ["交易员", "组合经理"], summary: "等待开始。", details: {} },
      ]);
      renderAgents([]);
      renderTrace([]);
      activatePanel("stagesPanel");

      try {
        const startRes = await fetch("/run/start", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify(payload),
        });
        const startText = await startRes.text();
        let startData;
        try {
          startData = JSON.parse(startText);
        } catch {
          throw new Error(startText);
        }
        if (!startRes.ok) throw new Error(startData.detail || startText);

        const taskId = startData.task_id;
        if (!taskId) throw new Error("未收到任务编号");

        let completed = false;
        while (!completed) {
          completed = await pollRunStatus(taskId);
          if (!completed) {
            await new Promise((resolve) => setTimeout(resolve, 1200));
          }
        }
      } catch (err) {
        setDecision("ERROR");
        renderRecommendation({ label: "ERROR", confidence: "low", rationale: err.message || "建议生成失败。", time_horizon: "—" }, { current_stage: "failed", enabled_analyst_count: selectedAnalysts().length });
        renderProgress({ status: "FAILED", current_stage: "failed", trace_steps: 0, enabled_analyst_count: selectedAnalysts().length, duration_ms: null, completed_stage_count: 1, total_stage_count: 5 }, []);
        rawOutputEl.textContent = err.message;
        renderLocalizedRunError(err.message);
        setStatus("研究失败", humanizeRunError(err.message));
        activatePanel("stagesPanel");
      } finally {
        runBtn.disabled = !validatedSymbol || !validatedSymbol.valid;
      }
    });

    if (!dateEl.value) {
      const d = new Date();
      d.setDate(d.getDate() - 1);
      dateEl.value = d.toISOString().slice(0, 10);
    }

    configEl.value = DEFAULT_CONFIG;
    updateAnalystCount();
    syncChoiceCards();
    renderRecommendation({}, {});
    renderProgress();
    renderSymbolCard(null);
    renderIdleResultState();
    renderDecisionList({});
    toggleDeveloperMode(false);
    activatePanel("stagesPanel");
  </script>
</body>
</html>
"""


class RunRequest(BaseModel):
    ticker: str = Field(..., description="Stock ticker, e.g. NVDA")
    date: str = Field(..., description="Analysis date in YYYY-MM-DD")
    debug: bool = Field(default=False)
    config: Optional[Dict[str, Any]] = Field(
        default=None,
        description="Optional TradingAgents config overrides (shallow-merged onto DEFAULT_CONFIG)",
    )
    selected_analysts: Optional[List[str]] = Field(
        default=None,
        description="Optional analyst list, e.g. [market, news]. Defaults to TradingAgents full set.",
    )


class SymbolValidateRequest(BaseModel):
    ticker: str = Field(..., description="Stock ticker, e.g. NVDA")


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


class RunResponse(BaseModel):
    decision: Any
    request: Dict[str, Any]
    symbol: Dict[str, Any]
    symbol_sources: Dict[str, Any]
    market_context: Dict[str, Any]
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


class StockProfileRequest(BaseModel):
    ticker: str = Field(..., description="Stock ticker, e.g. 600356.SH")


class WatchlistRequest(BaseModel):
    ticker: str = Field(..., description="Stock ticker to follow")
    selected_analysts: Optional[List[str]] = Field(default=None)
    notes: str = Field(default="")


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


def _build_config(overrides: Optional[Dict[str, Any]]) -> Dict[str, Any]:
    cfg: Dict[str, Any] = DEFAULT_CONFIG.copy()
    project_root = Path(__file__).resolve().parent.parent
    default_project_dir = str(project_root)
    default_cache_dir = str(project_root / "data" / "cache")

    if os.getenv("TA_LLM_PROVIDER"):
        cfg["llm_provider"] = os.environ["TA_LLM_PROVIDER"]
    if os.getenv("TA_DEEP_THINK_LLM"):
        cfg["deep_think_llm"] = os.environ["TA_DEEP_THINK_LLM"]
    if os.getenv("TA_QUICK_THINK_LLM"):
        cfg["quick_think_llm"] = os.environ["TA_QUICK_THINK_LLM"]
    if os.getenv("TA_BACKEND_URL"):
        cfg["backend_url"] = os.environ["TA_BACKEND_URL"]
    if os.getenv("TA_OUTPUT_LANGUAGE"):
        cfg["output_language"] = os.environ["TA_OUTPUT_LANGUAGE"]
    if os.getenv("TRADINGAGENTS_RESULTS_DIR"):
        cfg["results_dir"] = os.environ["TRADINGAGENTS_RESULTS_DIR"]

    cfg["project_dir"] = os.getenv("TA_PROJECT_DIR", default_project_dir)
    cfg["data_cache_dir"] = os.getenv("TA_DATA_CACHE_DIR", default_cache_dir)

    if overrides:
        cfg.update(overrides)

    return cfg


def _safe_float(value: Any) -> Optional[float]:
    try:
        if value is None or value == "":
            return None
        return float(value)
    except (TypeError, ValueError):
        return None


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

    normalization_note = ""
    if suffix and suggested_suffix and suffix != suggested_suffix:
        normalization_note = f"已将 {code}.{suffix} 识别为 {suggested_symbol} 的候选格式。"

    return {
        "market_label": market_label,
        "exchange_label": exchange_label,
        "suggested_symbol": suggested_symbol,
        "hint_message": hint_message,
        "normalization_note": normalization_note,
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


def _is_a_share_ticker(ticker: str) -> bool:
    hint = _market_hint_for_ticker(ticker)
    return bool(hint.get("suggested_symbol")) and hint.get("exchange_label") in {
        "上海证券交易所",
        "深圳证券交易所",
        "北京证券交易所",
    }


def _safe_akshare_vendor(method: str, *args: Any, **kwargs: Any) -> Dict[str, Any]:
    try:
        result = route_to_vendor(method, *args, **kwargs)
        return {
            "ok": True,
            "method": method,
            "data": result,
            "error": "",
        }
    except Exception as exc:
        return {
            "ok": False,
            "method": method,
            "data": "",
            "error": str(exc),
        }


def _quote_crosscheck_payload(symbol: Dict[str, Any], akshare_quote: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    yahoo_price = _safe_float(symbol.get("latest_price")) if symbol else None
    akshare_price = _safe_float((akshare_quote or {}).get("latest_price"))

    difference = None
    difference_percent = None
    status = "unavailable"

    if yahoo_price is not None and akshare_price is not None:
        difference = round(yahoo_price - akshare_price, 4)
        if akshare_price not in (None, 0):
            difference_percent = round((difference / akshare_price) * 100, 4)
        abs_pct = abs(difference_percent) if difference_percent is not None else None
        if abs_pct is not None and abs_pct <= 0.5:
            status = "matched"
        elif abs_pct is not None and abs_pct <= 2:
            status = "close"
        else:
            status = "mismatch"
    elif yahoo_price is not None:
        status = "yahoo_only"
    elif akshare_price is not None:
        status = "akshare_only"

    return {
        "yahoo_price": yahoo_price,
        "akshare_price": akshare_price,
        "difference": difference,
        "difference_percent": difference_percent,
        "status": status,
    }


def _market_context_payload(symbol: Dict[str, Any], board_context: Optional[Any] = None) -> Dict[str, Any]:
    ticker = (symbol or {}).get("normalized_symbol") or (symbol or {}).get("ticker") or ""
    hint = _market_hint_for_ticker(ticker)
    market_type = "CN_A" if _is_a_share_ticker(ticker) else "GLOBAL"
    board_text = board_context if isinstance(board_context, str) else _safe_json(board_context)

    concepts: List[str] = []
    if isinstance(board_context, dict):
        raw_concepts = board_context.get("concepts") or board_context.get("concept") or []
        if isinstance(raw_concepts, list):
            concepts = [str(item) for item in raw_concepts if item]
        elif raw_concepts:
            concepts = [str(raw_concepts)]

    return {
        "market_type": market_type,
        "exchange": (symbol or {}).get("exchange") or hint.get("exchange_label") or "",
        "board": (symbol or {}).get("market_hint") or hint.get("market_label") or "",
        "industry": (symbol or {}).get("industry") or (board_context.get("industry") if isinstance(board_context, dict) else "") or "",
        "concepts": concepts,
        "board_context": board_text or "",
    }


def _empty_symbol_payload(
    ticker: str = "",
    message: str = "",
    market_hint: str = "",
    exchange_hint: str = "",
    suggested_symbol: str = "",
    normalized_symbol: str = "",
    hint_message: str = "",
    normalization_note: str = "",
) -> Dict[str, Any]:
    return {
        "valid": False,
        "ticker": ticker,
        "name_en": "",
        "name_zh": "",
        "exchange": "",
        "market": "",
        "sector": "",
        "industry": "",
        "currency": "",
        "latest_price": None,
        "change_percent": None,
        "price_timestamp": "",
        "summary": "",
        "error_message": message,
        "market_hint": market_hint,
        "exchange_hint": exchange_hint,
        "suggested_symbol": suggested_symbol,
        "normalized_symbol": normalized_symbol,
        "hint_message": hint_message,
        "normalization_note": normalization_note,
    }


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
        previous_close = _safe_float(
            info.get("regularMarketPreviousClose")
            or info.get("previousClose")
            or info.get("chartPreviousClose")
        )
        latest_price = close_price
        if close_price is not None and previous_close not in (None, 0):
            change_percent = round(((close_price - previous_close) / previous_close) * 100, 2)
        elif close_price is not None and open_price not in (None, 0):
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


def _workflow(selected_analysts: Optional[List[str]], trace: Optional[List[Dict[str, Any]]] = None) -> List[Dict[str, Any]]:
    analysts = selected_analysts or ["market", "social", "news", "fundamentals"]
    analyst_names = {
        "market": "Market Analyst",
        "social": "Social Media Analyst",
        "news": "News Analyst",
        "fundamentals": "Fundamentals Analyst",
    }
    ordered_nodes = [
        ("analysts", analyst_names["market"], "Market data"),
        ("analysts", analyst_names["social"], "Social sentiment"),
        ("analysts", analyst_names["news"], "News context"),
        ("analysts", analyst_names["fundamentals"], "Fundamentals"),
        ("researchers", "Bull Researcher", "Bull thesis"),
        ("researchers", "Bear Researcher", "Bear thesis"),
        ("managers", "Research Manager", "Investment synthesis"),
        ("trader", "Trader", "Trade drafting"),
        ("risk_mgmt", "Aggressive Analyst", "Upside risk lens"),
        ("risk_mgmt", "Conservative Analyst", "Downside risk lens"),
        ("risk_mgmt", "Neutral Analyst", "Balanced risk lens"),
        ("managers", "Portfolio Manager", "Final approval"),
    ]

    trace_lookup: Dict[str, Dict[str, Any]] = {str(item.get("node")): item for item in (trace or [])}
    items: List[Dict[str, Any]] = []
    for order, (group, node, stage) in enumerate(ordered_nodes, start=1):
        enabled = True
        if group == "analysts":
            enabled = node in [analyst_names[a] for a in analysts]
        trace_entry = trace_lookup.get(node) if enabled else None
        items.append(
            {
                "order": order,
                "group": group,
                "stage": stage,
                "node": node,
                "enabled": enabled,
                "started_at": trace_entry.get("timestamp") if trace_entry else None,
                "completed_at": trace_entry.get("timestamp") if trace_entry else None,
                "step": trace_entry.get("step") if trace_entry else None,
            }
        )
    return items


def _dataflows() -> List[Dict[str, Any]]:
    return [
        {
            "name": "core_stock_apis",
            "description": "股票行情与基础交易数据入口。",
            "default_vendor": "yfinance",
            "tools": ["get_stock_data"],
            "used_by": ["Market Analyst"],
            "market_scope": "global",
        },
        {
            "name": "technical_indicators",
            "description": "技术指标和价格结构计算。",
            "default_vendor": "yfinance",
            "tools": ["get_indicators"],
            "used_by": ["Market Analyst"],
            "market_scope": "global",
        },
        {
            "name": "akshare_market_signals",
            "description": "A 股板块、资金流和大宗交易增强信号。",
            "default_vendor": "akshare",
            "tools": ["get_akshare_board_context", "get_akshare_capital_flow", "get_akshare_block_trades"],
            "used_by": ["Market Analyst"],
            "market_scope": "CN_A",
        },
        {
            "name": "news_data",
            "description": "新闻、全球资讯与内幕交易信息。",
            "default_vendor": "yfinance",
            "tools": ["get_news", "get_global_news", "get_insider_transactions"],
            "used_by": ["Social Media Analyst", "News Analyst"],
            "market_scope": "global",
        },
        {
            "name": "fundamental_data",
            "description": "财报、资产负债表、现金流与利润表。",
            "default_vendor": "yfinance",
            "tools": ["get_fundamentals", "get_balance_sheet", "get_cashflow", "get_income_statement"],
            "used_by": ["Fundamentals Analyst"],
            "market_scope": "global",
        },
        {
            "name": "akshare_fundamental_signals",
            "description": "A 股公司画像、板块定位与机构持仓补充信息。",
            "default_vendor": "akshare",
            "tools": ["get_akshare_board_context", "get_akshare_institutional_profile"],
            "used_by": ["Fundamentals Analyst"],
            "market_scope": "CN_A",
        },
    ]


def _safe_json(value: Any) -> Any:
    if value is None or isinstance(value, (str, int, float, bool)):
        return value
    if isinstance(value, list):
        return [_safe_json(v) for v in value]
    if isinstance(value, tuple):
        return [_safe_json(v) for v in value]
    if isinstance(value, dict):
        return {str(k): _safe_json(v) for k, v in value.items()}
    if hasattr(value, "model_dump"):
        return _safe_json(value.model_dump())
    if hasattr(value, "dict"):
        return _safe_json(value.dict())
    content = getattr(value, "content", None)
    if content is not None:
        return {
            "type": value.__class__.__name__,
            "content": _safe_json(content),
            "name": getattr(value, "name", None),
            "tool_calls": _safe_json(getattr(value, "tool_calls", None)),
        }
    return str(value)


def _clip_text(value: Any, limit: int = 12000) -> Any:
    if isinstance(value, str) and len(value) > limit:
        return value[:limit] + f"\n\n...[truncated {len(value) - limit} chars]"
    if isinstance(value, dict):
        return {k: _clip_text(v, limit) for k, v in value.items()}
    if isinstance(value, list):
        return [_clip_text(v, limit) for v in value]
    return value


def _preview_text(value: Any, limit: int = 220) -> str:
    if value is None:
        return ""
    if not isinstance(value, str):
        value = _safe_json(value)
        if not isinstance(value, str):
            value = str(value)
    compact = " ".join(value.split())
    if len(compact) <= limit:
        return compact
    return compact[:limit].rstrip() + "…"


def _stage_id_for_role(role: str) -> str:
    mapping = {
        "Market Analyst": "market_intake",
        "Social Media Analyst": "market_intake",
        "News Analyst": "market_intake",
        "Fundamentals Analyst": "market_intake",
        "Bull Researcher": "research_debate",
        "Bear Researcher": "research_debate",
        "Research Manager": "research_debate",
        "Aggressive Analyst": "risk_review",
        "Conservative Analyst": "risk_review",
        "Neutral Analyst": "risk_review",
        "Trader": "portfolio_decision",
        "Portfolio Manager": "portfolio_decision",
    }
    return mapping.get(role, "market_intake")


def _node_outputs(final_state: Dict[str, Any]) -> List[Dict[str, Any]]:
    invest = final_state.get("investment_debate_state") or {}
    risk = final_state.get("risk_debate_state") or {}
    outputs = [
        ("Market Analyst", "analyst", final_state.get("market_report", "")),
        ("Social Media Analyst", "analyst", final_state.get("sentiment_report", "")),
        ("News Analyst", "analyst", final_state.get("news_report", "")),
        ("Fundamentals Analyst", "analyst", final_state.get("fundamentals_report", "")),
        (
            "Bull Researcher",
            "research",
            {
                "history": invest.get("bull_history", ""),
                "latest_response": invest.get("current_response", ""),
            },
        ),
        (
            "Bear Researcher",
            "research",
            {
                "history": invest.get("bear_history", ""),
                "latest_response": invest.get("current_response", ""),
            },
        ),
        (
            "Research Manager",
            "manager",
            {
                "judge_decision": invest.get("judge_decision", ""),
                "investment_plan": final_state.get("investment_plan", ""),
                "debate_history": invest.get("history", ""),
            },
        ),
        ("Trader", "trader", final_state.get("trader_investment_plan", "")),
        (
            "Aggressive Analyst",
            "risk",
            {
                "history": risk.get("aggressive_history", ""),
                "latest_response": risk.get("current_aggressive_response", ""),
            },
        ),
        (
            "Conservative Analyst",
            "risk",
            {
                "history": risk.get("conservative_history", ""),
                "latest_response": risk.get("current_conservative_response", ""),
            },
        ),
        (
            "Neutral Analyst",
            "risk",
            {
                "history": risk.get("neutral_history", ""),
                "latest_response": risk.get("current_neutral_response", ""),
            },
        ),
        (
            "Portfolio Manager",
            "manager",
            {
                "judge_decision": risk.get("judge_decision", ""),
                "risk_debate_history": risk.get("history", ""),
                "final_trade_decision": final_state.get("final_trade_decision", ""),
            },
        ),
    ]

    structured = []
    for title, category, payload in outputs:
        normalized = _clip_text(_safe_json(payload))
        preview_source = normalized
        if isinstance(normalized, dict):
            preview_source = next((v for v in normalized.values() if v), normalized)
        structured.append(
            {
                "title": title,
                "category": category,
                "stage_id": _stage_id_for_role(title),
                "preview": _preview_text(preview_source),
                "has_content": bool(preview_source),
                "payload": normalized,
            }
        )
    return structured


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
    if "risk" in name:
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


def _run_with_trace(
    ta: TradingAgentsGraph,
    ticker: str,
    date: str,
    config: Dict[str, Any],
    progress_callback=None,
) -> tuple:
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


def _request_block(req: RunRequest, selected_analysts: List[str]) -> Dict[str, Any]:
    return {
        "ticker": req.ticker,
        "date": req.date,
        "debug": req.debug,
        "selected_analysts": selected_analysts,
    }


def _run_meta(config: Dict[str, Any], trace: List[Dict[str, Any]], selected_analysts: List[str], started_at: datetime, finished_at: datetime, status: str, stages: Optional[List[Dict[str, Any]]] = None) -> Dict[str, Any]:
    duration_ms = int((finished_at - started_at).total_seconds() * 1000)
    provider = config.get("llm_provider")
    deep = config.get("deep_think_llm")
    quick = config.get("quick_think_llm")
    return {
        "status": status,
        "started_at": started_at.isoformat(),
        "finished_at": finished_at.isoformat(),
        "duration_ms": duration_ms,
        "trace_steps": len(trace),
        "enabled_analyst_count": len(selected_analysts),
        "provider": provider,
        "deep_think_llm": deep,
        "quick_think_llm": quick,
        "model_summary": f"{deep or '—'} / {quick or '—'}",
        "current_stage": next((stage["id"] for stage in (stages or []) if stage.get("status") == "running"), "portfolio_decision"),
        "completed_stage_count": sum(1 for stage in (stages or []) if stage.get("status") == "completed"),
        "total_stage_count": len(stages or []),
    }


def _decision_summary(decision: Any, final_state: Dict[str, Any]) -> Dict[str, Any]:
    raw = final_state.get("final_trade_decision", "")
    label = str(decision or "UNKNOWN").upper()
    rationale = _preview_text(raw or final_state.get("investment_plan") or final_state.get("trader_investment_plan"), 260)
    risk_hint = _preview_text(final_state.get("trader_investment_plan", ""), 180)
    if "BUY" in label:
        overall_score = 78
        trend_score = 74
        risk_score = 58
        sentiment_score = 66
        event_score = 63
        risk_level = "中等风险"
        recommended_action = "继续跟踪"
    elif "SELL" in label:
        overall_score = 34
        trend_score = 39
        risk_score = 82
        sentiment_score = 41
        event_score = 46
        risk_level = "风险升高"
        recommended_action = "建议减仓"
    elif "HOLD" in label:
        overall_score = 56
        trend_score = 54
        risk_score = 63
        sentiment_score = 52
        event_score = 50
        risk_level = "谨慎观察"
        recommended_action = "中性"
    else:
        overall_score = 50
        trend_score = 50
        risk_score = 50
        sentiment_score = 50
        event_score = 50
        risk_level = "数据不足"
        recommended_action = "继续跟踪"
    return {
        "label": label,
        "confidence": "medium",
        "raw_decision": raw,
        "rationale": rationale or "暂无可提取的摘要。",
        "thesis_bullets": [rationale] if rationale else [],
        "risk_bullets": [risk_hint] if risk_hint else [],
        "time_horizon": "短中期",
        "risk_level": risk_level,
        "recommended_action": recommended_action,
        "overall_score": overall_score,
        "factor_scores": {
            "trend": trend_score,
            "risk": risk_score,
            "sentiment": sentiment_score,
            "event": event_score,
        },
        "key_levels": {"support": [], "resistance": [], "stop_loss": [], "target": []},
    }


def _symbol_sources_payload(symbol: Dict[str, Any], akshare_quote: Optional[Dict[str, Any]] = None, akshare_used: bool = False) -> Dict[str, Any]:
    crosscheck = _quote_crosscheck_payload(symbol, akshare_quote)
    return {
        "primary_quote_source": "yahoo",
        "a_share_enhanced": _is_a_share_ticker(symbol.get("normalized_symbol") or symbol.get("ticker") or ""),
        "akshare_used": akshare_used,
        "quote_crosscheck": crosscheck,
    }


def _stock_profile_payload(
    ticker: str,
    normalized_symbol: str,
    yahoo_symbol: Dict[str, Any],
    akshare_board: Dict[str, Any],
    akshare_flow: Dict[str, Any],
    akshare_block: Dict[str, Any],
    akshare_inst: Dict[str, Any],
) -> Dict[str, Any]:
    board_data = akshare_board.get("data") if isinstance(akshare_board, dict) and "data" in akshare_board else akshare_board
    flow_data = akshare_flow.get("data") if isinstance(akshare_flow, dict) and "data" in akshare_flow else akshare_flow
    block_data = akshare_block.get("data") if isinstance(akshare_block, dict) and "data" in akshare_block else akshare_block
    inst_data = akshare_inst.get("data") if isinstance(akshare_inst, dict) and "data" in akshare_inst else akshare_inst

    market_context = _market_context_payload(yahoo_symbol, board_data if isinstance(board_data, dict) else None)
    quote_snapshot = {
        "yahoo_latest_price": yahoo_symbol.get("latest_price"),
        "currency": yahoo_symbol.get("currency", ""),
        "price_timestamp": yahoo_symbol.get("price_timestamp", ""),
        "change_percent": yahoo_symbol.get("change_percent"),
    }
    source_reconciliation = _quote_crosscheck_payload(
        yahoo_symbol,
        flow_data if isinstance(flow_data, dict) else None,
    )
    ownership_profile = {}
    if isinstance(inst_data, dict):
        raw_ownership = inst_data.get("ownership_profile", {})
        ownership_profile = raw_ownership if isinstance(raw_ownership, dict) else {"summary": raw_ownership}

    return {
        "ticker": _clean_ticker(ticker),
        "normalized_symbol": normalized_symbol,
        "market_type": market_context["market_type"],
        "basic_profile": {
            "name_en": yahoo_symbol.get("name_en", ""),
            "name_zh": yahoo_symbol.get("name_zh", ""),
            "exchange": yahoo_symbol.get("exchange", ""),
            "market": yahoo_symbol.get("market", ""),
            "industry": market_context.get("industry", ""),
            "sector": yahoo_symbol.get("sector", ""),
            "summary": yahoo_symbol.get("summary", ""),
        },
        "quote_snapshot": quote_snapshot,
        "source_reconciliation": source_reconciliation,
        "board_context": {
            "board": market_context.get("board", ""),
            "concepts": market_context.get("concepts", []),
            "raw": board_data or {},
        },
        "capital_flow": flow_data if isinstance(flow_data, dict) else ({"summary": flow_data} if flow_data else {}),
        "block_trades": block_data if isinstance(block_data, dict) else ({"summary": block_data} if block_data else {}),
        "ownership_profile": ownership_profile,
        "institutional_profile": inst_data if isinstance(inst_data, dict) else ({"summary": inst_data} if inst_data else {}),
        "risk_flags": [],
        "error": "",
    }


def _stage_definitions() -> List[Dict[str, Any]]:
    return [
        {"id": "symbol_validation", "title": "标的确认", "roles": ["system"]},
        {"id": "market_intake", "title": "市场与信息采集", "roles": ["Market Analyst", "News Analyst", "Social Media Analyst", "Fundamentals Analyst"]},
        {"id": "research_debate", "title": "研究辩论", "roles": ["Bull Researcher", "Bear Researcher", "Research Manager"]},
        {"id": "risk_review", "title": "风险讨论", "roles": ["Aggressive Analyst", "Conservative Analyst", "Neutral Analyst"]},
        {"id": "portfolio_decision", "title": "组合决策", "roles": ["Trader", "Portfolio Manager"]},
    ]


def _group_stage_outputs(node_outputs: List[Dict[str, Any]]) -> Dict[str, List[Dict[str, Any]]]:
    grouped: Dict[str, List[Dict[str, Any]]] = {stage["id"]: [] for stage in _stage_definitions()}
    for item in node_outputs:
        grouped.setdefault(item.get("stage_id") or "market_intake", []).append(item)
    return grouped


def _stage_summary(stage_id: str, outputs: List[Dict[str, Any]], symbol: Dict[str, Any], decision_summary: Dict[str, Any]) -> str:
    if stage_id == "symbol_validation":
        name = symbol.get("name_zh") or symbol.get("name_en") or symbol.get("ticker")
        sector = symbol.get("sector") or "未知板块"
        return f"已确认 {symbol.get('ticker')} / {name}，所属 {sector}。"
    if stage_id == "portfolio_decision":
        return str(decision_summary.get("rationale") or "已生成最终决策。")
    previews = [item.get("preview") for item in outputs if item.get("preview")]
    if not previews:
        return "该阶段暂无可展示摘要。"
    if len(previews) == 1:
        return previews[0]
    return f"本阶段共有 {len(outputs)} 份角色输出，优先摘要：{previews[0]}"


def _highlight_card(label: str, text: str) -> Dict[str, str]:
    return {"label": label, "text": text or "暂无可提取内容。"}


def _stage_highlights(stage_id: str, outputs: List[Dict[str, Any]], decision_summary: Dict[str, Any]) -> List[Dict[str, str]]:
    previews = [item.get("preview") for item in outputs if item.get("preview")]
    if stage_id == "symbol_validation":
        return [
            _highlight_card("结论", "标的校验完成，可进入正式研究。"),
            _highlight_card("驱动", "已确认公司、市场、板块与最新行情信息。"),
            _highlight_card("风险", "若 ticker 无效或映射错误，后续分析会失真。"),
        ]
    if stage_id == "portfolio_decision":
        return [
            _highlight_card("结论", str(decision_summary.get("rationale") or "已生成最终投资判断。")),
            _highlight_card("驱动", (decision_summary.get("thesis_bullets") or ["结合多角色研究输出形成交易判断。"])[0]),
            _highlight_card("风险", (decision_summary.get("risk_bullets") or ["需继续核对仓位、波动与执行风险。"])[0]),
        ]

    conclusion = previews[0] if previews else "该阶段暂无可展示摘要。"
    driver = previews[1] if len(previews) > 1 else "当前主要驱动来自本阶段核心角色的第一轮输出。"
    risk = previews[2] if len(previews) > 2 else "需要结合下一阶段讨论继续验证风险与反例。"
    return [
        _highlight_card("结论", conclusion),
        _highlight_card("驱动", driver),
        _highlight_card("风险", risk),
    ]


def _build_stages(node_outputs: List[Dict[str, Any]], trace: List[Dict[str, Any]], symbol: Dict[str, Any], decision_summary: Dict[str, Any]) -> List[Dict[str, Any]]:
    grouped = _group_stage_outputs(node_outputs)
    now = datetime.now(timezone.utc).isoformat()
    stages = []
    for index, stage in enumerate(_stage_definitions(), start=1):
        outputs = grouped.get(stage["id"], [])
        completed = stage["id"] == "symbol_validation" or bool(outputs)
        stages.append(
            {
                "id": stage["id"],
                "order": index,
                "title": stage["title"],
                "status": "completed" if completed else "pending",
                "active_roles": stage["roles"],
                "started_at": now if completed else None,
                "completed_at": now if completed else None,
                "summary": _stage_summary(stage["id"], outputs, symbol, decision_summary),
                "details": {
                    "highlights": _stage_highlights(stage["id"], outputs, decision_summary),
                    "outputs": outputs,
                    "trace_refs": [item.get("step") for item in trace if item.get("node") in stage["roles"]],
                },
            }
        )
    return stages


STOCK_DETAIL_HTML = ENHANCED_STOCK_DETAIL_HTML
HISTORY_HTML = ENHANCED_HISTORY_HTML
HISTORY_DETAIL_HTML = ENHANCED_HISTORY_DETAIL_HTML


@app.get("/", response_class=HTMLResponse)
def index() -> str:
    return HOME_HTML


@app.get("/research", response_class=HTMLResponse)
def research_page() -> str:
    return INDEX_HTML


@app.get("/stock/{ticker}", response_class=HTMLResponse)
def stock_detail_page(ticker: str) -> str:
    return STOCK_DETAIL_HTML


@app.get("/health")
def health() -> Dict[str, str]:
    _start_scheduler_once()
    return {"status": "ok"}


@app.post("/symbol/validate", response_model=SymbolValidateResponse)
def validate_symbol(req: SymbolValidateRequest) -> SymbolValidateResponse:
    return SymbolValidateResponse(**_validate_symbol_payload(req.ticker))


@app.post("/stock/profile", response_model=StockProfileResponse)
def stock_profile(request: StockProfileRequest) -> StockProfileResponse:
    ticker = _clean_ticker(request.ticker)
    if not ticker:
        raise HTTPException(status_code=400, detail="ticker is required")

    normalized_symbol = _normalize_lookup_symbol(ticker)
    yahoo_symbol = _validate_symbol_payload(ticker)

    akshare_board: Dict[str, Any] = {}
    akshare_flow: Dict[str, Any] = {}
    akshare_block: Dict[str, Any] = {}
    akshare_inst: Dict[str, Any] = {}
    risk_flags: List[str] = []

    if _is_a_share_ticker(ticker):
        akshare_board = _safe_akshare_vendor("get_akshare_board_context", normalized_symbol)
        akshare_flow = _safe_akshare_vendor("get_akshare_capital_flow", normalized_symbol, 5)
        akshare_block = _safe_akshare_vendor("get_akshare_block_trades", normalized_symbol, 30)
        akshare_inst = _safe_akshare_vendor("get_akshare_institutional_profile", normalized_symbol)

        if not any(item.get("ok") for item in [akshare_board, akshare_flow, akshare_block, akshare_inst] if isinstance(item, dict)):
            risk_flags.append("AkShare enhancement unavailable")

        for label, result in [
            ("board context", akshare_board),
            ("capital flow", akshare_flow),
            ("block trades", akshare_block),
            ("institutional profile", akshare_inst),
        ]:
            if isinstance(result, dict) and result.get("error"):
                risk_flags.append(f"AkShare {label} unavailable")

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
    if not yahoo_symbol.get("valid"):
        payload["error"] = yahoo_symbol.get("error_message", "unable to load stock profile")
    return StockProfileResponse(**payload)


def _build_run_response(req: RunRequest, task_id: Optional[str] = None) -> RunResponse:
    ticker = (req.ticker or "").strip()
    date = (req.date or "").strip()
    if not ticker:
        raise HTTPException(status_code=400, detail="ticker is required")
    if not date:
        raise HTTPException(status_code=400, detail="date is required")

    cfg = _build_config(req.config)
    selected = req.selected_analysts or ["market", "social", "news", "fundamentals"]
    symbol = _validate_symbol_payload(ticker)
    if not symbol.get("valid"):
        raise HTTPException(status_code=400, detail=symbol.get("error_message") or "invalid ticker")

    board_context_result = None
    akshare_used = False
    if _is_a_share_ticker(symbol.get("normalized_symbol") or ticker):
        board_context_result = _safe_akshare_vendor("get_akshare_board_context", symbol.get("normalized_symbol") or ticker)
        akshare_used = bool(board_context_result.get("ok"))

    market_context = _market_context_payload(symbol, board_context_result.get("data") if board_context_result else None)
    symbol_sources = _symbol_sources_payload(symbol, None, akshare_used=akshare_used)

    kwargs = {"debug": req.debug, "config": cfg}
    if req.selected_analysts:
        kwargs["selected_analysts"] = req.selected_analysts
    graph = TradingAgentsGraph(**kwargs)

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
    workflow = _workflow(selected, trace)
    decision_summary = _decision_summary(decision, final_state)
    node_outputs = _node_outputs(final_state)
    stages = _build_stages(node_outputs, trace, symbol, decision_summary)
    return RunResponse(
        decision=decision,
        request=_request_block(req, selected),
        symbol=symbol,
        symbol_sources=symbol_sources,
        market_context=market_context,
        config_used=cfg,
        run_meta=_run_meta(cfg, trace, selected, started_at, finished_at, "COMPLETED", stages),
        decision_summary=decision_summary,
        stages=stages,
        workflow=workflow,
        dataflows=_dataflows(),
        node_outputs=node_outputs,
        trace=_clip_text(_safe_json(trace), 8000),
        final_state=_clip_text(_safe_json(final_state), 20000),
        error={},
    )


def _run_progress_seed(req: RunRequest, symbol: Dict[str, Any]) -> Dict[str, Any]:
    selected = req.selected_analysts or ["market", "social", "news", "fundamentals"]
    selected_set = set(selected)
    analyst_roles = {
        "market": "Market Analyst",
        "news": "News Analyst",
        "social": "Social Media Analyst",
        "fundamentals": "Fundamentals Analyst",
    }

    stages = []
    for index, stage in enumerate(_stage_definitions(), start=1):
        stage_id = stage["id"]
        if stage_id == "symbol_validation":
            status = "completed"
            summary = _stage_summary(stage_id, [], symbol, {})
            details = {
                "highlights": _stage_highlights(stage_id, [], {}),
                "outputs": [symbol],
                "trace_refs": [],
            }
            active_roles = stage["roles"]
        elif stage_id == "market_intake":
            status = "running"
            summary = "正在收集和整理分析输入。"
            details = {
                "highlights": _stage_highlights(stage_id, [], {}),
                "outputs": [],
                "trace_refs": [],
            }
            active_roles = [role for key, role in analyst_roles.items() if key in selected_set] or stage["roles"]
        else:
            status = "pending"
            summary = "等待开始。"
            details = {
                "highlights": _stage_highlights(stage_id, [], {}),
                "outputs": [],
                "trace_refs": [],
            }
            active_roles = stage["roles"]

        stages.append(
            {
                "id": stage_id,
                "order": index,
                "title": stage["title"],
                "status": status,
                "active_roles": active_roles,
                "summary": summary,
                "details": details,
            }
        )

    return {
        "request": _request_block(req, selected),
        "symbol": symbol,
        "run_meta": {
            "status": "RUNNING",
            "current_stage": "market_intake",
            "completed_stage_count": 1,
            "total_stage_count": 5,
            "enabled_analyst_count": len(selected),
            "trace_steps": 0,
            "duration_ms": None,
        },
        "stages": stages,
    }


def _update_job_progress(
    task_id: str,
    current_stage: str,
    completed_stage_count: int,
    stage_summaries: Optional[Dict[str, str]] = None,
    trace_steps: Optional[int] = None,
) -> None:
    stage_summaries = stage_summaries or {}
    with RUN_JOBS_LOCK:
        job = RUN_JOBS.get(task_id)
        if not job:
            return

        stages = job.get("stages") or []
        current_index = next((index for index, stage in enumerate(stages) if stage.get("id") == current_stage), None)
        updated_stages = []
        for index, stage in enumerate(stages):
            stage_id = stage.get("id")
            updated_stage = dict(stage)
            if stage_id in stage_summaries:
                updated_stage["summary"] = stage_summaries[stage_id]
            if current_index is not None:
                if index < current_index:
                    updated_stage["status"] = "completed"
                elif index == current_index:
                    updated_stage["status"] = "running"
                elif updated_stage.get("status") != "completed":
                    updated_stage["status"] = "pending"
            updated_stages.append(updated_stage)

        job["status"] = "running"
        job["stages"] = updated_stages
        run_meta = dict(job.get("run_meta") or {})
        run_meta["status"] = "RUNNING"
        run_meta["current_stage"] = current_stage
        run_meta["completed_stage_count"] = completed_stage_count
        run_meta["total_stage_count"] = len(updated_stages) or run_meta.get("total_stage_count") or 0
        if trace_steps is not None:
            run_meta["trace_steps"] = trace_steps
        job["run_meta"] = run_meta
        job["updated_at"] = datetime.now(timezone.utc).isoformat()


def _run_analysis_job(task_id: str, req: RunRequest, source: str = "manual", watchlist_ticker: Optional[str] = None) -> None:
    try:
        with RUN_JOBS_LOCK:
            if task_id in RUN_JOBS:
                RUN_JOBS[task_id]["status"] = "running"
                RUN_JOBS[task_id]["source"] = source
                RUN_JOBS[task_id]["watchlist_ticker"] = watchlist_ticker or ""
                RUN_JOBS[task_id]["updated_at"] = datetime.now(timezone.utc).isoformat()
        response = _build_run_response(req, task_id=task_id)
        payload = response.model_dump()
        history_record = _persist_run_history(payload, task_id=task_id, status="completed")
        if watchlist_ticker:
            _update_watchlist_run_state(
                watchlist_ticker,
                last_auto_status="completed",
                last_history_id=history_record["history_id"],
                last_task_id=task_id,
            )
        with RUN_JOBS_LOCK:
            RUN_JOBS[task_id] = {
                "task_id": task_id,
                "history_id": history_record["history_id"],
                "status": "completed",
                "source": source,
                "watchlist_ticker": watchlist_ticker or "",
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
        if watchlist_ticker:
            _update_watchlist_run_state(
                watchlist_ticker,
                last_auto_status="failed",
                last_history_id=history_record["history_id"],
                last_task_id=task_id,
            )
        with RUN_JOBS_LOCK:
            RUN_JOBS[task_id] = {
                "task_id": task_id,
                "history_id": history_record["history_id"],
                "status": "failed",
                "source": source,
                "watchlist_ticker": watchlist_ticker or "",
                "error": {"detail": exc.detail, "status_code": exc.status_code},
                "updated_at": datetime.now(timezone.utc).isoformat(),
            }
    except Exception as exc:
        error_payload = {
            "request": _request_block(req, req.selected_analysts or ["market", "social", "news", "fundamentals"]),
            "symbol": {},
            "decision": "ERROR",
            "decision_summary": {"label": "ERROR", "rationale": f"TradingAgents run failed: {exc}"},
            "run_meta": {"status": "FAILED"},
            "stages": [],
            "workflow": [],
            "dataflows": [],
            "node_outputs": [],
            "trace": [],
            "final_state": {},
            "error": {"detail": f"TradingAgents run failed: {exc}", "status_code": 500},
        }
        history_record = _persist_run_history(error_payload, task_id=task_id, status="failed")
        if watchlist_ticker:
            _update_watchlist_run_state(
                watchlist_ticker,
                last_auto_status="failed",
                last_history_id=history_record["history_id"],
                last_task_id=task_id,
            )
        with RUN_JOBS_LOCK:
            RUN_JOBS[task_id] = {
                "task_id": task_id,
                "history_id": history_record["history_id"],
                "status": "failed",
                "source": source,
                "watchlist_ticker": watchlist_ticker or "",
                "error": {"detail": f"TradingAgents run failed: {exc}", "status_code": 500},
                "updated_at": datetime.now(timezone.utc).isoformat(),
            }


@app.post("/run/start")
def run_start(req: RunRequest) -> Dict[str, Any]:
    return _queue_run(req)


@app.get("/run/status/{task_id}")
def run_status(task_id: str) -> Dict[str, Any]:
    with RUN_JOBS_LOCK:
        job = RUN_JOBS.get(task_id)
    if not job:
        raise HTTPException(status_code=404, detail="run task not found")
    return job


@app.get("/api/home")
def home_data() -> Dict[str, Any]:
    _start_scheduler_once()
    timeline = _history_daily_groups()
    return {
        "watchlist": _watchlist_snapshot(),
        "recommendations": _recommendation_snapshot(),
        "timeline": timeline[:5],
        "today_count": timeline[0]["count"] if timeline else 0,
        "latest_day": timeline[0]["date"] if timeline else "",
    }


@app.get("/api/watchlist")
def watchlist_list() -> Dict[str, Any]:
    return {
        "items": _read_watchlist(),
        "scheduler": dict(SCHEDULER_STATE),
    }


@app.post("/api/watchlist")
def watchlist_add(req: WatchlistRequest) -> Dict[str, Any]:
    entry = _upsert_watchlist_entry(req.ticker, selected_analysts=req.selected_analysts, notes=req.notes)
    return {"ok": True, "item": entry}


@app.delete("/api/watchlist/{ticker}")
def watchlist_delete(ticker: str) -> Dict[str, Any]:
    removed = _remove_watchlist_entry(ticker)
    if not removed:
        raise HTTPException(status_code=404, detail="watchlist ticker not found")
    return {"ok": True, "ticker": _normalize_lookup_symbol(ticker)}


@app.get("/api/scheduler")
def scheduler_status() -> Dict[str, Any]:
    return dict(SCHEDULER_STATE)


@app.get("/api/ticker/{ticker}/latest-analysis")
def latest_analysis(ticker: str) -> Dict[str, Any]:
    rows = _history_rows_for_ticker(ticker)
    if not rows:
        return {"latest": {}, "recent_history": []}
    latest_row = rows[0]
    latest_payload = _load_history_payload(str(latest_row.get("history_id")))
    recent = []
    for row in rows[:5]:
        try:
            payload = _load_history_payload(str(row.get("history_id")))
            recent.append(_history_brief(payload, row))
        except Exception:
            continue
    return {
        "latest": _history_brief(latest_payload, latest_row),
        "recent_history": recent,
    }


@app.get("/history/daily")
def history_daily(ticker: str = "") -> List[Dict[str, Any]]:
    return _history_daily_groups(ticker)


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
                "summary": _ui_safe_message(row.get("summary"), "当前摘要暂不可用"),
                "detail_url": f"/history/{row.get('history_id')}",
            }
        )
    return results


@app.get("/history/{history_id}/payload")
def history_payload(history_id: str) -> Dict[str, Any]:
    return _load_history_payload(history_id)


@app.get("/history", response_class=HTMLResponse)
def history_page() -> str:
    return HISTORY_HTML


@app.get("/history/{history_id}", response_class=HTMLResponse)
def history_detail_page(history_id: str) -> str:
    return HISTORY_DETAIL_HTML


@app.post("/run", response_model=RunResponse)
def run(req: RunRequest) -> RunResponse:
    try:
        response = _build_run_response(req)
        _persist_run_history(response.model_dump(), status="completed")
        return response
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
        _persist_run_history(error_payload, status="failed")
        raise
    except Exception as exc:
        detail = f"TradingAgents run failed: {exc}"
        error_payload = {
            "request": _request_block(req, req.selected_analysts or ["market", "social", "news", "fundamentals"]),
            "symbol": {},
            "decision": "ERROR",
            "decision_summary": {"label": "ERROR", "rationale": detail},
            "run_meta": {"status": "FAILED"},
            "stages": [],
            "workflow": [],
            "dataflows": [],
            "node_outputs": [],
            "trace": [],
            "final_state": {},
            "error": {"detail": detail, "status_code": 500},
        }
        _persist_run_history(error_payload, status="failed")
        raise HTTPException(status_code=500, detail=detail)
