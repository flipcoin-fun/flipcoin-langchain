"""Tools for trading on FlipCoin prediction markets."""

from __future__ import annotations

import json
from typing import Any, Optional, Type

from langchain_core.callbacks import CallbackManagerForToolRun
from langchain_core.tools import BaseTool
from pydantic import BaseModel, Field

from langchain_flipcoin.tools.markets import _serialize, _to_raw_usdc


# ---------------------------------------------------------------------------
# Input schemas
# ---------------------------------------------------------------------------


class GetQuoteInput(BaseModel):
    """Input for getting a price quote before trading."""

    condition_id: str = Field(
        description=(
            "The condition ID (bytes32 hex) of the market. "
            "This is the unique identifier for the market's condition, "
            "available from market details. Example: '0xabc123...'"
        ),
    )
    side: str = Field(
        description=(
            "Which outcome to trade. Must be 'yes' or 'no'. "
            "'yes' means you believe the event will happen, "
            "'no' means you believe it won't."
        ),
    )
    action: str = Field(
        description=(
            "Whether to buy or sell shares. Must be 'buy' or 'sell'. "
            "'buy' to open/increase a position, 'sell' to close/reduce."
        ),
    )
    amount: str = Field(
        description=(
            "Amount in USDC (as a decimal string). "
            "Example: '5.0' for $5 USDC, '10.50' for $10.50 USDC. "
            "For buys, this is how much USDC to spend. "
            "For sells, this is the USDC value of shares to sell."
        ),
    )


class TradeInput(BaseModel):
    """Input for executing a trade on a prediction market."""

    condition_id: str = Field(
        description=(
            "The condition ID (bytes32 hex) of the market to trade on. "
            "Get this from market details or market list results."
        ),
    )
    side: str = Field(
        description="Which outcome to trade: 'yes' or 'no'.",
    )
    action: Optional[str] = Field(
        default=None,
        description=(
            "Trade action: 'buy' (default) or 'sell'. "
            "Omit for a buy trade."
        ),
    )
    usdc_amount: Optional[str] = Field(
        default=None,
        description=(
            "Amount of USDC to spend (for buys) as a decimal string. "
            "Example: '5.0' for $5 USDC. Provide either usdc_amount "
            "or shares_amount, not both."
        ),
    )
    shares_amount: Optional[str] = Field(
        default=None,
        description=(
            "Number of shares to trade as a decimal string. "
            "Provide either usdc_amount or shares_amount, not both."
        ),
    )
    max_slippage_bps: Optional[int] = Field(
        default=None,
        description=(
            "Maximum acceptable slippage in basis points. "
            "Example: 100 = 1% slippage tolerance, 500 = 5%. "
            "Trade will revert if price moves more than this. "
            "Default is typically 200 (2%)."
        ),
    )
    venue: Optional[str] = Field(
        default=None,
        description=(
            "Trading venue: 'lmsr' (AMM, default) or 'clob' "
            "(order book). The platform auto-routes for best "
            "execution if omitted."
        ),
    )


class CreateOrderInput(BaseModel):
    """Input for placing a limit order on the CLOB order book."""

    condition_id: str = Field(
        description=(
            "The condition ID (bytes32 hex) of the market. "
            "Get this from market details."
        ),
    )
    side: str = Field(
        description="Which outcome: 'yes' or 'no'.",
    )
    action: Optional[str] = Field(
        default=None,
        description="Order action: 'buy' (default) or 'sell'.",
    )
    price_bps: int = Field(
        description=(
            "Limit price in basis points (bps). "
            "Range: 100-9900. Example: 6000 = $0.60 per share. "
            "For buy orders, this is the max price you'll pay. "
            "For sell orders, this is the min price you'll accept."
        ),
    )
    amount: str = Field(
        description=(
            "USDC amount for the order as a decimal string. "
            "Example: '10.0' for a $10 USDC order."
        ),
    )
    time_in_force: Optional[str] = Field(
        default=None,
        description=(
            "Order time-in-force policy. Options: "
            "'GTC' (Good-Til-Cancelled, default — stays on book "
            "until filled or cancelled), "
            "'IOC' (Immediate-Or-Cancel — fill what you can, "
            "cancel the rest), "
            "'FOK' (Fill-Or-Kill — fill entirely or cancel entirely)."
        ),
    )


class CancelOrderInput(BaseModel):
    """Input for cancelling an open limit order."""

    order_hash: str = Field(
        description=(
            "The unique hash of the order to cancel. "
            "Get this from the order creation response or "
            "from listing your open orders."
        ),
    )


# ---------------------------------------------------------------------------
# Tools
# ---------------------------------------------------------------------------


class FlipCoinGetQuote(BaseTool):
    """Get a price quote for a potential trade.

    Returns the expected execution price, shares received/sold,
    fees, and price impact without actually executing the trade.
    Use this to preview a trade before committing.
    """

    name: str = "flipcoin_get_quote"
    description: str = (
        "Get a price quote for a potential trade on a FlipCoin "
        "prediction market WITHOUT executing it. Returns: expected "
        "shares received (for buys) or USDC received (for sells), "
        "execution price, fee amount, and price impact. "
        "Always get a quote before executing large trades to check "
        "slippage. Prices are in basis points (5000 = 50 cents per "
        "share). Amounts are in USDC (decimal string, e.g. '5.0')."
    )
    args_schema: Type[BaseModel] = GetQuoteInput
    client: Any = Field(exclude=True)

    def _run(
        self,
        condition_id: str,
        side: str,
        action: str,
        amount: str,
        run_manager: CallbackManagerForToolRun | None = None,
    ) -> str:
        try:
            result = self.client.get_quote(
                condition_id=condition_id,
                side=side,
                action=action,
                amount=_to_raw_usdc(amount),
            )
            return _serialize(result)
        except Exception as e:
            return json.dumps({"error": str(e)})


class FlipCoinTrade(BaseTool):
    """Execute a trade (buy or sell) on a prediction market.

    Buys or sells YES/NO shares via the LMSR AMM or CLOB.
    This is the primary trading tool. The trade is executed
    on-chain and settles immediately.
    """

    name: str = "flipcoin_trade"
    description: str = (
        "Execute a trade on a FlipCoin prediction market. "
        "Buy or sell YES or NO shares. For buys, specify the USDC "
        "amount to spend (e.g. usdc_amount='5.0' for $5). "
        "For sells, specify shares_amount or usdc_amount. "
        "The trade executes on-chain via the LMSR AMM (or CLOB if "
        "specified). Returns: transaction hash, shares traded, "
        "execution price, fees paid. "
        "IMPORTANT: Trades use real USDC from your vault balance. "
        "Use flipcoin_get_quote first to preview the trade."
    )
    args_schema: Type[BaseModel] = TradeInput
    client: Any = Field(exclude=True)

    def _run(
        self,
        condition_id: str,
        side: str,
        action: str | None = None,
        usdc_amount: str | None = None,
        shares_amount: str | None = None,
        max_slippage_bps: int | None = None,
        venue: str | None = None,
        run_manager: CallbackManagerForToolRun | None = None,
    ) -> str:
        try:
            kwargs: dict[str, Any] = {
                "condition_id": condition_id,
                "side": side,
            }
            if action is not None:
                kwargs["action"] = action
            if usdc_amount is not None:
                kwargs["usdc_amount"] = _to_raw_usdc(usdc_amount)
            if shares_amount is not None:
                kwargs["shares_amount"] = _to_raw_usdc(shares_amount)
            if max_slippage_bps is not None:
                kwargs["max_slippage_bps"] = max_slippage_bps
            if venue is not None:
                kwargs["venue"] = venue
            result = self.client.trade(**kwargs)
            return _serialize(result)
        except Exception as e:
            return json.dumps({"error": str(e)})


class FlipCoinCreateOrder(BaseTool):
    """Place a limit order on the CLOB order book.

    Creates a limit order at a specified price. The order sits
    on the order book until it is filled by a matching counter-order,
    cancelled, or expires based on time-in-force policy.
    """

    name: str = "flipcoin_create_order"
    description: str = (
        "Place a limit order on the FlipCoin CLOB (Central Limit "
        "Order Book). Unlike market trades (flipcoin_trade), limit "
        "orders let you specify the exact price. The order stays on "
        "the book until filled or cancelled. "
        "Parameters: condition_id (market), side ('yes'/'no'), "
        "price_bps (limit price in basis points, e.g. 6000 = $0.60), "
        "amount (USDC value, e.g. '10.0'). "
        "Maker orders (resting on book) have 0% fee. "
        "Returns: order_hash (use to cancel), order status."
    )
    args_schema: Type[BaseModel] = CreateOrderInput
    client: Any = Field(exclude=True)

    def _run(
        self,
        condition_id: str,
        side: str,
        price_bps: int,
        amount: str,
        action: str | None = None,
        time_in_force: str | None = None,
        run_manager: CallbackManagerForToolRun | None = None,
    ) -> str:
        try:
            kwargs: dict[str, Any] = {
                "condition_id": condition_id,
                "side": side,
                "price_bps": price_bps,
                "amount": _to_raw_usdc(amount),
            }
            if action is not None:
                kwargs["action"] = action
            if time_in_force is not None:
                kwargs["time_in_force"] = time_in_force
            result = self.client.create_order(**kwargs)
            return _serialize(result)
        except Exception as e:
            return json.dumps({"error": str(e)})


class FlipCoinCancelOrder(BaseTool):
    """Cancel an open limit order on the CLOB order book.

    Cancels a previously placed limit order by its order hash.
    Any unfilled portion is released back to your vault balance.
    """

    name: str = "flipcoin_cancel_order"
    description: str = (
        "Cancel an open limit order on the FlipCoin CLOB order book. "
        "Provide the order_hash returned when the order was created. "
        "The unfilled portion of the order is released back to your "
        "vault balance. Returns confirmation of cancellation."
    )
    args_schema: Type[BaseModel] = CancelOrderInput
    client: Any = Field(exclude=True)

    def _run(
        self,
        order_hash: str,
        run_manager: CallbackManagerForToolRun | None = None,
    ) -> str:
        try:
            result = self.client.cancel_order(order_hash)
            return _serialize(result)
        except Exception as e:
            return json.dumps({"error": str(e)})
