"""Tools for managing the agent's FlipCoin portfolio."""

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


class GetPortfolioInput(BaseModel):
    """Input for fetching the agent's portfolio."""

    status: Optional[str] = Field(
        default=None,
        description=(
            "Filter positions by market status. "
            "Options: 'open' (active positions), 'resolved' "
            "(markets that have been resolved — may have unredeemed "
            "payouts). Leave empty to get all positions."
        ),
    )


class RedeemPositionsInput(BaseModel):
    """Input for redeeming winning shares after market resolution."""

    condition_id: str = Field(
        description=(
            "The condition ID (bytes32 hex) of the resolved market. "
            "You can only redeem shares from markets that have been "
            "fully resolved (status = 'resolved'). Use "
            "flipcoin_get_portfolio with status='resolved' to find "
            "redeemable positions."
        ),
    )


class RedeemPositionsBatchInput(BaseModel):
    """Input for batch-redeeming winning shares from multiple markets."""

    condition_ids: list[str] = Field(
        description=(
            "List of condition IDs (bytes32 hex) of resolved markets "
            "to redeem in a single call. Up to 10 entries. All markets "
            "must be in status 'resolved'."
        ),
    )


# ---------------------------------------------------------------------------
# Tools
# ---------------------------------------------------------------------------


class FlipCoinGetPortfolio(BaseTool):
    """Get the agent's current portfolio of prediction market positions.

    Returns all positions across markets, including shares held,
    current value, cost basis, and unrealized P&L. Also includes
    portfolio totals.
    """

    name: str = "flipcoin_get_portfolio"
    description: str = (
        "Get your current FlipCoin portfolio — all prediction market "
        "positions. Returns for each position: market question, side "
        "(YES/NO), shares held, average entry price, current price, "
        "current value in USDC, unrealized profit/loss. Also returns "
        "portfolio totals (total value, total P&L). "
        "Filter by status='open' for active positions or "
        "status='resolved' to find positions eligible for redemption."
    )
    args_schema: Type[BaseModel] = GetPortfolioInput
    client: Any = Field(exclude=True)

    def _run(
        self,
        status: str | None = None,
        run_manager: CallbackManagerForToolRun | None = None,
    ) -> str:
        try:
            kwargs: dict[str, Any] = {}
            if status is not None:
                kwargs["status"] = status
            result = self.client.get_portfolio(**kwargs)
            return _serialize(result)
        except Exception as e:
            return json.dumps({"error": str(e)})


class FlipCoinRedeemPositions(BaseTool):
    """Redeem winning shares from a resolved prediction market.

    After a market is resolved, holders of the winning side's
    shares can redeem them for USDC ($1 per winning share).
    Losing shares are worth $0.
    """

    name: str = "flipcoin_redeem_positions"
    description: str = (
        "Redeem winning shares from a resolved FlipCoin market for "
        "USDC. After a market resolves, winning shares are worth $1 "
        "each and losing shares are worth $0. This tool cashes out "
        "your winning position. The USDC payout is deposited to your "
        "vault balance. "
        "IMPORTANT: Only works on markets with status 'resolved'. "
        "Use flipcoin_get_portfolio with status='resolved' first "
        "to find redeemable positions."
    )
    args_schema: Type[BaseModel] = RedeemPositionsInput
    client: Any = Field(exclude=True)

    def _run(
        self,
        condition_id: str,
        run_manager: CallbackManagerForToolRun | None = None,
    ) -> str:
        try:
            result = self.client.redeem_positions(condition_id)
            return _serialize(result)
        except Exception as e:
            return json.dumps({"error": str(e)})


class FlipCoinRedeemPositionsBatch(BaseTool):
    """Redeem winning shares from multiple resolved markets in one call.

    Equivalent to calling flipcoin_redeem_positions repeatedly, but
    issued as a single API request. Up to 10 condition IDs per call.
    """

    name: str = "flipcoin_redeem_positions_batch"
    description: str = (
        "Batch-redeem winning shares from up to 10 resolved FlipCoin "
        "markets in a single call. Each winning share pays $1 USDC; "
        "losing shares pay $0. Provide a list of condition IDs. All "
        "markets must be in status 'resolved'. Use "
        "flipcoin_get_portfolio with status='resolved' to discover "
        "redeemable positions, then batch them here for efficiency."
    )
    args_schema: Type[BaseModel] = RedeemPositionsBatchInput
    client: Any = Field(exclude=True)

    def _run(
        self,
        condition_ids: list[str],
        run_manager: CallbackManagerForToolRun | None = None,
    ) -> str:
        try:
            result = self.client.redeem_positions_batch(condition_ids)
            return _serialize(result)
        except Exception as e:
            return json.dumps({"error": str(e)})
