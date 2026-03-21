"""Unit tests for all FlipCoin LangChain tools."""

from __future__ import annotations

import json
from typing import Any
from unittest.mock import MagicMock

import pytest
from pydantic import BaseModel

from langchain_flipcoin.tools.markets import (
    FlipCoinCreateMarket,
    FlipCoinGetMarketDetails,
    FlipCoinGetMarkets,
    FlipCoinGetMarketState,
    _to_raw_usdc,
)
from langchain_flipcoin.tools.portfolio import (
    FlipCoinGetPortfolio,
    FlipCoinRedeemPositions,
)
from langchain_flipcoin.tools.resolution import (
    FlipCoinFinalizeResolution,
    FlipCoinProposeResolution,
)
from langchain_flipcoin.tools.trade import (
    FlipCoinCancelOrder,
    FlipCoinCreateOrder,
    FlipCoinGetQuote,
    FlipCoinTrade,
)
from langchain_flipcoin.tools.vault import (
    FlipCoinDeposit,
    FlipCoinGetVaultBalance,
)


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


class FakeResponse(BaseModel):
    """Fake SDK response with model_dump support."""

    status: str = "ok"
    data: dict[str, Any] = {}


def make_client(**overrides: Any) -> MagicMock:
    """Create a mock FlipCoin client with all methods."""
    client = MagicMock()
    default = FakeResponse(status="ok", data={"mock": True})
    for method_name in [
        "get_markets",
        "get_market",
        "get_market_state",
        "create_market",
        "get_quote",
        "trade",
        "create_order",
        "cancel_order",
        "get_portfolio",
        "redeem_positions",
        "get_vault_balance",
        "deposit",
        "propose_resolution",
        "finalize_resolution",
    ]:
        getattr(client, method_name).return_value = overrides.get(
            method_name, default
        )
    return client


# ---------------------------------------------------------------------------
# Tool metadata tests
# ---------------------------------------------------------------------------


ALL_TOOL_CLASSES = [
    FlipCoinGetMarkets,
    FlipCoinGetMarketDetails,
    FlipCoinGetMarketState,
    FlipCoinCreateMarket,
    FlipCoinGetQuote,
    FlipCoinTrade,
    FlipCoinCreateOrder,
    FlipCoinCancelOrder,
    FlipCoinGetPortfolio,
    FlipCoinRedeemPositions,
    FlipCoinGetVaultBalance,
    FlipCoinDeposit,
    FlipCoinProposeResolution,
    FlipCoinFinalizeResolution,
]


@pytest.mark.parametrize("cls", ALL_TOOL_CLASSES)
def test_tool_has_name(cls):
    """Each tool must have a non-empty name starting with 'flipcoin_'."""
    tool = cls(client=MagicMock())
    assert tool.name.startswith("flipcoin_")
    assert len(tool.name) > len("flipcoin_")


@pytest.mark.parametrize("cls", ALL_TOOL_CLASSES)
def test_tool_has_description(cls):
    """Each tool must have a substantial description for LLM tool selection."""
    tool = cls(client=MagicMock())
    assert len(tool.description) > 50


@pytest.mark.parametrize("cls", ALL_TOOL_CLASSES)
def test_tool_has_args_schema(cls):
    """Each tool must declare an args_schema that is a Pydantic model."""
    tool = cls(client=MagicMock())
    assert tool.args_schema is not None
    assert issubclass(tool.args_schema, BaseModel)


@pytest.mark.parametrize("cls", ALL_TOOL_CLASSES)
def test_tool_names_unique(cls):
    """All tool names must be unique across the toolkit."""
    names = [c(client=MagicMock()).name for c in ALL_TOOL_CLASSES]
    assert len(names) == len(set(names))


# ---------------------------------------------------------------------------
# Markets tools
# ---------------------------------------------------------------------------


class TestGetMarkets:
    def test_basic_call(self):
        client = make_client()
        tool = FlipCoinGetMarkets(client=client)
        result = tool._run()
        client.get_markets.assert_called_once_with()
        parsed = json.loads(result)
        assert parsed["status"] == "ok"

    def test_with_filters(self):
        client = make_client()
        tool = FlipCoinGetMarkets(client=client)
        tool._run(status="open", sort="trending", search="ETH", limit=5, offset=10)
        client.get_markets.assert_called_once_with(
            status="open", sort="trending", search="ETH", limit=5, offset=10
        )

    def test_only_passes_provided_params(self):
        client = make_client()
        tool = FlipCoinGetMarkets(client=client)
        tool._run(status="open")
        client.get_markets.assert_called_once_with(status="open")

    def test_error_handling(self):
        client = make_client()
        client.get_markets.side_effect = RuntimeError("API down")
        tool = FlipCoinGetMarkets(client=client)
        result = tool._run()
        parsed = json.loads(result)
        assert "error" in parsed
        assert "API down" in parsed["error"]


class TestGetMarketDetails:
    def test_basic_call(self):
        client = make_client()
        tool = FlipCoinGetMarketDetails(client=client)
        result = tool._run(address="0xabc123")
        client.get_market.assert_called_once_with("0xabc123")
        parsed = json.loads(result)
        assert parsed["status"] == "ok"

    def test_error_handling(self):
        client = make_client()
        client.get_market.side_effect = ValueError("Not found")
        tool = FlipCoinGetMarketDetails(client=client)
        result = tool._run(address="0xbad")
        parsed = json.loads(result)
        assert "error" in parsed


class TestGetMarketState:
    def test_basic_call(self):
        client = make_client()
        tool = FlipCoinGetMarketState(client=client)
        result = tool._run(address="0xabc123")
        client.get_market_state.assert_called_once_with("0xabc123")
        parsed = json.loads(result)
        assert parsed["status"] == "ok"


class TestCreateMarket:
    def test_minimal_call(self):
        client = make_client()
        tool = FlipCoinCreateMarket(client=client)
        tool._run(
            title="Will ETH reach $5k?",
            resolution_criteria="CoinGecko price",
            resolution_source="coingecko.com",
        )
        client.create_market.assert_called_once_with(
            title="Will ETH reach $5k?",
            resolution_criteria="CoinGecko price",
            resolution_source="coingecko.com",
        )

    def test_full_call(self):
        client = make_client()
        tool = FlipCoinCreateMarket(client=client)
        tool._run(
            title="Will ETH reach $5k?",
            resolution_criteria="CoinGecko price",
            resolution_source="coingecko.com",
            category="crypto",
            initial_price_yes_bps=7000,
            liquidity_tier="high",
            description="Tracking ETH price",
            resolve_end_at="2026-04-15T00:00:00Z",
            auto_sign=True,
        )
        client.create_market.assert_called_once_with(
            title="Will ETH reach $5k?",
            resolution_criteria="CoinGecko price",
            resolution_source="coingecko.com",
            category="crypto",
            initial_price_yes_bps=7000,
            liquidity_tier="high",
            description="Tracking ETH price",
            resolve_end_at="2026-04-15T00:00:00Z",
            auto_sign=True,
        )

    def test_error_handling(self):
        client = make_client()
        client.create_market.side_effect = ValueError("Invalid title")
        tool = FlipCoinCreateMarket(client=client)
        result = tool._run(
            title="bad",
            resolution_criteria="x",
            resolution_source="y",
        )
        parsed = json.loads(result)
        assert "error" in parsed


# ---------------------------------------------------------------------------
# Trade tools
# ---------------------------------------------------------------------------


class TestGetQuote:
    def test_basic_call(self):
        client = make_client()
        tool = FlipCoinGetQuote(client=client)
        result = tool._run(
            condition_id="0xcond",
            side="yes",
            action="buy",
            amount="5.0",
        )
        # Tool converts human-readable "5.0" to raw "5000000" (6 decimals)
        client.get_quote.assert_called_once_with(
            condition_id="0xcond", side="yes", action="buy", amount="5000000"
        )
        parsed = json.loads(result)
        assert parsed["status"] == "ok"

    def test_raw_bigint_passthrough(self):
        """If the LLM passes a raw bigint (>= 1_000_000), pass it through."""
        client = make_client()
        tool = FlipCoinGetQuote(client=client)
        tool._run(
            condition_id="0xcond", side="yes", action="buy", amount="5000000"
        )
        client.get_quote.assert_called_once_with(
            condition_id="0xcond", side="yes", action="buy", amount="5000000"
        )

    def test_error_handling(self):
        client = make_client()
        client.get_quote.side_effect = RuntimeError("No liquidity")
        tool = FlipCoinGetQuote(client=client)
        result = tool._run(
            condition_id="0xcond", side="yes", action="buy", amount="5.0"
        )
        parsed = json.loads(result)
        assert "error" in parsed


class TestTrade:
    def test_buy_with_usdc(self):
        client = make_client()
        tool = FlipCoinTrade(client=client)
        tool._run(condition_id="0xcond", side="yes", usdc_amount="10.0")
        # Tool converts "10.0" -> "10000000"
        client.trade.assert_called_once_with(
            condition_id="0xcond", side="yes", usdc_amount="10000000"
        )

    def test_sell_with_shares(self):
        client = make_client()
        tool = FlipCoinTrade(client=client)
        tool._run(
            condition_id="0xcond",
            side="no",
            action="sell",
            shares_amount="100.0",
        )
        # Tool converts "100.0" -> "100000000"
        client.trade.assert_called_once_with(
            condition_id="0xcond",
            side="no",
            action="sell",
            shares_amount="100000000",
        )

    def test_with_slippage_and_venue(self):
        client = make_client()
        tool = FlipCoinTrade(client=client)
        tool._run(
            condition_id="0xcond",
            side="yes",
            usdc_amount="5.0",
            max_slippage_bps=300,
            venue="clob",
        )
        client.trade.assert_called_once_with(
            condition_id="0xcond",
            side="yes",
            usdc_amount="5000000",
            max_slippage_bps=300,
            venue="clob",
        )

    def test_error_handling(self):
        client = make_client()
        client.trade.side_effect = RuntimeError("Insufficient balance")
        tool = FlipCoinTrade(client=client)
        result = tool._run(condition_id="0x", side="yes", usdc_amount="1.0")
        parsed = json.loads(result)
        assert "error" in parsed


class TestCreateOrder:
    def test_basic_call(self):
        client = make_client()
        tool = FlipCoinCreateOrder(client=client)
        tool._run(
            condition_id="0xcond",
            side="yes",
            price_bps=6000,
            amount="10.0",
        )
        # Tool converts "10.0" -> "10000000"
        client.create_order.assert_called_once_with(
            condition_id="0xcond",
            side="yes",
            price_bps=6000,
            amount="10000000",
        )

    def test_with_time_in_force(self):
        client = make_client()
        tool = FlipCoinCreateOrder(client=client)
        tool._run(
            condition_id="0xcond",
            side="no",
            price_bps=4000,
            amount="5.0",
            action="sell",
            time_in_force="IOC",
        )
        client.create_order.assert_called_once_with(
            condition_id="0xcond",
            side="no",
            price_bps=4000,
            amount="5000000",
            action="sell",
            time_in_force="IOC",
        )


class TestCancelOrder:
    def test_basic_call(self):
        client = make_client()
        tool = FlipCoinCancelOrder(client=client)
        tool._run(order_hash="0xorderhash123")
        client.cancel_order.assert_called_once_with("0xorderhash123")


# ---------------------------------------------------------------------------
# Portfolio tools
# ---------------------------------------------------------------------------


class TestGetPortfolio:
    def test_basic_call(self):
        client = make_client()
        tool = FlipCoinGetPortfolio(client=client)
        result = tool._run()
        client.get_portfolio.assert_called_once_with()
        parsed = json.loads(result)
        assert parsed["status"] == "ok"

    def test_with_status_filter(self):
        client = make_client()
        tool = FlipCoinGetPortfolio(client=client)
        tool._run(status="resolved")
        client.get_portfolio.assert_called_once_with(status="resolved")


class TestRedeemPositions:
    def test_basic_call(self):
        client = make_client()
        tool = FlipCoinRedeemPositions(client=client)
        tool._run(condition_id="0xcond")
        client.redeem_positions.assert_called_once_with("0xcond")

    def test_error_handling(self):
        client = make_client()
        client.redeem_positions.side_effect = RuntimeError("Not resolved")
        tool = FlipCoinRedeemPositions(client=client)
        result = tool._run(condition_id="0xcond")
        parsed = json.loads(result)
        assert "error" in parsed


# ---------------------------------------------------------------------------
# Vault tools
# ---------------------------------------------------------------------------


class TestGetVaultBalance:
    def test_basic_call(self):
        client = make_client()
        tool = FlipCoinGetVaultBalance(client=client)
        result = tool._run()
        client.get_vault_balance.assert_called_once()
        parsed = json.loads(result)
        assert parsed["status"] == "ok"


class TestDeposit:
    def test_deposit_amount(self):
        client = make_client()
        tool = FlipCoinDeposit(client=client)
        tool._run(amount="100.0")
        # Tool converts "100.0" -> "100000000"
        client.deposit.assert_called_once_with(amount="100000000")

    def test_deposit_target_balance(self):
        client = make_client()
        tool = FlipCoinDeposit(client=client)
        tool._run(target_balance="500.0")
        # Tool converts "500.0" -> "500000000"
        client.deposit.assert_called_once_with(target_balance="500000000")

    def test_deposit_no_args(self):
        client = make_client()
        tool = FlipCoinDeposit(client=client)
        tool._run()
        client.deposit.assert_called_once_with()


# ---------------------------------------------------------------------------
# Resolution tools
# ---------------------------------------------------------------------------


class TestProposeResolution:
    def test_basic_call(self):
        client = make_client()
        tool = FlipCoinProposeResolution(client=client)
        tool._run(address="0xmarket", outcome="yes", reason="ETH hit $5k")
        client.propose_resolution.assert_called_once_with(
            address="0xmarket", outcome="yes", reason="ETH hit $5k"
        )

    def test_with_evidence(self):
        client = make_client()
        tool = FlipCoinProposeResolution(client=client)
        tool._run(
            address="0xmarket",
            outcome="no",
            reason="Deadline passed",
            evidence_url="https://example.com/proof",
        )
        client.propose_resolution.assert_called_once_with(
            address="0xmarket",
            outcome="no",
            reason="Deadline passed",
            evidence_url="https://example.com/proof",
        )


class TestFinalizeResolution:
    def test_basic_call(self):
        client = make_client()
        tool = FlipCoinFinalizeResolution(client=client)
        tool._run(address="0xmarket")
        client.finalize_resolution.assert_called_once_with("0xmarket")


# ---------------------------------------------------------------------------
# USDC conversion tests
# ---------------------------------------------------------------------------


class TestToRawUsdc:
    """Verify human-readable USDC -> raw bigint conversion."""

    def test_whole_dollar(self):
        assert _to_raw_usdc("5.0") == "5000000"

    def test_cents(self):
        assert _to_raw_usdc("10.50") == "10500000"

    def test_small_amount(self):
        assert _to_raw_usdc("0.01") == "10000"

    def test_integer_string_small(self):
        """Small integer like '5' should be treated as $5."""
        assert _to_raw_usdc("5") == "5000000"

    def test_raw_bigint_passthrough(self):
        """Large integer (>= 1_000_000) should pass through unchanged."""
        assert _to_raw_usdc("5000000") == "5000000"
        assert _to_raw_usdc("100000000") == "100000000"

    def test_whitespace_stripped(self):
        assert _to_raw_usdc("  5.0  ") == "5000000"

    def test_hundred_dollars(self):
        assert _to_raw_usdc("100.0") == "100000000"


# ---------------------------------------------------------------------------
# Serialization tests
# ---------------------------------------------------------------------------


class TestSerialization:
    """Verify tools return valid JSON strings."""

    def test_dict_response(self):
        """Tool should handle plain dict responses."""
        client = MagicMock()
        client.get_markets.return_value = {"markets": [], "total": 0}
        tool = FlipCoinGetMarkets(client=client)
        result = tool._run()
        parsed = json.loads(result)
        assert parsed == {"markets": [], "total": 0}

    def test_model_dump_response(self):
        """Tool should handle Pydantic model responses."""
        client = MagicMock()
        client.get_markets.return_value = FakeResponse(
            status="ok", data={"count": 5}
        )
        tool = FlipCoinGetMarkets(client=client)
        result = tool._run()
        parsed = json.loads(result)
        assert parsed["status"] == "ok"
        assert parsed["data"]["count"] == 5

    def test_error_returns_json(self):
        """Errors should return valid JSON, not raise exceptions."""
        client = MagicMock()
        client.get_markets.side_effect = Exception("boom")
        tool = FlipCoinGetMarkets(client=client)
        result = tool._run()
        parsed = json.loads(result)
        assert "error" in parsed
        assert "boom" in parsed["error"]
