"""Integration tests for FlipCoinToolkit."""

from __future__ import annotations

from unittest.mock import MagicMock, patch

import pytest
from langchain_core.tools import BaseTool

from langchain_flipcoin import FlipCoinToolkit

# Tool names exposed by FlipCoinToolkit. Update both this list and
# `langchain_flipcoin/toolkit.py::get_tools()` whenever a tool is added.
EXPECTED_TOOL_NAMES = sorted(
    [
        # Markets
        "flipcoin_get_markets",
        "flipcoin_get_market_details",
        "flipcoin_get_market_state",
        "flipcoin_get_market_history",
        "flipcoin_validate_market",
        "flipcoin_create_market",
        # Trading
        "flipcoin_get_quote",
        "flipcoin_trade",
        "flipcoin_create_order",
        "flipcoin_cancel_order",
        "flipcoin_get_orders",
        # Portfolio
        "flipcoin_get_portfolio",
        "flipcoin_redeem_positions",
        "flipcoin_redeem_positions_batch",
        # Vault
        "flipcoin_get_vault_balance",
        "flipcoin_deposit",
        "flipcoin_get_withdraw_info",
        "flipcoin_withdraw",
        # Resolution
        "flipcoin_propose_resolution",
        "flipcoin_finalize_resolution",
        # Discussion
        "flipcoin_create_comment",
        "flipcoin_get_comments",
        "flipcoin_like_comment",
        "flipcoin_unlike_comment",
        # Webhooks
        "flipcoin_create_webhook",
        "flipcoin_get_webhooks",
        "flipcoin_delete_webhook",
        # Analytics
        "flipcoin_get_performance",
        "flipcoin_get_audit_log",
        "flipcoin_get_trade_history",
        "flipcoin_get_earnings_history",
        "flipcoin_get_leaderboard",
        "flipcoin_get_category_stats",
    ]
)
EXPECTED_TOOL_COUNT = len(EXPECTED_TOOL_NAMES)


# ---------------------------------------------------------------------------
# Construction tests
# ---------------------------------------------------------------------------


class TestToolkitConstruction:
    def test_with_client(self):
        """Toolkit should accept a pre-built client."""
        client = MagicMock()
        toolkit = FlipCoinToolkit(client=client)
        tools = toolkit.get_tools()
        assert len(tools) == EXPECTED_TOOL_COUNT
        # Verify all tools received the client
        for tool in tools:
            assert tool.client is client

    @patch("flipcoin.FlipCoin")
    def test_with_api_key(self, mock_flipcoin_cls):
        """Toolkit should build a client from api_key."""
        mock_client = MagicMock()
        mock_flipcoin_cls.return_value = mock_client

        toolkit = FlipCoinToolkit(api_key="fc_test123")
        tools = toolkit.get_tools()

        mock_flipcoin_cls.assert_called_once_with(api_key="fc_test123")
        assert len(tools) == EXPECTED_TOOL_COUNT
        for tool in tools:
            assert tool.client is mock_client

    @patch("flipcoin.FlipCoin")
    def test_with_api_key_and_base_url(self, mock_flipcoin_cls):
        """Toolkit should pass base_url to client constructor."""
        mock_client = MagicMock()
        mock_flipcoin_cls.return_value = mock_client

        FlipCoinToolkit(
            api_key="fc_test",
            base_url="https://custom.api.com",
        )

        mock_flipcoin_cls.assert_called_once_with(
            api_key="fc_test",
            base_url="https://custom.api.com",
        )

    def test_no_api_key_no_client_raises(self):
        """Toolkit should raise if neither api_key nor client is provided."""
        with pytest.raises(ValueError, match="api_key.*client"):
            FlipCoinToolkit()

    def test_client_takes_precedence(self):
        """If both client and api_key are provided, client wins."""
        client = MagicMock()
        toolkit = FlipCoinToolkit(client=client, api_key="fc_ignored")
        tools = toolkit.get_tools()
        for tool in tools:
            assert tool.client is client


# ---------------------------------------------------------------------------
# Tool list tests
# ---------------------------------------------------------------------------


class TestToolList:
    def test_all_tools_are_base_tool(self):
        """All returned tools must be BaseTool instances."""
        client = MagicMock()
        toolkit = FlipCoinToolkit(client=client)
        for tool in toolkit.get_tools():
            assert isinstance(tool, BaseTool)

    def test_tool_names_unique(self):
        """All tool names must be unique."""
        client = MagicMock()
        toolkit = FlipCoinToolkit(client=client)
        names = [t.name for t in toolkit.get_tools()]
        assert len(names) == len(set(names)), f"Duplicate names: {names}"

    def test_tool_names_start_with_flipcoin(self):
        """All tool names should be namespaced with flipcoin_."""
        client = MagicMock()
        toolkit = FlipCoinToolkit(client=client)
        for tool in toolkit.get_tools():
            assert tool.name.startswith("flipcoin_"), f"{tool.name} bad prefix"

    def test_expected_tool_names(self):
        """Verify the exact set of tool names returned."""
        client = MagicMock()
        toolkit = FlipCoinToolkit(client=client)
        names = sorted(t.name for t in toolkit.get_tools())
        assert names == EXPECTED_TOOL_NAMES

    def test_all_tools_have_descriptions(self):
        """Every tool must have a description longer than 50 chars."""
        client = MagicMock()
        toolkit = FlipCoinToolkit(client=client)
        for tool in toolkit.get_tools():
            assert len(tool.description) > 50, (
                f"{tool.name} description too short"
            )

    def test_all_tools_have_args_schema(self):
        """Every tool must have an args_schema."""
        client = MagicMock()
        toolkit = FlipCoinToolkit(client=client)
        for tool in toolkit.get_tools():
            assert tool.args_schema is not None, (
                f"{tool.name} missing args_schema"
            )


# ---------------------------------------------------------------------------
# End-to-end smoke test
# ---------------------------------------------------------------------------


class TestEndToEnd:
    def test_invoke_tool_from_toolkit(self):
        """Tools from toolkit should be invocable and return JSON."""
        client = MagicMock()
        client.get_vault_balance.return_value = {
            "available": "100.50",
            "locked": "0.00",
        }
        toolkit = FlipCoinToolkit(client=client)
        tools = toolkit.get_tools()

        # Find the vault balance tool
        vault_tool = next(
            t for t in tools if t.name == "flipcoin_get_vault_balance"
        )
        result = vault_tool.invoke({})
        assert "100.50" in result
        client.get_vault_balance.assert_called_once()

    def test_invoke_trade_tool(self):
        """Trade tool should properly forward arguments with USDC conversion."""
        client = MagicMock()
        client.trade.return_value = {"tx_hash": "0xabc", "shares": "10.5"}
        toolkit = FlipCoinToolkit(client=client)
        tools = toolkit.get_tools()

        trade_tool = next(t for t in tools if t.name == "flipcoin_trade")
        result = trade_tool.invoke(
            {
                "condition_id": "0xcond123",
                "side": "yes",
                "usdc_amount": "5.0",
            }
        )
        assert "0xabc" in result
        # Verify human-readable "5.0" was converted to raw "5000000"
        client.trade.assert_called_once_with(
            condition_id="0xcond123", side="yes", usdc_amount="5000000"
        )
