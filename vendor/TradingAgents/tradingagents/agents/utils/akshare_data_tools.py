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
