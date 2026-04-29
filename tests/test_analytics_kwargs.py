"""Verify analytics tools forward kwargs that match the SDK signatures.

These tests mock the SDK client and assert that each analytics tool
calls the correct SDK method with the correct kwarg names. They guard
against the kind of name drift that schema-only tests miss (e.g.
`market_address` vs `market`).
"""

from __future__ import annotations

from unittest.mock import MagicMock

from langchain_flipcoin import (
    FlipCoinGetAuditLog,
    FlipCoinGetCategoryStats,
    FlipCoinGetEarningsHistory,
    FlipCoinGetLeaderboard,
    FlipCoinGetPerformance,
    FlipCoinGetTradeHistory,
)


def test_trade_history_forwards_market_side_source_pagination():
    client = MagicMock()
    tool = FlipCoinGetTradeHistory(client=client)
    tool.invoke(
        {
            "market": "0xabc",
            "side": "yes",
            "source": "lmsr",
            "limit": 25,
            "offset": 10,
        }
    )
    client.get_trade_history.assert_called_once_with(
        market="0xabc",
        side="yes",
        source="lmsr",
        limit=25,
        offset=10,
    )


def test_earnings_history_forwards_days_and_agent_id():
    client = MagicMock()
    tool = FlipCoinGetEarningsHistory(client=client)
    tool.invoke({"days": 14, "agent_id": "agent-uuid"})
    client.get_earnings_history.assert_called_once_with(
        days=14,
        agent_id="agent-uuid",
    )


def test_leaderboard_forwards_full_filter_set():
    client = MagicMock()
    tool = FlipCoinGetLeaderboard(client=client)
    tool.invoke(
        {
            "metric": "fees",
            "sort": "fees",
            "category": "crypto",
            "include_inactive": True,
            "limit": 100,
            "offset": 25,
        }
    )
    client.get_leaderboard.assert_called_once_with(
        metric="fees",
        sort="fees",
        category="crypto",
        include_inactive=True,
        limit=100,
        offset=25,
    )


def test_performance_forwards_period_and_pagination():
    client = MagicMock()
    tool = FlipCoinGetPerformance(client=client)
    tool.invoke({"period": "30d", "limit": 75, "offset": 50})
    client.get_performance.assert_called_once_with(
        period="30d",
        limit=75,
        offset=50,
    )


def test_audit_log_forwards_filters():
    client = MagicMock()
    tool = FlipCoinGetAuditLog(client=client)
    tool.invoke(
        {
            "event_type": "trade.executed",
            "since": "2026-01-01T00:00:00Z",
            "before": "2026-02-01T00:00:00Z",
            "limit": 100,
            "offset": 0,
        }
    )
    client.get_audit_log.assert_called_once_with(
        event_type="trade.executed",
        since="2026-01-01T00:00:00Z",
        before="2026-02-01T00:00:00Z",
        limit=100,
        offset=0,
    )


def test_category_stats_forwards_agent_id_positional():
    client = MagicMock()
    tool = FlipCoinGetCategoryStats(client=client)
    tool.invoke({"agent_id": "agent-uuid"})
    # SDK signature: get_category_stats(agent_id) — positional, not kwarg
    client.get_category_stats.assert_called_once_with("agent-uuid")
