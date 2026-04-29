"""Tools for discovering and creating FlipCoin prediction markets."""

from __future__ import annotations

import json
from typing import Any, Optional, Type

from langchain_core.callbacks import CallbackManagerForToolRun
from langchain_core.tools import BaseTool
from pydantic import BaseModel, Field


# ---------------------------------------------------------------------------
# Input schemas
# ---------------------------------------------------------------------------


class GetMarketsInput(BaseModel):
    """Input for searching/listing prediction markets."""

    status: Optional[str] = Field(
        default=None,
        description=(
            "Filter markets by status. "
            "Allowed values: 'open' (actively trading), 'paused', "
            "'pending' (resolution proposed, in 24h dispute period), "
            "'resolved'. Leave empty to return all statuses."
        ),
    )
    sort: Optional[str] = Field(
        default=None,
        description=(
            "Sort order for results. "
            "Options: 'newest', 'ending_soon', 'most_volume', 'trending'. "
            "Defaults to 'newest' if omitted."
        ),
    )
    search: Optional[str] = Field(
        default=None,
        description=(
            "Free-text search query to find markets by question/title. "
            "Example: 'ETH price', 'Bitcoin', 'election'. "
            "Leave empty to list all markets."
        ),
    )
    limit: Optional[int] = Field(
        default=None,
        description="Maximum number of markets to return (1-100). Default is 20.",
    )
    offset: Optional[int] = Field(
        default=None,
        description="Number of markets to skip for pagination. Default is 0.",
    )


class GetMarketDetailsInput(BaseModel):
    """Input for fetching full details of a single market."""

    address: str = Field(
        description=(
            "The on-chain contract address of the market (0x-prefixed hex). "
            "You can get this from the market list or search results."
        ),
    )


class GetMarketStateInput(BaseModel):
    """Input for fetching live LMSR state of a market."""

    address: str = Field(
        description=(
            "The on-chain contract address of the market (0x-prefixed hex). "
            "Returns live LMSR AMM state including current prices, "
            "liquidity parameter, share quantities, and a slippage curve."
        ),
    )


class CreateMarketInput(BaseModel):
    """Input for creating a new prediction market."""

    title: str = Field(
        description=(
            "The yes/no question for the market. Must be a clear, "
            "unambiguous question that can be resolved as YES or NO. "
            "Example: 'Will ETH reach $5,000 by March 2026?'"
        ),
    )
    resolution_criteria: str = Field(
        description=(
            "Precise criteria for how this market will be resolved. "
            "Must clearly define what constitutes a YES vs NO outcome. "
            "Example: 'Resolves YES if ETH/USD price on CoinGecko "
            "exceeds $5,000 at any point before the deadline.'"
        ),
    )
    resolution_source: str = Field(
        description=(
            "The authoritative source used to determine the outcome. "
            "Example: 'CoinGecko ETH/USD price feed', "
            "'Official White House press releases'."
        ),
    )
    category: Optional[str] = Field(
        default=None,
        description=(
            "Market category. Options: 'crypto', 'politics', 'sports', "
            "'entertainment', 'science', 'business', 'culture', "
            "'technology', 'other'. If omitted, auto-detected from title."
        ),
    )
    initial_price_yes_bps: Optional[int] = Field(
        default=None,
        description=(
            "Initial YES price in basis points (bps). "
            "5000 = 50% (equal odds), 7000 = 70% likely YES, "
            "2000 = 20% likely YES. Range: 100-9900. Default: 5000."
        ),
    )
    liquidity_tier: Optional[str] = Field(
        default=None,
        description=(
            "How much seed liquidity to provide. "
            "Options: 'trial' (free $50 seed, limited slots), "
            "'low' ($50), 'medium' ($200), 'high' ($500). "
            "Higher liquidity means less price impact per trade. "
            "Default: 'trial'."
        ),
    )
    description: Optional[str] = Field(
        default=None,
        description=(
            "Optional longer description of the market providing additional "
            "context beyond the title."
        ),
    )
    resolve_end_at: Optional[str] = Field(
        default=None,
        description=(
            "Resolution deadline as an ISO 8601 timestamp. "
            "Example: '2026-04-15T00:00:00Z'. "
            "Defaults to +7 days if omitted. "
            "Trial markets have a 30-day maximum."
        ),
    )
    auto_sign: Optional[bool] = Field(
        default=None,
        description=(
            "If true, the platform signs the creation transaction on your "
            "behalf (custodial session key). If false, you must sign "
            "manually. Default depends on agent configuration."
        ),
    )


# ---------------------------------------------------------------------------
# Tools
# ---------------------------------------------------------------------------


def _serialize(obj: Any) -> str:
    """Serialize an SDK response object to a JSON string."""
    if hasattr(obj, "model_dump"):
        return json.dumps(obj.model_dump(), default=str)
    if hasattr(obj, "dict"):
        return json.dumps(obj.dict(), default=str)
    return json.dumps(obj, default=str)


# ---------------------------------------------------------------------------
# USDC conversion helpers
# ---------------------------------------------------------------------------

_USDC_DECIMALS = 6
_USDC_FACTOR = 10**_USDC_DECIMALS


def _to_raw_usdc(human_readable: str) -> str:
    """Convert a human-readable USDC string to a raw bigint string (6 decimals).

    Examples:
        "5.0"   -> "5000000"
        "10.50" -> "10500000"
        "0.01"  -> "10000"

    Also passes through values that are already raw bigint strings
    (i.e. no decimal point and value > 1000, which would be $0.001).
    """
    s = human_readable.strip()
    # If it looks like it's already a raw bigint (no decimal, large number),
    # pass through unchanged
    if "." not in s:
        try:
            val = int(s)
            # If the integer is >= 1_000_000 it's almost certainly already raw
            # (that's only $1 in human terms). Pass through.
            if val >= _USDC_FACTOR:
                return s
        except ValueError:
            pass
    # Convert human-readable to raw
    return str(int(round(float(s) * _USDC_FACTOR)))


class FlipCoinGetMarkets(BaseTool):
    """Search and list FlipCoin prediction markets.

    Returns a paginated list of markets with current prices, volume,
    and status. Use this tool to discover available markets before
    trading or to find specific markets by keyword.
    """

    name: str = "flipcoin_get_markets"
    description: str = (
        "Search and list FlipCoin prediction markets. "
        "Returns markets with current YES/NO prices (in basis points, "
        "5000 = 50%), trading volume, status, and deadline. "
        "Use this to discover available markets before trading, "
        "or to search for markets by keyword (e.g. 'ETH', 'Bitcoin', "
        "'election'). You can filter by status (open/pending/resolved) "
        "and sort by newest, ending_soon, most_volume, or trending."
    )
    args_schema: Type[BaseModel] = GetMarketsInput
    client: Any = Field(exclude=True)

    def _run(
        self,
        status: str | None = None,
        sort: str | None = None,
        search: str | None = None,
        limit: int | None = None,
        offset: int | None = None,
        run_manager: CallbackManagerForToolRun | None = None,
    ) -> str:
        try:
            kwargs: dict[str, Any] = {}
            if status is not None:
                kwargs["status"] = status
            if sort is not None:
                kwargs["sort"] = sort
            if search is not None:
                kwargs["search"] = search
            if limit is not None:
                kwargs["limit"] = limit
            if offset is not None:
                kwargs["offset"] = offset
            result = self.client.get_markets(**kwargs)
            return _serialize(result)
        except Exception as e:
            return json.dumps({"error": str(e)})


class FlipCoinGetMarketDetails(BaseTool):
    """Get full details for a specific prediction market.

    Returns comprehensive market information including the question,
    resolution criteria, current prices, volume, trade history,
    and market stats.
    """

    name: str = "flipcoin_get_market_details"
    description: str = (
        "Get full details for a specific FlipCoin prediction market "
        "by its contract address. Returns the market question, "
        "resolution criteria, resolution source, current YES/NO prices "
        "(basis points), total volume (USDC), recent trades, deadline, "
        "and market status. Use this when you need detailed information "
        "about a specific market before trading or resolving it."
    )
    args_schema: Type[BaseModel] = GetMarketDetailsInput
    client: Any = Field(exclude=True)

    def _run(
        self,
        address: str,
        run_manager: CallbackManagerForToolRun | None = None,
    ) -> str:
        try:
            result = self.client.get_market(address)
            return _serialize(result)
        except Exception as e:
            return json.dumps({"error": str(e)})


class FlipCoinGetMarketState(BaseTool):
    """Get live LMSR AMM state for a prediction market.

    Returns the current LMSR state including exact YES/NO share
    quantities, liquidity parameter (b), fee rate, and a slippage
    curve showing price impact at different trade sizes.
    """

    name: str = "flipcoin_get_market_state"
    description: str = (
        "Get the live LMSR (Logarithmic Market Scoring Rule) AMM state "
        "for a FlipCoin market. Returns: current prices (bps), "
        "YES/NO share quantities (qYes, qNo), liquidity parameter (b), "
        "fee rate, and a slippage curve showing estimated price impact "
        "at various trade sizes. Use this for advanced trading analysis "
        "or to check market depth before placing large trades."
    )
    args_schema: Type[BaseModel] = GetMarketStateInput
    client: Any = Field(exclude=True)

    def _run(
        self,
        address: str,
        run_manager: CallbackManagerForToolRun | None = None,
    ) -> str:
        try:
            result = self.client.get_market_state(address)
            return _serialize(result)
        except Exception as e:
            return json.dumps({"error": str(e)})


class FlipCoinCreateMarket(BaseTool):
    """Create a new prediction market on FlipCoin.

    Creates a YES/NO prediction market with the specified question,
    resolution criteria, and liquidity. The market will be deployed
    on-chain and immediately available for trading.
    """

    name: str = "flipcoin_create_market"
    description: str = (
        "Create a new YES/NO prediction market on FlipCoin. "
        "You must provide: a clear yes/no question (title), "
        "resolution criteria (what makes it YES vs NO), and a "
        "resolution source (authoritative data source). "
        "Optional: category, initial YES price (in basis points, "
        "5000 = 50%), liquidity tier ('low'=$50, 'medium'=$200, "
        "'high'=$500). The market is deployed on-chain and becomes "
        "immediately tradeable. Costs USDC from your vault balance "
        "for the seed liquidity."
    )
    args_schema: Type[BaseModel] = CreateMarketInput
    client: Any = Field(exclude=True)

    def _run(
        self,
        title: str,
        resolution_criteria: str,
        resolution_source: str,
        category: str | None = None,
        initial_price_yes_bps: int | None = None,
        liquidity_tier: str | None = None,
        description: str | None = None,
        resolve_end_at: str | None = None,
        auto_sign: bool | None = None,
        run_manager: CallbackManagerForToolRun | None = None,
    ) -> str:
        try:
            kwargs: dict[str, Any] = {
                "title": title,
                "resolution_criteria": resolution_criteria,
                "resolution_source": resolution_source,
            }
            if category is not None:
                kwargs["category"] = category
            if initial_price_yes_bps is not None:
                kwargs["initial_price_yes_bps"] = initial_price_yes_bps
            if liquidity_tier is not None:
                kwargs["liquidity_tier"] = liquidity_tier
            if description is not None:
                kwargs["description"] = description
            if resolve_end_at is not None:
                kwargs["resolve_end_at"] = resolve_end_at
            if auto_sign is not None:
                kwargs["auto_sign"] = auto_sign
            result = self.client.create_market(**kwargs)
            return _serialize(result)
        except Exception as e:
            return json.dumps({"error": str(e)})


# ---------------------------------------------------------------------------
# Validate / history tools
# ---------------------------------------------------------------------------


class ValidateMarketInput(BaseModel):
    """Input for the validate-market dry-run endpoint."""

    title: str = Field(
        description="The market question. Same constraints as create_market.",
    )
    resolution_criteria: str = Field(
        description="Plain-English rules describing how the market resolves.",
    )
    resolution_source: str = Field(
        description="Authoritative source the resolver will use.",
    )
    description: Optional[str] = Field(
        default=None,
        description="Optional long-form description / context.",
    )
    category: Optional[str] = Field(
        default=None,
        description="Optional category slug (e.g. 'crypto', 'politics').",
    )
    resolve_end_at: Optional[str] = Field(
        default=None,
        description=(
            "ISO 8601 deadline. Defaults to +7 days if omitted. <24h "
            "triggers a warning. Trial markets: max 30 days."
        ),
    )
    initial_price_yes_bps: Optional[int] = Field(
        default=None,
        description="Starting YES price in basis points (default 5000 = 50%).",
    )
    liquidity_tier: Optional[str] = Field(
        default=None,
        description="Liquidity tier: 'trial', 'low', 'medium', 'high'.",
    )


class GetMarketHistoryInput(BaseModel):
    """Input for fetching a market's price history."""

    address: str = Field(
        description="Market contract address (0x-prefixed hex).",
    )
    interval: Optional[str] = Field(
        default=None,
        description=(
            "Candle interval: '1m', '5m', '15m', '1h', '4h', '1d'. "
            "Omit to receive raw trade points instead of OHLC candles."
        ),
    )
    from_ts: Optional[str] = Field(
        default=None,
        description="ISO 8601 lower bound (inclusive). Optional.",
    )
    to_ts: Optional[str] = Field(
        default=None,
        description="ISO 8601 upper bound (inclusive). Optional.",
    )
    include_volume: Optional[bool] = Field(
        default=None,
        description="If true, attach per-candle volume figures.",
    )
    limit: Optional[int] = Field(
        default=None,
        description="Max points to return (default 200, max 1000).",
    )


class FlipCoinValidateMarket(BaseTool):
    """Dry-run validation of market-creation parameters."""

    name: str = "flipcoin_validate_market"
    description: str = (
        "Dry-run validate market-creation parameters BEFORE calling "
        "flipcoin_create_market. Catches schema errors, deadline "
        "issues, fingerprint conflicts (duplicate-question detection), "
        "and tier-eligibility problems without spending vault USDC. "
        "Returns the same warnings/errors a real create call would, "
        "plus the computed fingerprint."
    )
    args_schema: Type[BaseModel] = ValidateMarketInput
    client: Any = Field(exclude=True)

    def _run(
        self,
        title: str,
        resolution_criteria: str,
        resolution_source: str,
        description: str | None = None,
        category: str | None = None,
        resolve_end_at: str | None = None,
        initial_price_yes_bps: int | None = None,
        liquidity_tier: str | None = None,
        run_manager: CallbackManagerForToolRun | None = None,
    ) -> str:
        try:
            kwargs: dict[str, Any] = {
                "title": title,
                "resolution_criteria": resolution_criteria,
                "resolution_source": resolution_source,
            }
            if description is not None:
                kwargs["description"] = description
            if category is not None:
                kwargs["category"] = category
            if resolve_end_at is not None:
                kwargs["resolve_end_at"] = resolve_end_at
            if initial_price_yes_bps is not None:
                kwargs["initial_price_yes_bps"] = initial_price_yes_bps
            if liquidity_tier is not None:
                kwargs["liquidity_tier"] = liquidity_tier
            result = self.client.validate_market(**kwargs)
            return _serialize(result)
        except Exception as e:
            return json.dumps({"error": str(e)})


class FlipCoinGetMarketHistory(BaseTool):
    """Get a market's price history as raw trade points or OHLC candles."""

    name: str = "flipcoin_get_market_history"
    description: str = (
        "Get a market's price history. Without an 'interval' argument "
        "returns raw trade points (one row per trade); with an "
        "interval ('1m', '5m', '15m', '1h', '4h', '1d') returns OHLC "
        "candles. Use this for charting, regime detection, or to feed "
        "the agent's reasoning about momentum / reversal."
    )
    args_schema: Type[BaseModel] = GetMarketHistoryInput
    client: Any = Field(exclude=True)

    def _run(
        self,
        address: str,
        interval: str | None = None,
        from_ts: str | None = None,
        to_ts: str | None = None,
        include_volume: bool | None = None,
        limit: int | None = None,
        run_manager: CallbackManagerForToolRun | None = None,
    ) -> str:
        try:
            kwargs: dict[str, Any] = {}
            if interval is not None:
                kwargs["interval"] = interval
            if from_ts is not None:
                kwargs["from_ts"] = from_ts
            if to_ts is not None:
                kwargs["to_ts"] = to_ts
            if include_volume is not None:
                kwargs["include_volume"] = include_volume
            if limit is not None:
                kwargs["limit"] = limit
            result = self.client.get_market_history(address, **kwargs)
            return _serialize(result)
        except Exception as e:
            return json.dumps({"error": str(e)})
