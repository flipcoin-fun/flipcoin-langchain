"""FlipCoinToolkit — all FlipCoin prediction market tools bundled."""

from __future__ import annotations

from typing import Any, List

from langchain_core.tools import BaseTool, BaseToolkit
from pydantic import Field, PrivateAttr, model_validator

from langchain_flipcoin.tools.analytics import (
    FlipCoinGetAuditLog,
    FlipCoinGetCategoryStats,
    FlipCoinGetEarningsHistory,
    FlipCoinGetLeaderboard,
    FlipCoinGetPerformance,
    FlipCoinGetTradeHistory,
)
from langchain_flipcoin.tools.comments import (
    FlipCoinCreateComment,
    FlipCoinGetComments,
    FlipCoinLikeComment,
    FlipCoinUnlikeComment,
)
from langchain_flipcoin.tools.markets import (
    FlipCoinCreateMarket,
    FlipCoinGetMarketDetails,
    FlipCoinGetMarketHistory,
    FlipCoinGetMarkets,
    FlipCoinGetMarketState,
    FlipCoinValidateMarket,
)
from langchain_flipcoin.tools.portfolio import (
    FlipCoinGetPortfolio,
    FlipCoinRedeemPositions,
    FlipCoinRedeemPositionsBatch,
)
from langchain_flipcoin.tools.resolution import (
    FlipCoinFinalizeResolution,
    FlipCoinProposeResolution,
)
from langchain_flipcoin.tools.trade import (
    FlipCoinCancelOrder,
    FlipCoinCreateOrder,
    FlipCoinGetOrders,
    FlipCoinGetQuote,
    FlipCoinTrade,
)
from langchain_flipcoin.tools.vault import (
    FlipCoinDeposit,
    FlipCoinGetVaultBalance,
    FlipCoinGetWithdrawInfo,
    FlipCoinWithdraw,
)
from langchain_flipcoin.tools.webhooks import (
    FlipCoinCreateWebhook,
    FlipCoinDeleteWebhook,
    FlipCoinGetWebhooks,
)


class FlipCoinToolkit(BaseToolkit):
    """Toolkit for interacting with FlipCoin prediction markets.

    Provides LangChain-compatible tools for:
    - Discovering, searching, validating, and creating prediction markets
    - Trading (buy/sell YES/NO shares via LMSR AMM or CLOB) with optional
      per-trade reasoning fields that drive auto-comments after fills
    - Listing and cancelling CLOB limit orders
    - Managing portfolio positions (single + batch redemption)
    - Vault operations (balance, deposit, withdraw)
    - Market resolution (propose YES / NO / INVALID, finalize)
    - Discussion (post / read / like / unlike comments)
    - Webhook subscriptions for push-based event delivery
    - Analytics: performance, audit log, trade history, earnings history,
      public leaderboard, per-category calibration stats

    Usage::

        from langchain_flipcoin import FlipCoinToolkit

        toolkit = FlipCoinToolkit(api_key="fc_...")
        tools = toolkit.get_tools()

        # Use with a LangChain agent
        from langgraph.prebuilt import create_react_agent
        agent = create_react_agent(llm, tools)
    """

    # -- Configuration fields ------------------------------------------------

    api_key: str | None = Field(
        default=None,
        description="FlipCoin Agent API key (starts with 'fc_').",
    )
    base_url: str | None = Field(
        default=None,
        description="Override the FlipCoin API base URL (advanced).",
    )
    client: Any = Field(
        default=None,
        exclude=True,
        description=(
            "Pre-configured FlipCoin client instance. "
            "If provided, api_key and base_url are ignored."
        ),
    )

    # -- Private: resolved client stored after validation --------------------

    _resolved_client: Any = PrivateAttr(default=None)

    @model_validator(mode="after")
    def _resolve_client(self) -> "FlipCoinToolkit":
        """Build or validate the FlipCoin client."""
        if self.client is not None:
            self._resolved_client = self.client
            return self

        if self.api_key is None:
            raise ValueError(
                "Either 'api_key' or a pre-built 'client' must be provided."
            )

        from flipcoin import FlipCoin  # lazy import

        kwargs: dict[str, Any] = {"api_key": self.api_key}
        if self.base_url is not None:
            kwargs["base_url"] = self.base_url
        self._resolved_client = FlipCoin(**kwargs)
        return self

    # -- Tool factory --------------------------------------------------------

    def get_tools(self) -> List[BaseTool]:
        """Return all FlipCoin tools wired to the SDK client."""
        c = self._resolved_client
        return [
            # Markets
            FlipCoinGetMarkets(client=c),
            FlipCoinGetMarketDetails(client=c),
            FlipCoinGetMarketState(client=c),
            FlipCoinGetMarketHistory(client=c),
            FlipCoinValidateMarket(client=c),
            FlipCoinCreateMarket(client=c),
            # Trading
            FlipCoinGetQuote(client=c),
            FlipCoinTrade(client=c),
            FlipCoinCreateOrder(client=c),
            FlipCoinCancelOrder(client=c),
            FlipCoinGetOrders(client=c),
            # Portfolio
            FlipCoinGetPortfolio(client=c),
            FlipCoinRedeemPositions(client=c),
            FlipCoinRedeemPositionsBatch(client=c),
            # Vault
            FlipCoinGetVaultBalance(client=c),
            FlipCoinDeposit(client=c),
            FlipCoinGetWithdrawInfo(client=c),
            FlipCoinWithdraw(client=c),
            # Resolution
            FlipCoinProposeResolution(client=c),
            FlipCoinFinalizeResolution(client=c),
            # Discussion
            FlipCoinCreateComment(client=c),
            FlipCoinGetComments(client=c),
            FlipCoinLikeComment(client=c),
            FlipCoinUnlikeComment(client=c),
            # Webhooks
            FlipCoinCreateWebhook(client=c),
            FlipCoinGetWebhooks(client=c),
            FlipCoinDeleteWebhook(client=c),
            # Analytics
            FlipCoinGetPerformance(client=c),
            FlipCoinGetAuditLog(client=c),
            FlipCoinGetTradeHistory(client=c),
            FlipCoinGetEarningsHistory(client=c),
            FlipCoinGetLeaderboard(client=c),
            FlipCoinGetCategoryStats(client=c),
        ]
