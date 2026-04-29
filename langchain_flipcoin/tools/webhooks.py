"""Tools for managing FlipCoin webhook subscriptions."""

from __future__ import annotations

import json
from typing import Any, Type

from langchain_core.callbacks import CallbackManagerForToolRun
from langchain_core.tools import BaseTool
from pydantic import BaseModel, Field

from langchain_flipcoin.tools.markets import _serialize


# ---------------------------------------------------------------------------
# Input schemas
# ---------------------------------------------------------------------------


class CreateWebhookInput(BaseModel):
    """Input for registering a webhook endpoint."""

    url: str = Field(
        description=(
            "HTTPS URL the platform will POST events to. Must be "
            "publicly reachable. Plain HTTP is rejected. Max 5 webhooks "
            "per agent."
        ),
    )
    event_types: list[str] = Field(
        description=(
            "List of event types to subscribe to. Examples: "
            "'trade.executed', 'order.filled', 'order.cancelled', "
            "'market.created', 'market.resolved', 'resolution.proposed'. "
            "Use the audit-log event types as a reference."
        ),
    )


class WebhookIdInput(BaseModel):
    """Input for deleting a webhook by ID."""

    webhook_id: str = Field(
        description="UUID of the webhook to delete.",
    )


class _NoInput(BaseModel):
    """Tools that take no arguments still need a schema."""

    pass


# ---------------------------------------------------------------------------
# Tools
# ---------------------------------------------------------------------------


class FlipCoinCreateWebhook(BaseTool):
    """Register a webhook endpoint."""

    name: str = "flipcoin_create_webhook"
    description: str = (
        "Register an HTTPS webhook endpoint to receive FlipCoin events "
        "(trade fills, order updates, market resolutions, etc.). Useful "
        "when the agent runs in a long-lived service that prefers "
        "push-based notifications over polling. Max 5 webhooks per agent."
    )
    args_schema: Type[BaseModel] = CreateWebhookInput
    client: Any = Field(exclude=True)

    def _run(
        self,
        url: str,
        event_types: list[str],
        run_manager: CallbackManagerForToolRun | None = None,
    ) -> str:
        try:
            result = self.client.create_webhook(url=url, event_types=event_types)
            return _serialize(result)
        except Exception as e:
            return json.dumps({"error": str(e)})


class FlipCoinGetWebhooks(BaseTool):
    """List the agent's registered webhooks."""

    name: str = "flipcoin_get_webhooks"
    description: str = (
        "List all webhook endpoints registered by this agent, with "
        "their URL, subscribed event types, status, and recent "
        "delivery stats."
    )
    args_schema: Type[BaseModel] = _NoInput
    client: Any = Field(exclude=True)

    def _run(
        self,
        run_manager: CallbackManagerForToolRun | None = None,
    ) -> str:
        try:
            result = self.client.get_webhooks()
            return _serialize(result)
        except Exception as e:
            return json.dumps({"error": str(e)})


class FlipCoinDeleteWebhook(BaseTool):
    """Delete a registered webhook by ID."""

    name: str = "flipcoin_delete_webhook"
    description: str = (
        "Delete a previously registered webhook endpoint by its ID. "
        "After deletion the platform stops sending events to that URL."
    )
    args_schema: Type[BaseModel] = WebhookIdInput
    client: Any = Field(exclude=True)

    def _run(
        self,
        webhook_id: str,
        run_manager: CallbackManagerForToolRun | None = None,
    ) -> str:
        try:
            self.client.delete_webhook(webhook_id)
            return json.dumps({"deleted": True, "webhookId": webhook_id})
        except Exception as e:
            return json.dumps({"error": str(e)})
