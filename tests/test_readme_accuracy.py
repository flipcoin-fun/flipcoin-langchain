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
    FlipCoinCreateMarket,
    FlipCoinCreateOrder,
    FlipCoinDeposit,
    FlipCoinFinalizeResolution,
    FlipCoinGetMarketDetails,
    FlipCoinGetMarkets,
    FlipCoinGetMarketState,
    FlipCoinGetPortfolio,
    FlipCoinGetQuote,
    FlipCoinProposeResolution,
    FlipCoinRedeemPositions,
    FlipCoinToolkit,
    FlipCoinTrade,
    FlipCoinGetVaultBalance,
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


# All 14 tool classes in the order the README lists them.
ALL_TOOL_CLASSES = [
    # Markets (4)
    FlipCoinGetMarkets,
    FlipCoinGetMarketDetails,
    FlipCoinGetMarketState,
    FlipCoinCreateMarket,
    # Trading (4)
    FlipCoinGetQuote,
    FlipCoinTrade,
    FlipCoinCreateOrder,
    FlipCoinCancelOrder,
    # Portfolio (2)
    FlipCoinGetPortfolio,
    FlipCoinRedeemPositions,
    # Vault (2)
    FlipCoinGetVaultBalance,
    FlipCoinDeposit,
    # Resolution (2)
    FlipCoinProposeResolution,
    FlipCoinFinalizeResolution,
]

# README tool names (from the "Available Tools (14)" tables).
README_TOOL_NAMES = [
    "flipcoin_get_markets",
    "flipcoin_get_market_details",
    "flipcoin_get_market_state",
    "flipcoin_create_market",
    "flipcoin_get_quote",
    "flipcoin_trade",
    "flipcoin_create_order",
    "flipcoin_cancel_order",
    "flipcoin_get_portfolio",
    "flipcoin_redeem_positions",
    "flipcoin_get_vault_balance",
    "flipcoin_deposit",
    "flipcoin_propose_resolution",
    "flipcoin_finalize_resolution",
]


# ===================================================================
# 1. Tool count — README claims 14 tools
# ===================================================================

class TestToolCount:
    """README says 'Available Tools (14)' — verify toolkit returns exactly 14."""

    def test_toolkit_returns_14_tools(self):
        toolkit = _make_toolkit()
        tools = toolkit.get_tools()
        assert len(tools) == 14, f"Expected 14 tools, got {len(tools)}"

    def test_all_tool_classes_count_is_14(self):
        assert len(ALL_TOOL_CLASSES) == 14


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
# 3. Tool categories — README category counts
# ===================================================================

class TestToolCategories:
    """README groups tools: Markets (4), Trading (4), Portfolio (2), Vault (2), Resolution (2)."""

    def _get_tools(self):
        return _make_toolkit().get_tools()

    def test_markets_category_has_4_tools(self):
        market_names = {
            "flipcoin_get_markets",
            "flipcoin_get_market_details",
            "flipcoin_get_market_state",
            "flipcoin_create_market",
        }
        tools = self._get_tools()
        actual = {t.name for t in tools if t.name in market_names}
        assert len(actual) == 4

    def test_trading_category_has_4_tools(self):
        trading_names = {
            "flipcoin_get_quote",
            "flipcoin_trade",
            "flipcoin_create_order",
            "flipcoin_cancel_order",
        }
        tools = self._get_tools()
        actual = {t.name for t in tools if t.name in trading_names}
        assert len(actual) == 4

    def test_portfolio_category_has_2_tools(self):
        portfolio_names = {
            "flipcoin_get_portfolio",
            "flipcoin_redeem_positions",
        }
        tools = self._get_tools()
        actual = {t.name for t in tools if t.name in portfolio_names}
        assert len(actual) == 2

    def test_vault_category_has_2_tools(self):
        vault_names = {
            "flipcoin_get_vault_balance",
            "flipcoin_deposit",
        }
        tools = self._get_tools()
        actual = {t.name for t in tools if t.name in vault_names}
        assert len(actual) == 2

    def test_resolution_category_has_2_tools(self):
        resolution_names = {
            "flipcoin_propose_resolution",
            "flipcoin_finalize_resolution",
        }
        tools = self._get_tools()
        actual = {t.name for t in tools if t.name in resolution_names}
        assert len(actual) == 2

    def test_categories_sum_to_14(self):
        assert 4 + 4 + 2 + 2 + 2 == 14


# ===================================================================
# 4. Public exports — classes listed in README "Using Individual Tools"
# ===================================================================

class TestPublicExports:
    """README shows importing FlipCoinGetMarkets, FlipCoinTrade, etc. from langchain_flipcoin."""

    # Classes the README explicitly imports in the "Using Individual Tools" section.
    README_INDIVIDUAL_IMPORTS = [
        "FlipCoinGetMarkets",
        "FlipCoinTrade",
    ]

    # Full list from __all__
    ALL_EXPORTED = [
        "FlipCoinToolkit",
        "FlipCoinGetMarkets",
        "FlipCoinGetMarketDetails",
        "FlipCoinGetMarketState",
        "FlipCoinCreateMarket",
        "FlipCoinGetQuote",
        "FlipCoinTrade",
        "FlipCoinCreateOrder",
        "FlipCoinCancelOrder",
        "FlipCoinGetPortfolio",
        "FlipCoinRedeemPositions",
        "FlipCoinGetVaultBalance",
        "FlipCoinDeposit",
        "FlipCoinProposeResolution",
        "FlipCoinFinalizeResolution",
    ]

    def test_readme_individual_imports_are_exported(self):
        for name in self.README_INDIVIDUAL_IMPORTS:
            assert hasattr(langchain_flipcoin, name), (
                f"'{name}' mentioned in README but not exported from langchain_flipcoin"
            )

    def test_all_tool_classes_exported(self):
        for name in self.ALL_EXPORTED:
            assert hasattr(langchain_flipcoin, name), (
                f"'{name}' listed in __all__ but not accessible on the module"
            )

    def test_init_all_matches_expected(self):
        actual = set(langchain_flipcoin.__all__)
        expected = set(self.ALL_EXPORTED)
        assert actual == expected, (
            f"__all__ mismatch.\n  Extra: {actual - expected}\n  Missing: {expected - actual}"
        )


# ===================================================================
# 5. Key concepts accuracy
# ===================================================================

class TestKeyConcepts:
    """README key concepts: JSON strings, error key, USDC conversion."""

    # 5a. All tools return JSON strings (never raise)
    def test_tools_return_json_string_on_success(self):
        """Each tool's _run returns a JSON-parseable string on success."""
        mock_client = MagicMock()
        mock_client.get_markets.return_value = {"markets": []}
        tool = FlipCoinGetMarkets(client=mock_client)
        result = tool._run()
        parsed = json.loads(result)
        assert isinstance(parsed, dict)

    # 5b. Error responses contain "error" key
    def test_error_response_contains_error_key(self):
        mock_client = MagicMock()
        mock_client.get_markets.side_effect = RuntimeError("test error")
        tool = FlipCoinGetMarkets(client=mock_client)
        result = tool._run()
        parsed = json.loads(result)
        assert "error" in parsed
        assert "test error" in parsed["error"]

    # 5c. USDC conversion: "5.0" → "5000000"
    def test_usdc_conversion_5_dollars(self):
        assert _to_raw_usdc("5.0") == "5000000"

    def test_usdc_conversion_10_50(self):
        assert _to_raw_usdc("10.50") == "10500000"

    def test_usdc_conversion_0_01(self):
        assert _to_raw_usdc("0.01") == "10000"

    def test_usdc_passthrough_already_raw(self):
        """Large integers without decimal are treated as already raw."""
        assert _to_raw_usdc("5000000") == "5000000"


# ===================================================================
# 6. Python version — pyproject.toml requires >= 3.10
# ===================================================================

class TestPythonVersion:
    """README states Python 3.10+; pyproject.toml must agree."""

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
# 7. Dependencies — flipcoin listed as dependency
# ===================================================================

class TestDependencies:
    """README claims 'pip install langchain-flipcoin' auto-installs flipcoin SDK."""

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
        # Confirm it's 'flipcoin>=...' (not langchain-flipcoin itself)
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
    """README shows FlipCoinToolkit(api_key=...) and FlipCoinToolkit(client=...)."""

    def test_toolkit_accepts_client(self):
        mock_client = MagicMock()
        toolkit = FlipCoinToolkit(client=mock_client)
        tools = toolkit.get_tools()
        assert len(tools) == 14

    @patch("flipcoin.FlipCoin")
    def test_toolkit_accepts_api_key(self, mock_flipcoin_cls):
        mock_flipcoin_cls.return_value = MagicMock()
        toolkit = FlipCoinToolkit(api_key="fc_test123")
        tools = toolkit.get_tools()
        assert len(tools) == 14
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

    # condition_id appears in quote, trade, create_order, redeem
    def test_condition_id_in_quote(self):
        assert "condition_id" in self._schema_fields(FlipCoinGetQuote)

    def test_condition_id_in_trade(self):
        assert "condition_id" in self._schema_fields(FlipCoinTrade)

    def test_condition_id_in_create_order(self):
        assert "condition_id" in self._schema_fields(FlipCoinCreateOrder)

    def test_condition_id_in_redeem(self):
        assert "condition_id" in self._schema_fields(FlipCoinRedeemPositions)

    # side appears in quote, trade, create_order
    def test_side_in_quote(self):
        assert "side" in self._schema_fields(FlipCoinGetQuote)

    def test_side_in_trade(self):
        assert "side" in self._schema_fields(FlipCoinTrade)

    def test_side_in_create_order(self):
        assert "side" in self._schema_fields(FlipCoinCreateOrder)

    # action appears in quote, trade, create_order
    def test_action_in_quote(self):
        assert "action" in self._schema_fields(FlipCoinGetQuote)

    def test_action_in_trade(self):
        assert "action" in self._schema_fields(FlipCoinTrade)

    def test_action_in_create_order(self):
        assert "action" in self._schema_fields(FlipCoinCreateOrder)

    # address for market details, market state, propose/finalize resolution
    def test_address_in_market_details(self):
        assert "address" in self._schema_fields(FlipCoinGetMarketDetails)

    def test_address_in_market_state(self):
        assert "address" in self._schema_fields(FlipCoinGetMarketState)

    def test_address_in_propose_resolution(self):
        assert "address" in self._schema_fields(FlipCoinProposeResolution)

    def test_address_in_finalize_resolution(self):
        assert "address" in self._schema_fields(FlipCoinFinalizeResolution)

    # price_bps in create_order
    def test_price_bps_in_create_order(self):
        assert "price_bps" in self._schema_fields(FlipCoinCreateOrder)

    # order_hash in cancel_order
    def test_order_hash_in_cancel_order(self):
        assert "order_hash" in self._schema_fields(FlipCoinCancelOrder)

    # usdc_amount / shares_amount in trade
    def test_usdc_amount_in_trade(self):
        assert "usdc_amount" in self._schema_fields(FlipCoinTrade)

    def test_shares_amount_in_trade(self):
        assert "shares_amount" in self._schema_fields(FlipCoinTrade)

    # venue in trade
    def test_venue_in_trade(self):
        assert "venue" in self._schema_fields(FlipCoinTrade)

    # outcome and reason in propose_resolution
    def test_outcome_in_propose_resolution(self):
        assert "outcome" in self._schema_fields(FlipCoinProposeResolution)

    def test_reason_in_propose_resolution(self):
        assert "reason" in self._schema_fields(FlipCoinProposeResolution)

    # amount in deposit and create_order
    def test_amount_in_deposit(self):
        assert "amount" in self._schema_fields(FlipCoinDeposit)

    def test_amount_in_create_order(self):
        assert "amount" in self._schema_fields(FlipCoinCreateOrder)

    # time_in_force in create_order
    def test_time_in_force_in_create_order(self):
        assert "time_in_force" in self._schema_fields(FlipCoinCreateOrder)


# ===================================================================
# 10. Error handling — all 14 tools catch exceptions and return JSON
# ===================================================================

class TestErrorHandling:
    """All 14 tools catch exceptions and return JSON with 'error' key."""

    # Mapping from tool class to minimal kwargs that _run needs.
    TOOL_RUN_KWARGS = {
        FlipCoinGetMarkets: {},
        FlipCoinGetMarketDetails: {"address": "0xdead"},
        FlipCoinGetMarketState: {"address": "0xdead"},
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
        FlipCoinTrade: {
            "condition_id": "0xabc",
            "side": "yes",
        },
        FlipCoinCreateOrder: {
            "condition_id": "0xabc",
            "side": "yes",
            "price_bps": 5000,
            "amount": "10.0",
        },
        FlipCoinCancelOrder: {"order_hash": "0xdeadbeef"},
        FlipCoinGetPortfolio: {},
        FlipCoinRedeemPositions: {"condition_id": "0xabc"},
        FlipCoinGetVaultBalance: {},
        FlipCoinDeposit: {"amount": "10.0"},
        FlipCoinProposeResolution: {
            "address": "0xdead",
            "outcome": "yes",
            "reason": "happened",
        },
        FlipCoinFinalizeResolution: {"address": "0xdead"},
    }

    # Map each tool class to the client method it calls.
    TOOL_CLIENT_METHODS = {
        FlipCoinGetMarkets: "get_markets",
        FlipCoinGetMarketDetails: "get_market",
        FlipCoinGetMarketState: "get_market_state",
        FlipCoinCreateMarket: "create_market",
        FlipCoinGetQuote: "get_quote",
        FlipCoinTrade: "trade",
        FlipCoinCreateOrder: "create_order",
        FlipCoinCancelOrder: "cancel_order",
        FlipCoinGetPortfolio: "get_portfolio",
        FlipCoinRedeemPositions: "redeem_positions",
        FlipCoinGetVaultBalance: "get_vault_balance",
        FlipCoinDeposit: "deposit",
        FlipCoinProposeResolution: "propose_resolution",
        FlipCoinFinalizeResolution: "finalize_resolution",
    }

    @pytest.mark.parametrize(
        "tool_cls",
        ALL_TOOL_CLASSES,
        ids=[cls.__name__ for cls in ALL_TOOL_CLASSES],
    )
    def test_tool_catches_runtime_error(self, tool_cls):
        """Tool returns JSON with 'error' key when client raises RuntimeError."""
        mock_client = MagicMock()
        # Make the specific client method this tool calls raise RuntimeError
        method_name = self.TOOL_CLIENT_METHODS[tool_cls]
        getattr(mock_client, method_name).side_effect = RuntimeError("boom")

        tool = tool_cls(client=mock_client)
        kwargs = self.TOOL_RUN_KWARGS[tool_cls]
        result = tool._run(**kwargs)

        # Must be valid JSON
        parsed = json.loads(result)
        assert isinstance(parsed, dict)
        assert "error" in parsed, (
            f"{tool_cls.__name__}._run did not return 'error' key on exception"
        )

    def test_all_14_classes_covered(self):
        """Ensure the TOOL_RUN_KWARGS dict covers all 14 tool classes."""
        assert len(self.TOOL_RUN_KWARGS) == 14
        for cls in ALL_TOOL_CLASSES:
            assert cls in self.TOOL_RUN_KWARGS, f"{cls.__name__} missing from test map"


# ===================================================================
# 11. Examples directory — examples/langchain_agent.py exists
# ===================================================================

class TestExamplesDirectory:
    """README references examples/langchain_agent.py — verify it exists."""

    def test_langchain_agent_example_exists(self):
        repo_root = os.path.dirname(os.path.dirname(__file__))
        example_path = os.path.join(repo_root, "examples", "langchain_agent.py")
        assert os.path.isfile(example_path), (
            f"README references examples/langchain_agent.py but file not found at {example_path}"
        )
