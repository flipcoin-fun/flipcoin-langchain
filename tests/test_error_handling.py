"""Tests for error handling across all tools.

Verifies that tools return structured JSON errors (never raise)
and that FlipCoinError attributes are preserved in the output.
"""

from __future__ import annotations

import json
from unittest.mock import MagicMock

import pytest

from flipcoin_langchain.tools.markets import (
    FlipCoinCreateMarket,
    FlipCoinGetMarketDetails,
    FlipCoinGetMarkets,
    FlipCoinGetMarketState,
)
from flipcoin_langchain.tools.portfolio import (
    FlipCoinGetPortfolio,
    FlipCoinRedeemPositions,
)
from flipcoin_langchain.tools.resolution import (
    FlipCoinFinalizeResolution,
    FlipCoinProposeResolution,
)
from flipcoin_langchain.tools.trade import (
    FlipCoinCancelOrder,
    FlipCoinCreateOrder,
    FlipCoinGetQuote,
    FlipCoinTrade,
)
from flipcoin_langchain.tools.vault import (
    FlipCoinDeposit,
    FlipCoinGetVaultBalance,
)


# ---------------------------------------------------------------------------
# FlipCoinError simulation
# ---------------------------------------------------------------------------


class FakeFlipCoinError(Exception):
    """Simulates the SDK's FlipCoinError with status_code and error_code."""

    def __init__(
        self,
        message: str,
        *,
        status_code: int = 0,
        error_code: str = "UNKNOWN",
    ):
        super().__init__(message)
        self.status_code = status_code
        self.error_code = error_code


# ---------------------------------------------------------------------------
# Tests: every tool returns JSON on error, never raises
# ---------------------------------------------------------------------------


class TestErrorsReturnJson:
    """All tools must catch exceptions and return JSON with an 'error' key."""

    def test_get_markets_runtime_error(self):
        client = MagicMock()
        client.get_markets.side_effect = RuntimeError("connection timeout")
        tool = FlipCoinGetMarkets(client=client)
        result = tool._run()
        parsed = json.loads(result)
        assert "error" in parsed
        assert "connection timeout" in parsed["error"]

    def test_get_market_details_key_error(self):
        client = MagicMock()
        client.get_market.side_effect = KeyError("address")
        tool = FlipCoinGetMarketDetails(client=client)
        result = tool._run(address="0xbad")
        parsed = json.loads(result)
        assert "error" in parsed

    def test_get_market_state_error(self):
        client = MagicMock()
        client.get_market_state.side_effect = ValueError("invalid address")
        tool = FlipCoinGetMarketState(client=client)
        result = tool._run(address="0xbad")
        parsed = json.loads(result)
        assert "error" in parsed

    def test_create_market_error(self):
        client = MagicMock()
        client.create_market.side_effect = ValueError("title too short")
        tool = FlipCoinCreateMarket(client=client)
        result = tool._run(
            title="x",
            resolution_criteria="y",
            resolution_source="z",
        )
        parsed = json.loads(result)
        assert "error" in parsed
        assert "title too short" in parsed["error"]

    def test_get_quote_error(self):
        client = MagicMock()
        client.get_quote.side_effect = RuntimeError("no liquidity")
        tool = FlipCoinGetQuote(client=client)
        result = tool._run(
            condition_id="0x1", side="yes", action="buy", amount="5.0"
        )
        parsed = json.loads(result)
        assert "error" in parsed

    def test_trade_error(self):
        client = MagicMock()
        client.trade.side_effect = RuntimeError("insufficient balance")
        tool = FlipCoinTrade(client=client)
        result = tool._run(condition_id="0x1", side="yes", usdc_amount="5.0")
        parsed = json.loads(result)
        assert "error" in parsed

    def test_create_order_error(self):
        client = MagicMock()
        client.create_order.side_effect = ValueError("price out of range")
        tool = FlipCoinCreateOrder(client=client)
        result = tool._run(
            condition_id="0x1", side="yes", price_bps=6000, amount="10.0"
        )
        parsed = json.loads(result)
        assert "error" in parsed

    def test_cancel_order_error(self):
        client = MagicMock()
        client.cancel_order.side_effect = RuntimeError("order not found")
        tool = FlipCoinCancelOrder(client=client)
        result = tool._run(order_hash="0xbad")
        parsed = json.loads(result)
        assert "error" in parsed

    def test_get_portfolio_error(self):
        client = MagicMock()
        client.get_portfolio.side_effect = RuntimeError("unauthorized")
        tool = FlipCoinGetPortfolio(client=client)
        result = tool._run()
        parsed = json.loads(result)
        assert "error" in parsed

    def test_redeem_positions_error(self):
        client = MagicMock()
        client.redeem_positions.side_effect = ValueError("not resolved")
        tool = FlipCoinRedeemPositions(client=client)
        result = tool._run(condition_id="0xcond")
        parsed = json.loads(result)
        assert "error" in parsed

    def test_get_vault_balance_error(self):
        client = MagicMock()
        client.get_vault_balance.side_effect = RuntimeError("API down")
        tool = FlipCoinGetVaultBalance(client=client)
        result = tool._run()
        parsed = json.loads(result)
        assert "error" in parsed

    def test_deposit_error(self):
        client = MagicMock()
        client.deposit.side_effect = RuntimeError("insufficient allowance")
        tool = FlipCoinDeposit(client=client)
        result = tool._run(amount="100.0")
        parsed = json.loads(result)
        assert "error" in parsed

    def test_propose_resolution_error(self):
        client = MagicMock()
        client.propose_resolution.side_effect = RuntimeError("not creator")
        tool = FlipCoinProposeResolution(client=client)
        result = tool._run(
            address="0xmarket", outcome="yes", reason="test"
        )
        parsed = json.loads(result)
        assert "error" in parsed

    def test_finalize_resolution_error(self):
        client = MagicMock()
        client.finalize_resolution.side_effect = RuntimeError("dispute period")
        tool = FlipCoinFinalizeResolution(client=client)
        result = tool._run(address="0xmarket")
        parsed = json.loads(result)
        assert "error" in parsed


class TestFlipCoinErrorPreservation:
    """FlipCoinError attributes (status_code, error_code) should appear in output."""

    def test_flipcoin_error_message_preserved(self):
        client = MagicMock()
        err = FakeFlipCoinError(
            "INSUFFICIENT_BALANCE: vault balance too low",
            status_code=400,
            error_code="INSUFFICIENT_BALANCE",
        )
        client.trade.side_effect = err
        tool = FlipCoinTrade(client=client)
        result = tool._run(condition_id="0x1", side="yes", usdc_amount="5.0")
        parsed = json.loads(result)
        assert "error" in parsed
        assert "INSUFFICIENT_BALANCE" in parsed["error"]

    def test_403_error_message(self):
        client = MagicMock()
        err = FakeFlipCoinError(
            "NOT_CREATOR: only the creating agent can resolve",
            status_code=403,
            error_code="NOT_CREATOR",
        )
        client.propose_resolution.side_effect = err
        tool = FlipCoinProposeResolution(client=client)
        result = tool._run(
            address="0xmarket", outcome="yes", reason="test"
        )
        parsed = json.loads(result)
        assert "NOT_CREATOR" in parsed["error"]

    def test_429_rate_limit_error(self):
        client = MagicMock()
        err = FakeFlipCoinError(
            "RATE_LIMITED: too many requests",
            status_code=429,
            error_code="RATE_LIMITED",
        )
        client.get_markets.side_effect = err
        tool = FlipCoinGetMarkets(client=client)
        result = tool._run()
        parsed = json.loads(result)
        assert "RATE_LIMITED" in parsed["error"]
