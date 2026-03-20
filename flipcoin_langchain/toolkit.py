"""FlipCoinToolkit — all FlipCoin prediction market tools bundled."""

from __future__ import annotations

from typing import Any, List

from langchain_core.tools import BaseTool, BaseToolkit
from pydantic import Field, PrivateAttr, model_validator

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


class FlipCoinToolkit(BaseToolkit):
    """Toolkit for interacting with FlipCoin prediction markets.

    Provides LangChain-compatible tools for:
    - Discovering and searching prediction markets
    - Trading (buy/sell YES/NO shares via LMSR AMM or CLOB)
    - Managing portfolio positions
    - Vault operations (deposit/check balance)
    - Market creation and resolution

    Usage::

        from flipcoin_langchain import FlipCoinToolkit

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
        """Return all FlipCoin tools wired to the SDK client.

        Returns:
            A list of 14 LangChain BaseTool instances covering markets,
            trading, portfolio, vault, and resolution operations.
        """
        c = self._resolved_client
        return [
            # Markets
            FlipCoinGetMarkets(client=c),
            FlipCoinGetMarketDetails(client=c),
            FlipCoinGetMarketState(client=c),
            FlipCoinCreateMarket(client=c),
            # Trading
            FlipCoinGetQuote(client=c),
            FlipCoinTrade(client=c),
            FlipCoinCreateOrder(client=c),
            FlipCoinCancelOrder(client=c),
            # Portfolio
            FlipCoinGetPortfolio(client=c),
            FlipCoinRedeemPositions(client=c),
            # Vault
            FlipCoinGetVaultBalance(client=c),
            FlipCoinDeposit(client=c),
            # Resolution
            FlipCoinProposeResolution(client=c),
            FlipCoinFinalizeResolution(client=c),
        ]
