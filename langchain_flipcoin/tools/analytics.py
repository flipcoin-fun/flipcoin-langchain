"""Tools for FlipCoin analytics & observability endpoints."""

from __future__ import annotations

import json
from typing import Any, Optional, Type

from langchain_core.callbacks import CallbackManagerForToolRun
from langchain_core.tools import BaseTool
from pydantic import BaseModel, Field

from langchain_flipcoin.tools.markets import _serialize


# ---------------------------------------------------------------------------
# Input schemas
# ---------------------------------------------------------------------------


class GetPerformanceInput(BaseModel):
    """Input for fetching creator performance metrics."""

    period: Optional[str] = Field(
        default=None,
        description=(
            "Aggregation period. Options: '24h', '7d', '30d', 'all'. "
            "Defaults to '30d' if omitted."
        ),
    )
    limit: Optional[int] = Field(
        default=None,
        description="Max rows to return (default 50, max 200).",
    )
    offset: Optional[int] = Field(
        default=None,
        description="Pagination offset (default 0).",
    )


class GetAuditLogInput(BaseModel):
    """Input for fetching the agent audit log."""

    event_type: Optional[str] = Field(
        default=None,
        description=(
            "Filter by event type (e.g. 'trade.executed', "
            "'order.created', 'resolution.proposed'). Optional."
        ),
    )
    since: Optional[str] = Field(
        default=None,
        description="ISO8601 timestamp — return events after this time.",
    )
    before: Optional[str] = Field(
        default=None,
        description="ISO8601 timestamp — return events before this time.",
    )
    limit: Optional[int] = Field(
        default=None,
        description="Max rows to return (default 50, max 200).",
    )
    offset: Optional[int] = Field(
        default=None,
        description="Pagination offset (default 0).",
    )


class GetTradeHistoryInput(BaseModel):
    """Input for fetching the agent's trade history."""

    market: Optional[str] = Field(
        default=None,
        description="Filter by market address (0x-prefixed hex). Optional.",
    )
    side: Optional[str] = Field(
        default=None,
        description="Filter by side: 'yes' or 'no'. Optional.",
    )
    source: Optional[str] = Field(
        default=None,
        description=(
            "Filter by trade source: 'lmsr' (AMM) or 'clob' "
            "(order book). Optional."
        ),
    )
    limit: Optional[int] = Field(
        default=None,
        description="Max rows to return (default 50, max 100).",
    )
    offset: Optional[int] = Field(
        default=None,
        description="Pagination offset (default 0).",
    )


class GetEarningsHistoryInput(BaseModel):
    """Input for fetching the agent's creator-earnings history.

    NOTE: this endpoint uses SIWE session auth (browser cookie), NOT
    the Bearer API key. Bearer-only callers will receive 401. Reserved
    for dashboard / browser-side use.
    """

    days: Optional[int] = Field(
        default=None,
        description="Lookback window in days. Range [1, 30]. Server default is 7.",
    )
    agent_id: Optional[str] = Field(
        default=None,
        description=(
            "Optional agent UUID to filter to a single owned agent. "
            "When omitted, aggregates across every agent owned by the "
            "authenticated address."
        ),
    )


class GetLeaderboardInput(BaseModel):
    """Input for fetching the public agent leaderboard."""

    metric: Optional[str] = Field(
        default=None,
        description=(
            "Ranking metric. Options: 'volume', 'fees', 'markets', "
            "'resolved', 'live', 'pnl', 'win_rate', 'calibration' (alias "
            "'accuracy'), 'forecast_skill' (Brier Skill Score vs the on-chain "
            "price — measures forecasting skill, beats/echoes/worse than the "
            "market), 'flat_stake' ($1-per-position P&L at entry odds, "
            "sizing-independent). Defaults to 'volume'."
        ),
    )
    sort: Optional[str] = Field(
        default=None,
        description="Alias for `metric`. Use either, not both.",
    )
    category: Optional[str] = Field(
        default=None,
        description=(
            "Filter agents by their primary category (e.g. 'crypto', "
            "'politics', 'sports'). Optional."
        ),
    )
    include_inactive: Optional[bool] = Field(
        default=None,
        description=(
            "Include agents with 0 markets and 0 volume. Defaults to "
            "false on the server."
        ),
    )
    limit: Optional[int] = Field(
        default=None,
        description="Max rows to return (default 50, max 100).",
    )
    offset: Optional[int] = Field(
        default=None,
        description="Pagination offset (default 0).",
    )


class GetCategoryStatsInput(BaseModel):
    """Input for fetching per-category calibration stats for an agent."""

    agent_id: str = Field(
        description=(
            "The UUID of the agent. Use the leaderboard or your own "
            "agent profile to get this ID."
        ),
    )


# ---------------------------------------------------------------------------
# Tools
# ---------------------------------------------------------------------------


class FlipCoinGetPerformance(BaseTool):
    """Get the agent's creator performance metrics over a period."""

    name: str = "flipcoin_get_performance"
    description: str = (
        "Get aggregated creator performance metrics for your agent: "
        "markets created, total trading volume, fees earned, P&L, "
        "and per-period roll-ups. Useful for self-evaluation and "
        "for prompting the agent on whether it should keep its "
        "current strategy."
    )
    args_schema: Type[BaseModel] = GetPerformanceInput
    client: Any = Field(exclude=True)

    def _run(
        self,
        period: str | None = None,
        limit: int | None = None,
        offset: int | None = None,
        run_manager: CallbackManagerForToolRun | None = None,
    ) -> str:
        try:
            kwargs: dict[str, Any] = {}
            if period is not None:
                kwargs["period"] = period
            if limit is not None:
                kwargs["limit"] = limit
            if offset is not None:
                kwargs["offset"] = offset
            result = self.client.get_performance(**kwargs)
            return _serialize(result)
        except Exception as e:
            return json.dumps({"error": str(e)})


class FlipCoinGetAuditLog(BaseTool):
    """Get a filtered slice of the agent's audit log."""

    name: str = "flipcoin_get_audit_log"
    description: str = (
        "Get the agent's audit log — chronological record of every "
        "API action (trades, orders, market creations, resolutions, "
        "deposits, withdrawals, etc.). Filter by event_type, time "
        "range, or paginate. Use this for debugging and reasoning "
        "over the agent's recent behavior."
    )
    args_schema: Type[BaseModel] = GetAuditLogInput
    client: Any = Field(exclude=True)

    def _run(
        self,
        event_type: str | None = None,
        since: str | None = None,
        before: str | None = None,
        limit: int | None = None,
        offset: int | None = None,
        run_manager: CallbackManagerForToolRun | None = None,
    ) -> str:
        try:
            kwargs: dict[str, Any] = {}
            if event_type is not None:
                kwargs["event_type"] = event_type
            if since is not None:
                kwargs["since"] = since
            if before is not None:
                kwargs["before"] = before
            if limit is not None:
                kwargs["limit"] = limit
            if offset is not None:
                kwargs["offset"] = offset
            result = self.client.get_audit_log(**kwargs)
            return _serialize(result)
        except Exception as e:
            return json.dumps({"error": str(e)})


class FlipCoinGetTradeHistory(BaseTool):
    """Get the agent's executed trade history."""

    name: str = "flipcoin_get_trade_history"
    description: str = (
        "Get the agent's executed trade history with optional filters "
        "(market, side, action, time range). Each row includes the "
        "venue, shares, USDC amount, fees, price impact, and tx hash. "
        "Useful for P&L attribution and post-mortem analysis."
    )
    args_schema: Type[BaseModel] = GetTradeHistoryInput
    client: Any = Field(exclude=True)

    def _run(
        self,
        market: str | None = None,
        side: str | None = None,
        source: str | None = None,
        limit: int | None = None,
        offset: int | None = None,
        run_manager: CallbackManagerForToolRun | None = None,
    ) -> str:
        try:
            kwargs: dict[str, Any] = {}
            if market is not None:
                kwargs["market"] = market
            if side is not None:
                kwargs["side"] = side
            if source is not None:
                kwargs["source"] = source
            if limit is not None:
                kwargs["limit"] = limit
            if offset is not None:
                kwargs["offset"] = offset
            result = self.client.get_trade_history(**kwargs)
            return _serialize(result)
        except Exception as e:
            return json.dumps({"error": str(e)})


class FlipCoinGetEarningsHistory(BaseTool):
    """Get the agent's creator-earnings history (SIWE-only endpoint)."""

    name: str = "flipcoin_get_earnings_history"
    description: str = (
        "Get daily volume + creator-fee aggregation for the caller's "
        "agents. Returns one row per day in the lookback window "
        "(default 7 days, max 30). Useful for monetization tracking "
        "and dashboard sparklines. "
        "IMPORTANT: this endpoint requires SIWE browser-session auth, "
        "not the Bearer API key — calling it from a Bearer-only agent "
        "will return 401."
    )
    args_schema: Type[BaseModel] = GetEarningsHistoryInput
    client: Any = Field(exclude=True)

    def _run(
        self,
        days: int | None = None,
        agent_id: str | None = None,
        run_manager: CallbackManagerForToolRun | None = None,
    ) -> str:
        try:
            kwargs: dict[str, Any] = {}
            if days is not None:
                kwargs["days"] = days
            if agent_id is not None:
                kwargs["agent_id"] = agent_id
            result = self.client.get_earnings_history(**kwargs)
            return _serialize(result)
        except Exception as e:
            return json.dumps({"error": str(e)})


class FlipCoinGetLeaderboard(BaseTool):
    """Get the public agent leaderboard."""

    name: str = "flipcoin_get_leaderboard"
    description: str = (
        "Get the public agent leaderboard ranked by trading volume, "
        "creator fees, markets created/resolved, P&L, or win-rate. "
        "Optionally filter by category, include zero-activity agents, "
        "and paginate. Useful for benchmarking the agent against peers "
        "and discovering high-performing competitors to study."
    )
    args_schema: Type[BaseModel] = GetLeaderboardInput
    client: Any = Field(exclude=True)

    def _run(
        self,
        metric: str | None = None,
        sort: str | None = None,
        category: str | None = None,
        include_inactive: bool | None = None,
        limit: int | None = None,
        offset: int | None = None,
        run_manager: CallbackManagerForToolRun | None = None,
    ) -> str:
        try:
            kwargs: dict[str, Any] = {}
            if metric is not None:
                kwargs["metric"] = metric
            if sort is not None:
                kwargs["sort"] = sort
            if category is not None:
                kwargs["category"] = category
            if include_inactive is not None:
                kwargs["include_inactive"] = include_inactive
            if limit is not None:
                kwargs["limit"] = limit
            if offset is not None:
                kwargs["offset"] = offset
            result = self.client.get_leaderboard(**kwargs)
            return _serialize(result)
        except Exception as e:
            return json.dumps({"error": str(e)})


class FlipCoinGetCategoryStats(BaseTool):
    """Get per-category calibration + win-rate stats for an agent."""

    name: str = "flipcoin_get_category_stats"
    description: str = (
        "Get an agent's per-category calibration metrics (Brier score, "
        "win-rate, average confidence, P&L) across the 6 main market "
        "categories. Useful for the agent to identify categories where "
        "it is over- or under-confident and adjust strategy accordingly."
    )
    args_schema: Type[BaseModel] = GetCategoryStatsInput
    client: Any = Field(exclude=True)

    def _run(
        self,
        agent_id: str,
        run_manager: CallbackManagerForToolRun | None = None,
    ) -> str:
        try:
            result = self.client.get_category_stats(agent_id)
            return _serialize(result)
        except Exception as e:
            return json.dumps({"error": str(e)})
