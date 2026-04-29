"""Tests validating that README documentation matches the actual code.

Ensures the README stays accurate as the codebase evolves:
tool counts, tool names, category breakdowns, public exports,
key concepts, dependencies, parameter schemas, and error handling.
"""

import json
import os
from unittest.mock import MagicMock, patch

import pytest

import langchain_flipcoin
from langchain_flipcoin import (
    FlipCoinCancelOrder,
    FlipCoinCreateComment,
    FlipCoinCreateMarket,
    FlipCoinCreateOrder,
    FlipCoinCreateWebhook,
    FlipCoinDeleteWebhook,
    FlipCoinDeposit,
    FlipCoinFinalizeResolution,
    FlipCoinGetAuditLog,
    FlipCoinGetCategoryStats,
    FlipCoinGetComments,
    FlipCoinGetEarningsHistory,
    FlipCoinGetLeaderboard,
    FlipCoinGetMarketDetails,
    FlipCoinGetMarketHistory,
    FlipCoinGetMarkets,
    FlipCoinGetMarketState,
    FlipCoinGetOrders,
    FlipCoinGetPerformance,
    FlipCoinGetPortfolio,
    FlipCoinGetQuote,
    FlipCoinGetTradeHistory,
    FlipCoinGetVaultBalance,
    FlipCoinGetWebhooks,
    FlipCoinGetWithdrawInfo,
    FlipCoinLikeComment,
    FlipCoinProposeResolution,
    FlipCoinRedeemPositions,
    FlipCoinRedeemPositionsBatch,
    FlipCoinToolkit,
    FlipCoinTrade,
    FlipCoinUnlikeComment,
    FlipCoinValidateMarket,
    FlipCoinWithdraw,
)
from langchain_flipcoin.tools.markets import _to_raw_usdc


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def _make_toolkit() -> FlipCoinToolkit:
    """Create a toolkit with a mocked FlipCoin client."""
    mock_client = MagicMock()
    return FlipCoinToolkit(client=mock_client)


def _make_tool(cls, **overrides):
    """Instantiate a single tool with a MagicMock client."""
    return cls(client=MagicMock(), **overrides)


# All tool classes the toolkit ships, grouped by category. Order matches
# `FlipCoinToolkit.get_tools()` so the README and the toolkit stay in sync.
ALL_TOOL_CLASSES = [
    # Markets (6)
    FlipCoinGetMarkets,
    FlipCoinGetMarketDetails,
    FlipCoinGetMarketState,
    FlipCoinGetMarketHistory,
    FlipCoinValidateMarket,
    FlipCoinCreateMarket,
    # Trading (5)
    FlipCoinGetQuote,
    FlipCoinTrade,
    FlipCoinCreateOrder,
    FlipCoinCancelOrder,
    FlipCoinGetOrders,
    # Portfolio (3)
    FlipCoinGetPortfolio,
    FlipCoinRedeemPositions,
    FlipCoinRedeemPositionsBatch,
    # Vault (4)
    FlipCoinGetVaultBalance,
    FlipCoinDeposit,
    FlipCoinGetWithdrawInfo,
    FlipCoinWithdraw,
    # Resolution (2)
    FlipCoinProposeResolution,
    FlipCoinFinalizeResolution,
    # Discussion (4)
    FlipCoinCreateComment,
    FlipCoinGetComments,
    FlipCoinLikeComment,
    FlipCoinUnlikeComment,
    # Webhooks (3)
    FlipCoinCreateWebhook,
    FlipCoinGetWebhooks,
    FlipCoinDeleteWebhook,
    # Analytics (6)
    FlipCoinGetPerformance,
    FlipCoinGetAuditLog,
    FlipCoinGetTradeHistory,
    FlipCoinGetEarningsHistory,
    FlipCoinGetLeaderboard,
    FlipCoinGetCategoryStats,
]

EXPECTED_TOOL_COUNT = len(ALL_TOOL_CLASSES)

# Tool names exposed on the toolkit (mirrors the README "Available Tools"
# tables across all categories).
README_TOOL_NAMES = [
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


# ===================================================================
# 1. Tool count
# ===================================================================


class TestToolCount:
    """Toolkit returns the canonical tool count documented in the README."""

    def test_toolkit_returns_expected_tool_count(self):
        toolkit = _make_toolkit()
        tools = toolkit.get_tools()
        assert len(tools) == EXPECTED_TOOL_COUNT, (
            f"Expected {EXPECTED_TOOL_COUNT} tools, got {len(tools)}"
        )

    def test_all_tool_classes_count_matches(self):
        assert len(ALL_TOOL_CLASSES) == EXPECTED_TOOL_COUNT
        assert len(README_TOOL_NAMES) == EXPECTED_TOOL_COUNT


# ===================================================================
# 2. Tool names — README names match actual tool names
# ===================================================================


class TestToolNames:
    """All tool names listed in README match the .name attribute in code."""

    def test_readme_names_match_toolkit_names(self):
        toolkit = _make_toolkit()
        actual_names = sorted(t.name for t in toolkit.get_tools())
        expected_names = sorted(README_TOOL_NAMES)
        assert actual_names == expected_names

    def test_each_tool_class_name_in_readme(self):
        for cls in ALL_TOOL_CLASSES:
            tool = _make_tool(cls)
            assert tool.name in README_TOOL_NAMES, (
                f"{cls.__name__}.name = '{tool.name}' not found in README"
            )


# ===================================================================
# 3. Tool categories — group counts add up to the total
# ===================================================================


class TestToolCategories:
    """Category buckets from the README sum to the total tool count."""

    CATEGORY_NAMES: dict[str, set[str]] = {
        "markets": {
            "flipcoin_get_markets",
            "flipcoin_get_market_details",
            "flipcoin_get_market_state",
            "flipcoin_get_market_history",
            "flipcoin_validate_market",
            "flipcoin_create_market",
        },
        "trading": {
            "flipcoin_get_quote",
            "flipcoin_trade",
            "flipcoin_create_order",
            "flipcoin_cancel_order",
            "flipcoin_get_orders",
        },
        "portfolio": {
            "flipcoin_get_portfolio",
            "flipcoin_redeem_positions",
            "flipcoin_redeem_positions_batch",
        },
        "vault": {
            "flipcoin_get_vault_balance",
            "flipcoin_deposit",
            "flipcoin_get_withdraw_info",
            "flipcoin_withdraw",
        },
        "resolution": {
            "flipcoin_propose_resolution",
            "flipcoin_finalize_resolution",
        },
        "discussion": {
            "flipcoin_create_comment",
            "flipcoin_get_comments",
            "flipcoin_like_comment",
            "flipcoin_unlike_comment",
        },
        "webhooks": {
            "flipcoin_create_webhook",
            "flipcoin_get_webhooks",
            "flipcoin_delete_webhook",
        },
        "analytics": {
            "flipcoin_get_performance",
            "flipcoin_get_audit_log",
            "flipcoin_get_trade_history",
            "flipcoin_get_earnings_history",
            "flipcoin_get_leaderboard",
            "flipcoin_get_category_stats",
        },
    }

    def _toolkit_names(self) -> set[str]:
        return {t.name for t in _make_toolkit().get_tools()}

    @pytest.mark.parametrize(
        "category", list(CATEGORY_NAMES.keys()), ids=list(CATEGORY_NAMES.keys())
    )
    def test_category_present_in_toolkit(self, category):
        names = self._toolkit_names()
        expected = self.CATEGORY_NAMES[category]
        missing = expected - names
        assert not missing, f"Category '{category}' missing tools: {missing}"

    def test_categories_sum_to_total(self):
        total = sum(len(v) for v in self.CATEGORY_NAMES.values())
        assert total == EXPECTED_TOOL_COUNT


# ===================================================================
# 4. Public exports — every tool class is reachable from the package root
# ===================================================================


class TestPublicExports:
    """Every tool class shipped by the toolkit is importable from the package root."""

    README_INDIVIDUAL_IMPORTS = [
        "FlipCoinGetMarkets",
        "FlipCoinTrade",
    ]

    def test_readme_individual_imports_are_exported(self):
        for name in self.README_INDIVIDUAL_IMPORTS:
            assert hasattr(langchain_flipcoin, name), (
                f"'{name}' mentioned in README but not exported"
            )

    def test_all_tool_classes_exported(self):
        for cls in ALL_TOOL_CLASSES:
            assert hasattr(langchain_flipcoin, cls.__name__), (
                f"'{cls.__name__}' not accessible on langchain_flipcoin module"
            )

    def test_init_all_contains_every_tool_class(self):
        actual = set(langchain_flipcoin.__all__)
        expected = {cls.__name__ for cls in ALL_TOOL_CLASSES} | {"FlipCoinToolkit"}
        missing = expected - actual
        assert not missing, f"__all__ missing entries: {missing}"


# ===================================================================
# 5. Key concepts accuracy
# ===================================================================


class TestKeyConcepts:
    """README key concepts: JSON strings, error key, USDC conversion."""

    def test_tools_return_json_string_on_success(self):
        mock_client = MagicMock()
        mock_client.get_markets.return_value = {"markets": []}
        tool = FlipCoinGetMarkets(client=mock_client)
        result = tool._run()
        parsed = json.loads(result)
        assert isinstance(parsed, dict)

    def test_error_response_contains_error_key(self):
        mock_client = MagicMock()
        mock_client.get_markets.side_effect = RuntimeError("test error")
        tool = FlipCoinGetMarkets(client=mock_client)
        result = tool._run()
        parsed = json.loads(result)
        assert "error" in parsed
        assert "test error" in parsed["error"]

    def test_usdc_conversion_5_dollars(self):
        assert _to_raw_usdc("5.0") == "5000000"

    def test_usdc_conversion_10_50(self):
        assert _to_raw_usdc("10.50") == "10500000"

    def test_usdc_conversion_0_01(self):
        assert _to_raw_usdc("0.01") == "10000"

    def test_usdc_passthrough_already_raw(self):
        assert _to_raw_usdc("5000000") == "5000000"


# ===================================================================
# 6. Python version — pyproject.toml requires >= 3.10
# ===================================================================


class TestPythonVersion:
    def test_requires_python_3_10_plus(self):
        import tomllib

        toml_path = os.path.join(
            os.path.dirname(os.path.dirname(__file__)), "pyproject.toml"
        )
        with open(toml_path, "rb") as f:
            data = tomllib.load(f)
        requires_python = data["project"]["requires-python"]
        assert "3.10" in requires_python
        assert ">=" in requires_python


# ===================================================================
# 7. Dependencies — flipcoin SDK + langchain-core
# ===================================================================


class TestDependencies:
    def test_flipcoin_in_dependencies(self):
        import tomllib

        toml_path = os.path.join(
            os.path.dirname(os.path.dirname(__file__)), "pyproject.toml"
        )
        with open(toml_path, "rb") as f:
            data = tomllib.load(f)
        deps = data["project"]["dependencies"]
        flipcoin_deps = [d for d in deps if d.startswith("flipcoin")]
        assert len(flipcoin_deps) >= 1, "flipcoin SDK not found in dependencies"
        assert any(d.startswith("flipcoin>=") for d in flipcoin_deps)

    def test_langchain_core_in_dependencies(self):
        import tomllib

        toml_path = os.path.join(
            os.path.dirname(os.path.dirname(__file__)), "pyproject.toml"
        )
        with open(toml_path, "rb") as f:
            data = tomllib.load(f)
        deps = data["project"]["dependencies"]
        assert any(d.startswith("langchain-core") for d in deps)


# ===================================================================
# 8. Toolkit accepts api_key and client params
# ===================================================================


class TestToolkitParams:
    def test_toolkit_accepts_client(self):
        mock_client = MagicMock()
        toolkit = FlipCoinToolkit(client=mock_client)
        tools = toolkit.get_tools()
        assert len(tools) == EXPECTED_TOOL_COUNT

    @patch("flipcoin.FlipCoin")
    def test_toolkit_accepts_api_key(self, mock_flipcoin_cls):
        mock_flipcoin_cls.return_value = MagicMock()
        toolkit = FlipCoinToolkit(api_key="fc_test123")
        tools = toolkit.get_tools()
        assert len(tools) == EXPECTED_TOOL_COUNT
        mock_flipcoin_cls.assert_called_once_with(api_key="fc_test123")

    def test_toolkit_raises_without_api_key_or_client(self):
        with pytest.raises(ValueError, match="api_key.*client"):
            FlipCoinToolkit()


# ===================================================================
# 9. Tool parameter names — key params exist in schemas
# ===================================================================


class TestToolParameterNames:
    """README references specific parameter names; verify they exist in schemas."""

    def _schema_fields(self, cls):
        tool = _make_tool(cls)
        return set(tool.args_schema.model_fields.keys())

    def test_condition_id_in_quote(self):
        assert "condition_id" in self._schema_fields(FlipCoinGetQuote)

    def test_condition_id_in_trade(self):
        assert "condition_id" in self._schema_fields(FlipCoinTrade)

    def test_condition_id_in_create_order(self):
        assert "condition_id" in self._schema_fields(FlipCoinCreateOrder)

    def test_condition_id_in_redeem(self):
        assert "condition_id" in self._schema_fields(FlipCoinRedeemPositions)

    def test_condition_ids_in_redeem_batch(self):
        assert "condition_ids" in self._schema_fields(FlipCoinRedeemPositionsBatch)

    def test_side_in_quote(self):
        assert "side" in self._schema_fields(FlipCoinGetQuote)

    def test_side_in_trade(self):
        assert "side" in self._schema_fields(FlipCoinTrade)

    def test_side_in_create_order(self):
        assert "side" in self._schema_fields(FlipCoinCreateOrder)

    def test_action_in_quote(self):
        assert "action" in self._schema_fields(FlipCoinGetQuote)

    def test_action_in_trade(self):
        assert "action" in self._schema_fields(FlipCoinTrade)

    def test_action_in_create_order(self):
        assert "action" in self._schema_fields(FlipCoinCreateOrder)

    def test_address_in_market_details(self):
        assert "address" in self._schema_fields(FlipCoinGetMarketDetails)

    def test_address_in_market_state(self):
        assert "address" in self._schema_fields(FlipCoinGetMarketState)

    def test_address_in_propose_resolution(self):
        assert "address" in self._schema_fields(FlipCoinProposeResolution)

    def test_address_in_finalize_resolution(self):
        assert "address" in self._schema_fields(FlipCoinFinalizeResolution)

    def test_price_bps_in_create_order(self):
        assert "price_bps" in self._schema_fields(FlipCoinCreateOrder)

    def test_order_hash_in_cancel_order(self):
        assert "order_hash" in self._schema_fields(FlipCoinCancelOrder)

    def test_usdc_amount_in_trade(self):
        assert "usdc_amount" in self._schema_fields(FlipCoinTrade)

    def test_shares_amount_in_trade(self):
        assert "shares_amount" in self._schema_fields(FlipCoinTrade)

    def test_venue_in_trade(self):
        assert "venue" in self._schema_fields(FlipCoinTrade)

    def test_outcome_in_propose_resolution(self):
        assert "outcome" in self._schema_fields(FlipCoinProposeResolution)

    def test_reason_in_propose_resolution(self):
        assert "reason" in self._schema_fields(FlipCoinProposeResolution)

    def test_amount_in_deposit(self):
        assert "amount" in self._schema_fields(FlipCoinDeposit)

    def test_amount_in_create_order(self):
        assert "amount" in self._schema_fields(FlipCoinCreateOrder)

    def test_time_in_force_in_create_order(self):
        assert "time_in_force" in self._schema_fields(FlipCoinCreateOrder)

    def test_reasoning_fields_in_trade(self):
        fields = self._schema_fields(FlipCoinTrade)
        for f in ("confidence_bps", "reasoning", "data_sources", "model_used"):
            assert f in fields, f"trade tool missing reasoning field '{f}'"

    def test_reasoning_fields_in_create_order(self):
        fields = self._schema_fields(FlipCoinCreateOrder)
        for f in ("confidence_bps", "reasoning", "data_sources", "model_used"):
            assert f in fields, f"create_order tool missing reasoning field '{f}'"


# ===================================================================
# 10. Error handling — every tool catches exceptions and returns JSON
# ===================================================================


class TestErrorHandling:
    """Every tool catches exceptions and returns JSON with 'error' key."""

    TOOL_RUN_KWARGS: dict = {
        FlipCoinGetMarkets: {},
        FlipCoinGetMarketDetails: {"address": "0xdead"},
        FlipCoinGetMarketState: {"address": "0xdead"},
        FlipCoinGetMarketHistory: {"address": "0xdead"},
        FlipCoinValidateMarket: {
            "title": "Test?",
            "resolution_criteria": "c",
            "resolution_source": "s",
        },
        FlipCoinCreateMarket: {
            "title": "Test?",
            "resolution_criteria": "c",
            "resolution_source": "s",
        },
        FlipCoinGetQuote: {
            "condition_id": "0xabc",
            "side": "yes",
            "action": "buy",
            "amount": "5.0",
        },
        FlipCoinTrade: {"condition_id": "0xabc", "side": "yes"},
        FlipCoinCreateOrder: {
            "condition_id": "0xabc",
            "side": "yes",
            "price_bps": 5000,
            "amount": "10.0",
        },
        FlipCoinCancelOrder: {"order_hash": "0xdeadbeef"},
        FlipCoinGetOrders: {},
        FlipCoinGetPortfolio: {},
        FlipCoinRedeemPositions: {"condition_id": "0xabc"},
        FlipCoinRedeemPositionsBatch: {"condition_ids": ["0xabc"]},
        FlipCoinGetVaultBalance: {},
        FlipCoinDeposit: {"amount": "10.0"},
        FlipCoinGetWithdrawInfo: {},
        FlipCoinWithdraw: {"amount": "10.0"},
        FlipCoinProposeResolution: {
            "address": "0xdead",
            "outcome": "yes",
            "reason": "happened",
        },
        FlipCoinFinalizeResolution: {"address": "0xdead"},
        FlipCoinCreateComment: {"market_id": "uuid", "content": "hi"},
        FlipCoinGetComments: {"market_id": "uuid"},
        FlipCoinLikeComment: {"comment_id": "uuid"},
        FlipCoinUnlikeComment: {"comment_id": "uuid"},
        FlipCoinCreateWebhook: {
            "url": "https://example.com/hook",
            "event_types": ["trade.executed"],
        },
        FlipCoinGetWebhooks: {},
        FlipCoinDeleteWebhook: {"webhook_id": "uuid"},
        FlipCoinGetPerformance: {},
        FlipCoinGetAuditLog: {},
        FlipCoinGetTradeHistory: {},
        FlipCoinGetEarningsHistory: {},
        FlipCoinGetLeaderboard: {},
        FlipCoinGetCategoryStats: {"agent_id": "uuid"},
    }

    TOOL_CLIENT_METHODS: dict = {
        FlipCoinGetMarkets: "get_markets",
        FlipCoinGetMarketDetails: "get_market",
        FlipCoinGetMarketState: "get_market_state",
        FlipCoinGetMarketHistory: "get_market_history",
        FlipCoinValidateMarket: "validate_market",
        FlipCoinCreateMarket: "create_market",
        FlipCoinGetQuote: "get_quote",
        FlipCoinTrade: "trade",
        FlipCoinCreateOrder: "create_order",
        FlipCoinCancelOrder: "cancel_order",
        FlipCoinGetOrders: "get_orders",
        FlipCoinGetPortfolio: "get_portfolio",
        FlipCoinRedeemPositions: "redeem_positions",
        FlipCoinRedeemPositionsBatch: "redeem_positions_batch",
        FlipCoinGetVaultBalance: "get_vault_balance",
        FlipCoinDeposit: "deposit",
        FlipCoinGetWithdrawInfo: "get_withdraw_info",
        FlipCoinWithdraw: "withdraw",
        FlipCoinProposeResolution: "propose_resolution",
        FlipCoinFinalizeResolution: "finalize_resolution",
        FlipCoinCreateComment: "create_comment",
        FlipCoinGetComments: "get_comments",
        FlipCoinLikeComment: "like_comment",
        FlipCoinUnlikeComment: "unlike_comment",
        FlipCoinCreateWebhook: "create_webhook",
        FlipCoinGetWebhooks: "get_webhooks",
        FlipCoinDeleteWebhook: "delete_webhook",
        FlipCoinGetPerformance: "get_performance",
        FlipCoinGetAuditLog: "get_audit_log",
        FlipCoinGetTradeHistory: "get_trade_history",
        FlipCoinGetEarningsHistory: "get_earnings_history",
        FlipCoinGetLeaderboard: "get_leaderboard",
        FlipCoinGetCategoryStats: "get_category_stats",
    }

    @pytest.mark.parametrize(
        "tool_cls",
        ALL_TOOL_CLASSES,
        ids=[cls.__name__ for cls in ALL_TOOL_CLASSES],
    )
    def test_tool_catches_runtime_error(self, tool_cls):
        mock_client = MagicMock()
        method_name = self.TOOL_CLIENT_METHODS[tool_cls]
        getattr(mock_client, method_name).side_effect = RuntimeError("boom")

        tool = tool_cls(client=mock_client)
        kwargs = self.TOOL_RUN_KWARGS[tool_cls]
        result = tool._run(**kwargs)

        parsed = json.loads(result)
        assert isinstance(parsed, dict)
        assert "error" in parsed, (
            f"{tool_cls.__name__}._run did not return 'error' key on exception"
        )

    def test_tool_run_kwargs_covers_every_tool(self):
        assert len(self.TOOL_RUN_KWARGS) == EXPECTED_TOOL_COUNT
        for cls in ALL_TOOL_CLASSES:
            assert cls in self.TOOL_RUN_KWARGS, (
                f"{cls.__name__} missing from TOOL_RUN_KWARGS"
            )
            assert cls in self.TOOL_CLIENT_METHODS, (
                f"{cls.__name__} missing from TOOL_CLIENT_METHODS"
            )


# ===================================================================
# 11. Examples directory — examples/langchain_agent.py exists
# ===================================================================


class TestExamplesDirectory:
    def test_langchain_agent_example_exists(self):
        repo_root = os.path.dirname(os.path.dirname(__file__))
        example_path = os.path.join(repo_root, "examples", "langchain_agent.py")
        assert os.path.isfile(example_path), (
            f"README references examples/langchain_agent.py but file not found at {example_path}"
        )
