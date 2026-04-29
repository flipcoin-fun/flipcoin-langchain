"""Advanced toolkit construction and configuration tests."""

from __future__ import annotations

from unittest.mock import MagicMock, patch

import pytest

from langchain_flipcoin import FlipCoinToolkit


class TestToolkitClientSharing:
    """Verify all tools share the same client instance."""

    def test_all_tools_share_same_client_object(self):
        """Every tool must reference the exact same client object."""
        client = MagicMock()
        toolkit = FlipCoinToolkit(client=client)
        tools = toolkit.get_tools()
        for tool in tools:
            assert tool.client is client, (
                f"{tool.name} has a different client instance"
            )

    @patch("flipcoin.FlipCoin")
    def test_api_key_builds_single_client(self, mock_cls):
        """When using api_key, only one FlipCoin client should be created."""
        mock_cls.return_value = MagicMock()
        toolkit = FlipCoinToolkit(api_key="fc_test")
        tools = toolkit.get_tools()
        # FlipCoin constructor called exactly once
        mock_cls.assert_called_once()
        # All tools share it
        expected_client = mock_cls.return_value
        for tool in tools:
            assert tool.client is expected_client


class TestToolkitValidation:
    """Verify toolkit validation behavior."""

    def test_no_args_raises_value_error(self):
        with pytest.raises(ValueError, match="api_key.*client"):
            FlipCoinToolkit()

    def test_empty_api_key_creates_client(self):
        """Empty string api_key should still attempt to create client."""
        with patch("flipcoin.FlipCoin") as mock_cls:
            mock_cls.return_value = MagicMock()
            # Empty string is not None, so it will try to create
            toolkit = FlipCoinToolkit(api_key="")
            mock_cls.assert_called_once_with(api_key="")

    def test_client_none_requires_api_key(self):
        """Explicitly passing client=None should require api_key."""
        with pytest.raises(ValueError):
            FlipCoinToolkit(client=None)

    def test_client_takes_precedence_over_api_key(self):
        """If both client and api_key provided, client wins (no SDK import)."""
        client = MagicMock()
        # This should NOT try to import flipcoin or create a new client
        toolkit = FlipCoinToolkit(client=client, api_key="fc_should_ignore")
        tools = toolkit.get_tools()
        for tool in tools:
            assert tool.client is client


class TestToolkitGetToolsIdempotent:
    """get_tools() can be called multiple times safely."""

    def test_multiple_calls_return_fresh_lists(self):
        client = MagicMock()
        toolkit = FlipCoinToolkit(client=client)
        tools1 = toolkit.get_tools()
        tools2 = toolkit.get_tools()
        # Same number of tools
        assert len(tools1) == len(tools2)
        # Same tool names
        assert [t.name for t in tools1] == [t.name for t in tools2]
        # But different list objects
        assert tools1 is not tools2

    def test_tool_count_matches_module_export(self):
        from langchain_flipcoin.toolkit import FlipCoinToolkit as Toolkit

        client = MagicMock()
        toolkit = Toolkit(client=client)
        # The toolkit must produce one tool per `BaseTool` subclass exported
        # from langchain_flipcoin.tools — keeps wiring honest if we add a tool.
        from langchain_flipcoin import tools as tools_pkg
        from langchain_core.tools import BaseTool as _BaseTool

        exported_tool_classes = [
            obj
            for name in tools_pkg.__all__
            for obj in [getattr(tools_pkg, name)]
            if isinstance(obj, type) and issubclass(obj, _BaseTool)
        ]
        assert len(toolkit.get_tools()) == len(exported_tool_classes)
