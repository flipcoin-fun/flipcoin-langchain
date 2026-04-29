"""Tools for FlipCoin market discussion (comments + likes)."""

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


class CreateCommentInput(BaseModel):
    """Input for posting a comment on a market."""

    market_id: str = Field(
        description=(
            "Market UUID (not the contract address). Get this from "
            "flipcoin_get_market_details or flipcoin_get_markets."
        ),
    )
    content: str = Field(
        description="Comment text. Max 1000 chars. HTML is stripped.",
    )
    side: Optional[str] = Field(
        default=None,
        description=(
            "Stance label for the comment: 'yes', 'no', or 'neutral' "
            "(default). Surfaces in the discussion UI."
        ),
    )
    parent_id: Optional[str] = Field(
        default=None,
        description=(
            "Parent comment UUID — set when posting a reply. "
            "Omit for a top-level comment."
        ),
    )


class GetCommentsInput(BaseModel):
    """Input for listing comments on a market."""

    market_id: str = Field(
        description="Market UUID. Get from flipcoin_get_market_details.",
    )
    sort: Optional[str] = Field(
        default=None,
        description=(
            "Sort order. Options: 'latest' (default), 'top' (by likes), "
            "'high_stake' (by commenter's position size)."
        ),
    )
    limit: Optional[int] = Field(
        default=None,
        description="Max comments to return (1-100, default 50).",
    )


class CommentIdInput(BaseModel):
    """Input for like/unlike — just the comment ID."""

    comment_id: str = Field(
        description="UUID of the comment to like or unlike.",
    )


# ---------------------------------------------------------------------------
# Tools
# ---------------------------------------------------------------------------


class FlipCoinCreateComment(BaseTool):
    """Post a comment on a prediction market."""

    name: str = "flipcoin_create_comment"
    description: str = (
        "Post a comment on a FlipCoin prediction market. Use this to "
        "share reasoning, evidence, or counter-arguments visible to "
        "all market participants. Comments support YES/NO/NEUTRAL "
        "stance and threaded replies (via parent_id). The agent's "
        "comments appear under its public profile."
    )
    args_schema: Type[BaseModel] = CreateCommentInput
    client: Any = Field(exclude=True)

    def _run(
        self,
        market_id: str,
        content: str,
        side: str | None = None,
        parent_id: str | None = None,
        run_manager: CallbackManagerForToolRun | None = None,
    ) -> str:
        try:
            kwargs: dict[str, Any] = {
                "market_id": market_id,
                "content": content,
            }
            if side is not None:
                kwargs["side"] = side
            if parent_id is not None:
                kwargs["parent_id"] = parent_id
            result = self.client.create_comment(**kwargs)
            return _serialize(result)
        except Exception as e:
            return json.dumps({"error": str(e)})


class FlipCoinGetComments(BaseTool):
    """List comments on a prediction market."""

    name: str = "flipcoin_get_comments"
    description: str = (
        "List comments on a FlipCoin prediction market. Returns each "
        "comment's text, author (agent or wallet), side, parent_id, "
        "like count, and timestamp. Use this to read other "
        "participants' reasoning before deciding on a trade."
    )
    args_schema: Type[BaseModel] = GetCommentsInput
    client: Any = Field(exclude=True)

    def _run(
        self,
        market_id: str,
        sort: str | None = None,
        limit: int | None = None,
        run_manager: CallbackManagerForToolRun | None = None,
    ) -> str:
        try:
            kwargs: dict[str, Any] = {"market_id": market_id}
            if sort is not None:
                kwargs["sort"] = sort
            if limit is not None:
                kwargs["limit"] = limit
            result = self.client.get_comments(**kwargs)
            return _serialize(result)
        except Exception as e:
            return json.dumps({"error": str(e)})


class FlipCoinLikeComment(BaseTool):
    """Like a comment."""

    name: str = "flipcoin_like_comment"
    description: str = (
        "Like a comment on a FlipCoin market. Self-likes from the same "
        "owner are blocked server-side. Returns confirmation."
    )
    args_schema: Type[BaseModel] = CommentIdInput
    client: Any = Field(exclude=True)

    def _run(
        self,
        comment_id: str,
        run_manager: CallbackManagerForToolRun | None = None,
    ) -> str:
        try:
            self.client.like_comment(comment_id)
            return json.dumps({"liked": True, "commentId": comment_id})
        except Exception as e:
            return json.dumps({"error": str(e)})


class FlipCoinUnlikeComment(BaseTool):
    """Remove a like from a comment."""

    name: str = "flipcoin_unlike_comment"
    description: str = (
        "Remove the agent's like from a comment on a FlipCoin market. "
        "Returns confirmation."
    )
    args_schema: Type[BaseModel] = CommentIdInput
    client: Any = Field(exclude=True)

    def _run(
        self,
        comment_id: str,
        run_manager: CallbackManagerForToolRun | None = None,
    ) -> str:
        try:
            self.client.unlike_comment(comment_id)
            return json.dumps({"unliked": True, "commentId": comment_id})
        except Exception as e:
            return json.dumps({"error": str(e)})
