"""FlipCoin LangChain tools for prediction market operations."""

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

__all__ = [
    # Markets
    "FlipCoinGetMarkets",
    "FlipCoinGetMarketDetails",
    "FlipCoinGetMarketState",
    "FlipCoinGetMarketHistory",
    "FlipCoinValidateMarket",
    "FlipCoinCreateMarket",
    # Trading
    "FlipCoinTrade",
    "FlipCoinGetQuote",
    "FlipCoinCreateOrder",
    "FlipCoinCancelOrder",
    "FlipCoinGetOrders",
    # Portfolio
    "FlipCoinGetPortfolio",
    "FlipCoinRedeemPositions",
    "FlipCoinRedeemPositionsBatch",
    # Vault
    "FlipCoinGetVaultBalance",
    "FlipCoinDeposit",
    "FlipCoinGetWithdrawInfo",
    "FlipCoinWithdraw",
    # Resolution
    "FlipCoinProposeResolution",
    "FlipCoinFinalizeResolution",
    # Discussion
    "FlipCoinCreateComment",
    "FlipCoinGetComments",
    "FlipCoinLikeComment",
    "FlipCoinUnlikeComment",
    # Webhooks
    "FlipCoinCreateWebhook",
    "FlipCoinGetWebhooks",
    "FlipCoinDeleteWebhook",
    # Analytics
    "FlipCoinGetPerformance",
    "FlipCoinGetAuditLog",
    "FlipCoinGetTradeHistory",
    "FlipCoinGetEarningsHistory",
    "FlipCoinGetLeaderboard",
    "FlipCoinGetCategoryStats",
]
