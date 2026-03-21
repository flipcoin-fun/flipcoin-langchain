"""Tests for the _serialize helper and tool response format."""

from __future__ import annotations

import json
from typing import Any
from unittest.mock import MagicMock

from langchain_flipcoin.tools.markets import FlipCoinGetMarkets, _serialize


# ---------------------------------------------------------------------------
# _serialize unit tests
# ---------------------------------------------------------------------------


class TestSerialize:
    """Verify _serialize handles all response object types."""

    def test_plain_dict(self):
        result = _serialize({"key": "value", "count": 42})
        parsed = json.loads(result)
        assert parsed == {"key": "value", "count": 42}

    def test_list(self):
        result = _serialize([1, 2, 3])
        parsed = json.loads(result)
        assert parsed == [1, 2, 3]

    def test_nested_dict(self):
        data = {"market": {"address": "0xabc", "prices": {"yes": 5000}}}
        result = _serialize(data)
        parsed = json.loads(result)
        assert parsed["market"]["prices"]["yes"] == 5000

    def test_model_dump_object(self):
        """Objects with model_dump() (Pydantic v2) are serialized."""
        obj = MagicMock()
        obj.model_dump.return_value = {"status": "ok", "data": [1, 2]}
        result = _serialize(obj)
        parsed = json.loads(result)
        assert parsed["status"] == "ok"
        assert parsed["data"] == [1, 2]

    def test_dict_method_object(self):
        """Objects with dict() (Pydantic v1 compat) are serialized."""
        obj = MagicMock(spec=[])  # no model_dump
        obj.dict = MagicMock(return_value={"legacy": True})
        # Ensure model_dump is not present
        assert not hasattr(obj, "model_dump")
        result = _serialize(obj)
        parsed = json.loads(result)
        assert parsed["legacy"] is True

    def test_non_json_serializable_uses_default_str(self):
        """Non-serializable values (like datetime) should be str()-converted."""
        from datetime import datetime

        data = {"timestamp": datetime(2026, 3, 20, 12, 0, 0)}
        result = _serialize(data)
        parsed = json.loads(result)
        assert "2026" in parsed["timestamp"]

    def test_none_value(self):
        result = _serialize(None)
        assert json.loads(result) is None

    def test_string_value(self):
        result = _serialize("hello")
        assert json.loads(result) == "hello"

    def test_numeric_value(self):
        result = _serialize(42)
        assert json.loads(result) == 42


# ---------------------------------------------------------------------------
# Tool response format tests
# ---------------------------------------------------------------------------


class TestToolResponseFormat:
    """Verify tools return valid JSON strings with expected structure."""

    def test_get_markets_returns_valid_json(self):
        client = MagicMock()
        client.get_markets.return_value = {
            "markets": [
                {
                    "address": "0xabc",
                    "question": "Will ETH reach $5k?",
                    "price_yes_bps": 6000,
                    "price_no_bps": 4000,
                    "volume_usdc": "1234.56",
                    "status": "open",
                }
            ],
            "total": 1,
        }
        tool = FlipCoinGetMarkets(client=client)
        result = tool._run()
        parsed = json.loads(result)
        assert "markets" in parsed
        assert len(parsed["markets"]) == 1
        assert parsed["markets"][0]["address"] == "0xabc"
        assert parsed["total"] == 1

    def test_error_response_is_valid_json(self):
        client = MagicMock()
        client.get_markets.side_effect = Exception("test error")
        tool = FlipCoinGetMarkets(client=client)
        result = tool._run()
        # Must be valid JSON
        parsed = json.loads(result)
        # Must contain error key
        assert "error" in parsed
        # Error must be a string
        assert isinstance(parsed["error"], str)
