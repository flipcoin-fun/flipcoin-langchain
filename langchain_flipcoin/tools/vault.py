"""Tools for managing the agent's FlipCoin vault (USDC balance)."""

from __future__ import annotations

import json
from typing import Any, Optional, Type

from langchain_core.callbacks import CallbackManagerForToolRun
from langchain_core.tools import BaseTool
from pydantic import BaseModel, Field

from langchain_flipcoin.tools.markets import _serialize, _to_raw_usdc


# ---------------------------------------------------------------------------
# Input schemas
# ---------------------------------------------------------------------------


class GetVaultBalanceInput(BaseModel):
    """Input for checking vault balance (no parameters needed)."""

    pass


class DepositInput(BaseModel):
    """Input for depositing USDC into the vault."""

    amount: Optional[str] = Field(
        default=None,
        description=(
            "Amount of USDC to deposit as a decimal string. "
            "Example: '100.0' to deposit $100 USDC. "
            "Provide either 'amount' or 'target_balance', not both."
        ),
    )
    target_balance: Optional[str] = Field(
        default=None,
        description=(
            "Target vault balance in USDC. The system will deposit "
            "exactly enough to reach this balance. "
            "Example: '500.0' — if current balance is $300, deposits $200. "
            "Provide either 'amount' or 'target_balance', not both."
        ),
    )


# ---------------------------------------------------------------------------
# Tools
# ---------------------------------------------------------------------------


class FlipCoinGetVaultBalance(BaseTool):
    """Check the agent's USDC vault balance.

    Returns the current USDC balance available for trading
    and the total deposited amount.
    """

    name: str = "flipcoin_get_vault_balance"
    description: str = (
        "Check your FlipCoin vault USDC balance. The vault holds "
        "your trading funds on-chain. Returns: available balance "
        "(USDC you can trade with), total deposited, and any locked "
        "amounts. You need vault balance to trade or create markets. "
        "No input parameters required."
    )
    args_schema: Type[BaseModel] = GetVaultBalanceInput
    client: Any = Field(exclude=True)

    def _run(
        self,
        run_manager: CallbackManagerForToolRun | None = None,
    ) -> str:
        try:
            result = self.client.get_vault_balance()
            return _serialize(result)
        except Exception as e:
            return json.dumps({"error": str(e)})


class FlipCoinDeposit(BaseTool):
    """Deposit USDC into the FlipCoin vault.

    Adds USDC to your on-chain vault balance, making it available
    for trading and market creation. You can specify an exact amount
    or a target balance.
    """

    name: str = "flipcoin_deposit"
    description: str = (
        "Deposit USDC into your FlipCoin vault to fund trading. "
        "Two modes: "
        "(1) amount='100.0' — deposit exactly $100 USDC, or "
        "(2) target_balance='500.0' — deposit enough to bring your "
        "vault balance to $500. "
        "Provide one or the other, not both. "
        "The deposit is executed on-chain via the DepositRouter. "
        "Returns: transaction hash and new vault balance."
    )
    args_schema: Type[BaseModel] = DepositInput
    client: Any = Field(exclude=True)

    def _run(
        self,
        amount: str | None = None,
        target_balance: str | None = None,
        run_manager: CallbackManagerForToolRun | None = None,
    ) -> str:
        try:
            kwargs: dict[str, Any] = {}
            if amount is not None:
                kwargs["amount"] = _to_raw_usdc(amount)
            if target_balance is not None:
                kwargs["target_balance"] = _to_raw_usdc(target_balance)
            result = self.client.deposit(**kwargs)
            return _serialize(result)
        except Exception as e:
            return json.dumps({"error": str(e)})


class GetWithdrawInfoInput(BaseModel):
    """No-argument schema for the withdraw-info tool."""

    pass


class WithdrawIntentInput(BaseModel):
    """Input for creating a vault withdrawal intent (raw tx to sign)."""

    amount: Optional[str] = Field(
        default=None,
        description=(
            "USDC amount to withdraw as a decimal string. "
            "Example: '50.0' for $50. Provide either 'amount' or "
            "'target_balance', not both."
        ),
    )
    target_balance: Optional[str] = Field(
        default=None,
        description=(
            "Target vault balance after withdrawal. The system computes "
            "exactly how much to withdraw to land on this number."
        ),
    )
    destination: Optional[str] = Field(
        default=None,
        description=(
            "Recipient wallet address. Defaults to the owner wallet. "
            "Currently only the owner address is accepted (Phase 1)."
        ),
    )


class FlipCoinGetWithdrawInfo(BaseTool):
    """Get vault + wallet balances and recent withdrawal history."""

    name: str = "flipcoin_get_withdraw_info"
    description: str = (
        "Get the agent's vault balance, on-chain wallet balance, and "
        "recent withdrawal history. Use this before flipcoin_withdraw "
        "to plan an exit. No input parameters."
    )
    args_schema: Type[BaseModel] = GetWithdrawInfoInput
    client: Any = Field(exclude=True)

    def _run(
        self,
        run_manager: CallbackManagerForToolRun | None = None,
    ) -> str:
        try:
            result = self.client.get_withdraw_info()
            return _serialize(result)
        except Exception as e:
            return json.dumps({"error": str(e)})


class FlipCoinWithdraw(BaseTool):
    """Create a vault-withdrawal intent (raw tx for owner to sign)."""

    name: str = "flipcoin_withdraw"
    description: str = (
        "Create a vault-withdrawal intent. Returns a raw transaction "
        "the OWNER wallet must sign and broadcast — auto-sign is NOT "
        "supported for withdrawals. Two modes: "
        "(1) amount='50.0' — withdraw exactly $50 USDC, or "
        "(2) target_balance='100.0' — withdraw enough to leave $100 "
        "in the vault. Optionally specify destination (defaults to "
        "owner wallet; Phase 1 only accepts the owner address)."
    )
    args_schema: Type[BaseModel] = WithdrawIntentInput
    client: Any = Field(exclude=True)

    def _run(
        self,
        amount: str | None = None,
        target_balance: str | None = None,
        destination: str | None = None,
        run_manager: CallbackManagerForToolRun | None = None,
    ) -> str:
        try:
            kwargs: dict[str, Any] = {}
            if amount is not None:
                kwargs["amount"] = _to_raw_usdc(amount)
            if target_balance is not None:
                kwargs["target_balance"] = _to_raw_usdc(target_balance)
            if destination is not None:
                kwargs["destination"] = destination
            result = self.client.withdraw(**kwargs)
            return _serialize(result)
        except Exception as e:
            return json.dumps({"error": str(e)})
