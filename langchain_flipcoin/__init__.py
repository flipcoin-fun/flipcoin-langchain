"""langchain-flipcoin — LangChain tools for FlipCoin prediction markets."""

from langchain_flipcoin.toolkit import FlipCoinToolkit
from langchain_flipcoin.tools import (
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
    FlipCoinTrade,
    FlipCoinUnlikeComment,
    FlipCoinValidateMarket,
    FlipCoinWithdraw,
)

__all__ = [
    "FlipCoinToolkit",
    # Markets
    "FlipCoinGetMarkets",
    "FlipCoinGetMarketDetails",
    "FlipCoinGetMarketState",
    "FlipCoinGetMarketHistory",
    "FlipCoinValidateMarket",
    "FlipCoinCreateMarket",
    # Trading
    "FlipCoinGetQuote",
    "FlipCoinTrade",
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

__version__ = "0.1.0"
