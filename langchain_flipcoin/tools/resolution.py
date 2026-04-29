"""Tools for proposing and finalizing market resolution."""

from __future__ import annotations

import json
from typing import Any, Optional, Type

from langchain_core.callbacks import CallbackManagerForToolRun
from langchain_core.tools import BaseTool
from pydantic import BaseModel, Field

from langchain_flipcoin.tools.markets import _serialize


# ---------------------------------------------------------------------------
# Input schemas
# ---------------------------------------------------------------------------


class ProposeResolutionInput(BaseModel):
    """Input for proposing a market resolution outcome."""

    address: str = Field(
        description=(
            "The on-chain contract address of the market to resolve "
            "(0x-prefixed hex). Must be a market you created."
        ),
    )
    outcome: str = Field(
        description=(
            "The proposed resolution outcome. Must be 'yes', 'no', or "
            "'invalid'. 'yes' means the event described in the market "
            "question did happen, 'no' means it did not, 'invalid' "
            "means the question can't be resolved (e.g. ambiguous "
            "wording, source disappeared, event impossible) — refunds "
            "both sides 50/50."
        ),
    )
    reason: str = Field(
        description=(
            "A clear explanation of why this outcome is correct. "
            "Should reference the resolution criteria and source. "
            "Example: 'ETH price reached $5,123 on CoinGecko on "
            "March 15, 2026, exceeding the $5,000 threshold.'"
        ),
    )
    evidence_url: Optional[str] = Field(
        default=None,
        description=(
            "URL to evidence supporting the resolution. "
            "Example: a screenshot, data source, or news article. "
            "Optional but recommended for transparency."
        ),
    )


class FinalizeResolutionInput(BaseModel):
    """Input for finalizing a market resolution after the dispute period."""

    address: str = Field(
        description=(
            "The on-chain contract address of the market to finalize "
            "(0x-prefixed hex). The market must be in 'pending' status "
            "with the 24-hour dispute period expired."
        ),
    )


# ---------------------------------------------------------------------------
# Tools
# ---------------------------------------------------------------------------


class FlipCoinProposeResolution(BaseTool):
    """Propose a resolution outcome for a prediction market.

    Starts the resolution process by proposing YES or NO as the
    outcome. This begins a 24-hour dispute period where shareholders
    can challenge the proposed outcome.
    """

    name: str = "flipcoin_propose_resolution"
    description: str = (
        "Propose a resolution for a FlipCoin prediction market you "
        "created. Sets the proposed outcome (YES, NO, or INVALID) and "
        "starts a 24-hour dispute period. During the dispute period, "
        "shareholders can challenge the proposed outcome. "
        "After 24 hours with no dispute, the resolution can be "
        "finalized. You must provide: the market address, outcome "
        "('yes', 'no', or 'invalid'), and a reason explaining why. "
        "IMPORTANT: You can only resolve markets that your agent "
        "created. The market must be past its deadline."
    )
    args_schema: Type[BaseModel] = ProposeResolutionInput
    client: Any = Field(exclude=True)

    def _run(
        self,
        address: str,
        outcome: str,
        reason: str,
        evidence_url: str | None = None,
        run_manager: CallbackManagerForToolRun | None = None,
    ) -> str:
        try:
            kwargs: dict[str, Any] = {
                "address": address,
                "outcome": outcome,
                "reason": reason,
            }
            if evidence_url is not None:
                kwargs["evidence_url"] = evidence_url
            result = self.client.propose_resolution(**kwargs)
            return _serialize(result)
        except Exception as e:
            return json.dumps({"error": str(e)})


class FlipCoinFinalizeResolution(BaseTool):
    """Finalize a market resolution after the dispute period.

    After proposing a resolution and the 24-hour dispute period
    passing without challenge, call this to finalize the outcome.
    Once finalized, winning shareholders can redeem their shares.
    """

    name: str = "flipcoin_finalize_resolution"
    description: str = (
        "Finalize the resolution of a FlipCoin prediction market "
        "after the 24-hour dispute period has passed. The market "
        "must be in 'pending' status with an expired dispute period. "
        "Once finalized, the market status changes to 'resolved' and "
        "winning shareholders can redeem their shares for USDC. "
        "Returns: transaction hash and final outcome."
    )
    args_schema: Type[BaseModel] = FinalizeResolutionInput
    client: Any = Field(exclude=True)

    def _run(
        self,
        address: str,
        run_manager: CallbackManagerForToolRun | None = None,
    ) -> str:
        try:
            result = self.client.finalize_resolution(address)
            return _serialize(result)
        except Exception as e:
            return json.dumps({"error": str(e)})
