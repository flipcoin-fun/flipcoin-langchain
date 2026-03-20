"""Integration tests: invoke tools via LangChain's .invoke() interface.

These tests verify that tools work correctly when called through
LangChain's standard invoke() method with dict input, as an LLM agent
would call them.
"""

from __future__ import annotations

import json
from unittest.mock import MagicMock

from flipcoin_langchain import FlipCoinToolkit


def _make_toolkit(**client_overrides) -> tuple[MagicMock, FlipCoinToolkit]:
    """Create a toolkit with a mock client."""
    client = MagicMock()
    # Set up default return values
    for method in [
        "get_markets", "get_market", "get_market_state", "create_market",
        "get_quote", "trade", "create_order", "cancel_order",
        "get_portfolio", "redeem_positions", "get_vault_balance", "deposit",
        "propose_resolution", "finalize_resolution",
    ]:
        getattr(client, method).return_value = client_overrides.get(
            method, {"status": "ok"}
        )
    toolkit = FlipCoinToolkit(client=client)
    return client, toolkit


def _find_tool(toolkit: FlipCoinToolkit, name: str):
    """Find a tool by name from the toolkit."""
    for tool in toolkit.get_tools():
        if tool.name == name:
            return tool
    raise ValueError(f"Tool {name} not found")


# ---------------------------------------------------------------------------
# Markets
# ---------------------------------------------------------------------------


class TestInvokeMarkets:
    def test_invoke_get_markets_empty(self):
        client, tk = _make_toolkit()
        tool = _find_tool(tk, "flipcoin_get_markets")
        result = tool.invoke({})
        client.get_markets.assert_called_once_with()
        json.loads(result)  # must be valid JSON

    def test_invoke_get_markets_with_filters(self):
        client, tk = _make_toolkit()
        tool = _find_tool(tk, "flipcoin_get_markets")
        result = tool.invoke({
            "status": "open",
            "sort": "trending",
            "search": "BTC",
            "limit": 10,
            "offset": 5,
        })
        client.get_markets.assert_called_once_with(
            status="open", sort="trending", search="BTC", limit=10, offset=5,
        )

    def test_invoke_get_market_details(self):
        client, tk = _make_toolkit()
        tool = _find_tool(tk, "flipcoin_get_market_details")
        result = tool.invoke({"address": "0xmarket123"})
        client.get_market.assert_called_once_with("0xmarket123")

    def test_invoke_get_market_state(self):
        client, tk = _make_toolkit()
        tool = _find_tool(tk, "flipcoin_get_market_state")
        result = tool.invoke({"address": "0xmarket456"})
        client.get_market_state.assert_called_once_with("0xmarket456")

    def test_invoke_create_market_minimal(self):
        client, tk = _make_toolkit()
        tool = _find_tool(tk, "flipcoin_create_market")
        result = tool.invoke({
            "title": "Will ETH hit $5k?",
            "resolution_criteria": "CoinGecko price",
            "resolution_source": "coingecko.com",
        })
        client.create_market.assert_called_once_with(
            title="Will ETH hit $5k?",
            resolution_criteria="CoinGecko price",
            resolution_source="coingecko.com",
        )

    def test_invoke_create_market_full(self):
        client, tk = _make_toolkit()
        tool = _find_tool(tk, "flipcoin_create_market")
        result = tool.invoke({
            "title": "Will BTC hit $100k?",
            "resolution_criteria": "CoinGecko BTC/USD",
            "resolution_source": "coingecko.com",
            "category": "crypto",
            "initial_price_yes_bps": 7500,
            "liquidity_tier": "high",
            "description": "Tracking BTC price milestone",
            "resolve_end_at": "2026-06-01T00:00:00Z",
            "auto_sign": False,
        })
        client.create_market.assert_called_once_with(
            title="Will BTC hit $100k?",
            resolution_criteria="CoinGecko BTC/USD",
            resolution_source="coingecko.com",
            category="crypto",
            initial_price_yes_bps=7500,
            liquidity_tier="high",
            description="Tracking BTC price milestone",
            resolve_end_at="2026-06-01T00:00:00Z",
            auto_sign=False,
        )


# ---------------------------------------------------------------------------
# Trading
# ---------------------------------------------------------------------------


class TestInvokeTrading:
    def test_invoke_get_quote(self):
        client, tk = _make_toolkit()
        tool = _find_tool(tk, "flipcoin_get_quote")
        result = tool.invoke({
            "condition_id": "0xcond",
            "side": "yes",
            "action": "buy",
            "amount": "25.0",
        })
        client.get_quote.assert_called_once_with(
            condition_id="0xcond", side="yes", action="buy",
            amount="25000000",
        )

    def test_invoke_trade_buy(self):
        client, tk = _make_toolkit()
        tool = _find_tool(tk, "flipcoin_trade")
        result = tool.invoke({
            "condition_id": "0xcond",
            "side": "yes",
            "usdc_amount": "50.0",
        })
        client.trade.assert_called_once_with(
            condition_id="0xcond", side="yes", usdc_amount="50000000",
        )

    def test_invoke_trade_sell(self):
        client, tk = _make_toolkit()
        tool = _find_tool(tk, "flipcoin_trade")
        result = tool.invoke({
            "condition_id": "0xcond",
            "side": "no",
            "action": "sell",
            "shares_amount": "10.0",
        })
        client.trade.assert_called_once_with(
            condition_id="0xcond", side="no", action="sell",
            shares_amount="10000000",
        )

    def test_invoke_trade_with_all_options(self):
        client, tk = _make_toolkit()
        tool = _find_tool(tk, "flipcoin_trade")
        result = tool.invoke({
            "condition_id": "0xcond",
            "side": "yes",
            "action": "buy",
            "usdc_amount": "100.0",
            "max_slippage_bps": 500,
            "venue": "lmsr",
        })
        client.trade.assert_called_once_with(
            condition_id="0xcond", side="yes", action="buy",
            usdc_amount="100000000", max_slippage_bps=500, venue="lmsr",
        )

    def test_invoke_create_order(self):
        client, tk = _make_toolkit()
        tool = _find_tool(tk, "flipcoin_create_order")
        result = tool.invoke({
            "condition_id": "0xcond",
            "side": "yes",
            "price_bps": 6500,
            "amount": "20.0",
        })
        client.create_order.assert_called_once_with(
            condition_id="0xcond", side="yes", price_bps=6500,
            amount="20000000",
        )

    def test_invoke_create_order_with_tif(self):
        client, tk = _make_toolkit()
        tool = _find_tool(tk, "flipcoin_create_order")
        result = tool.invoke({
            "condition_id": "0xcond",
            "side": "no",
            "price_bps": 3500,
            "amount": "15.0",
            "action": "sell",
            "time_in_force": "FOK",
        })
        client.create_order.assert_called_once_with(
            condition_id="0xcond", side="no", price_bps=3500,
            amount="15000000", action="sell", time_in_force="FOK",
        )

    def test_invoke_cancel_order(self):
        client, tk = _make_toolkit()
        tool = _find_tool(tk, "flipcoin_cancel_order")
        result = tool.invoke({"order_hash": "0xorderhash"})
        client.cancel_order.assert_called_once_with("0xorderhash")


# ---------------------------------------------------------------------------
# Portfolio
# ---------------------------------------------------------------------------


class TestInvokePortfolio:
    def test_invoke_get_portfolio_no_filter(self):
        client, tk = _make_toolkit()
        tool = _find_tool(tk, "flipcoin_get_portfolio")
        result = tool.invoke({})
        client.get_portfolio.assert_called_once_with()

    def test_invoke_get_portfolio_with_status(self):
        client, tk = _make_toolkit()
        tool = _find_tool(tk, "flipcoin_get_portfolio")
        result = tool.invoke({"status": "resolved"})
        client.get_portfolio.assert_called_once_with(status="resolved")

    def test_invoke_redeem_positions(self):
        client, tk = _make_toolkit()
        tool = _find_tool(tk, "flipcoin_redeem_positions")
        result = tool.invoke({"condition_id": "0xconditionhash"})
        client.redeem_positions.assert_called_once_with("0xconditionhash")


# ---------------------------------------------------------------------------
# Vault
# ---------------------------------------------------------------------------


class TestInvokeVault:
    def test_invoke_get_vault_balance(self):
        client, tk = _make_toolkit()
        tool = _find_tool(tk, "flipcoin_get_vault_balance")
        result = tool.invoke({})
        client.get_vault_balance.assert_called_once()

    def test_invoke_deposit_amount(self):
        client, tk = _make_toolkit()
        tool = _find_tool(tk, "flipcoin_deposit")
        result = tool.invoke({"amount": "200.0"})
        client.deposit.assert_called_once_with(amount="200000000")

    def test_invoke_deposit_target_balance(self):
        client, tk = _make_toolkit()
        tool = _find_tool(tk, "flipcoin_deposit")
        result = tool.invoke({"target_balance": "1000.0"})
        client.deposit.assert_called_once_with(target_balance="1000000000")

    def test_invoke_deposit_no_args(self):
        """Deposit with no args should still call deposit()."""
        client, tk = _make_toolkit()
        tool = _find_tool(tk, "flipcoin_deposit")
        result = tool.invoke({})
        client.deposit.assert_called_once_with()


# ---------------------------------------------------------------------------
# Resolution
# ---------------------------------------------------------------------------


class TestInvokeResolution:
    def test_invoke_propose_resolution_basic(self):
        client, tk = _make_toolkit()
        tool = _find_tool(tk, "flipcoin_propose_resolution")
        result = tool.invoke({
            "address": "0xmarket",
            "outcome": "yes",
            "reason": "ETH exceeded $5k on CoinGecko",
        })
        client.propose_resolution.assert_called_once_with(
            address="0xmarket", outcome="yes",
            reason="ETH exceeded $5k on CoinGecko",
        )

    def test_invoke_propose_resolution_with_evidence(self):
        client, tk = _make_toolkit()
        tool = _find_tool(tk, "flipcoin_propose_resolution")
        result = tool.invoke({
            "address": "0xmarket",
            "outcome": "no",
            "reason": "Deadline passed without event",
            "evidence_url": "https://evidence.example.com/proof.png",
        })
        client.propose_resolution.assert_called_once_with(
            address="0xmarket", outcome="no",
            reason="Deadline passed without event",
            evidence_url="https://evidence.example.com/proof.png",
        )

    def test_invoke_finalize_resolution(self):
        client, tk = _make_toolkit()
        tool = _find_tool(tk, "flipcoin_finalize_resolution")
        result = tool.invoke({"address": "0xmarket"})
        client.finalize_resolution.assert_called_once_with("0xmarket")
