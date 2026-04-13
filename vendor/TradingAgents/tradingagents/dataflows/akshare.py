from __future__ import annotations

from datetime import datetime, timedelta
from typing import Annotated, Any, Dict, List, Tuple

import pandas as pd

try:
    import akshare as ak
except ModuleNotFoundError as exc:  # pragma: no cover - exercised in runtime environments
    raise ModuleNotFoundError(
        "AkShare vendor support requires the 'akshare' package to be installed"
    ) from exc


def _normalize_a_share_symbol(ticker: str) -> Tuple[str, str]:
    raw = str(ticker or "").strip().upper()
    if not raw:
        raise ValueError("ticker is required")
    if "." in raw:
        code, suffix = raw.split(".", 1)
    else:
        code, suffix = raw, ""
    market = "sh" if suffix in {"SH", "SS"} else "sz"
    return code, market


def _stringify(value: Any) -> str:
    if value is None or (isinstance(value, float) and pd.isna(value)):
        return ""
    if hasattr(value, "isoformat"):
        return value.isoformat()
    return str(value)


def _safe_number(value: Any) -> Any:
    if value is None or (isinstance(value, float) and pd.isna(value)):
        return None
    return value.item() if hasattr(value, "item") else value


def _records(df: pd.DataFrame, limit: int | None = None) -> List[Dict[str, Any]]:
    if df is None or df.empty:
        return []
    rows = df.head(limit).to_dict("records") if limit else df.to_dict("records")
    normalized: List[Dict[str, Any]] = []
    for row in rows:
        normalized.append({str(key): _safe_number(value) for key, value in row.items()})
    return normalized


def _split_text_items(value: Any) -> List[str]:
    text = _stringify(value)
    if not text:
        return []
    items: List[str] = []
    for part in str(text).replace("；", "|").replace("，", "|").replace(",", "|").split("|"):
        cleaned = part.strip()
        if cleaned and cleaned not in items:
            items.append(cleaned)
    return items



def get_akshare_board_context(
    ticker: Annotated[str, "A-share ticker symbol"],
):
    code, _market = _normalize_a_share_symbol(ticker)
    info_df = ak.stock_individual_info_em(symbol=code)
    info_items = {
        str(row.get("item")): _safe_number(row.get("value"))
        for row in info_df.to_dict("records")
    }

    industry_matches = _split_text_items(info_items.get("行业"))
    concept_matches = _split_text_items(info_items.get("概念板块"))

    return {
        "symbol": code,
        "name": _stringify(info_items.get("股票简称")),
        "industry": industry_matches[0] if industry_matches else _stringify(info_items.get("行业")),
        "industry_boards": industry_matches,
        "concepts": concept_matches,
        "listing_date": _stringify(info_items.get("上市时间")),
        "total_shares": _safe_number(info_items.get("总股本")),
        "float_shares": _safe_number(info_items.get("流通股")),
        "total_market_value": _safe_number(info_items.get("总市值")),
        "float_market_value": _safe_number(info_items.get("流通市值")),
        "raw": info_items,
    }


def get_akshare_capital_flow(
    ticker: Annotated[str, "A-share ticker symbol"],
    lookback_days: Annotated[int, "Number of recent trading days"] = 5,
):
    code, market = _normalize_a_share_symbol(ticker)
    df = ak.stock_individual_fund_flow(stock=code, market=market)
    recent_df = df.tail(max(int(lookback_days or 5), 1)).copy()
    recent_records = _records(recent_df)
    latest = recent_records[-1] if recent_records else {}

    return {
        "symbol": code,
        "lookback_days": max(int(lookback_days or 5), 1),
        "latest_price": latest.get("收盘价"),
        "latest_change_percent": latest.get("涨跌幅"),
        "main_net_inflow": latest.get("主力净流入-净额"),
        "main_net_inflow_ratio": latest.get("主力净流入-净占比"),
        "latest": latest,
        "recent": recent_records,
    }


def get_akshare_block_trades(
    ticker: Annotated[str, "A-share ticker symbol"],
    lookback_days: Annotated[int, "Number of recent trading days"] = 30,
):
    code, _market = _normalize_a_share_symbol(ticker)
    end_date = datetime.now().strftime("%Y%m%d")
    start_date = (datetime.now() - timedelta(days=max(int(lookback_days or 30), 1) * 2)).strftime("%Y%m%d")
    df = ak.stock_dzjy_mrmx(symbol="A股", start_date=start_date, end_date=end_date)
    if df is None or df.empty:
        return {"symbol": code, "lookback_days": max(int(lookback_days or 30), 1), "recent": []}

    symbol_df = df[df["证券代码"].astype(str).str.zfill(6) == code].copy()
    recent_records = _records(symbol_df.sort_values(by="交易日期", ascending=False), limit=max(int(lookback_days or 30), 1))
    latest = recent_records[0] if recent_records else {}

    return {
        "symbol": code,
        "lookback_days": max(int(lookback_days or 30), 1),
        "count": len(recent_records),
        "latest_discount_premium": latest.get("折溢率"),
        "latest_amount": latest.get("成交额"),
        "recent": recent_records,
    }


def get_akshare_institutional_profile(
    ticker: Annotated[str, "A-share ticker symbol"],
):
    code, _market = _normalize_a_share_symbol(ticker)
    main_holders_df = ak.stock_main_stock_holder(stock=code)
    fund_holders_df = ak.stock_fund_stock_holder(symbol=code)

    main_holders = _records(main_holders_df, limit=10)
    fund_holders = _records(fund_holders_df, limit=10)
    top_holder = main_holders[0] if main_holders else {}

    ownership_profile = {
        "top_holder": top_holder.get("股东名称", ""),
        "top_holder_ratio": top_holder.get("持股比例"),
        "holder_count": top_holder.get("股东总数"),
        "average_holding": top_holder.get("平均持股数"),
        "fund_holder_count": len(fund_holders),
    }

    return {
        "symbol": code,
        "ownership_profile": ownership_profile,
        "main_holders": main_holders,
        "fund_holders": fund_holders,
    }
