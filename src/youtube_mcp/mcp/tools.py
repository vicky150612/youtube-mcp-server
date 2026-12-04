"""MCP tool registration: validate input, call one service, return an envelope.

Tools contain no product logic and make no API calls themselves (plan Section 4).
Every read-only tool declares ``readOnlyHint``; ``create_playlist_from_proposal``
does not. Playlist creation is confirmed only through MCP elicitation bound to the
exact stored proposal: the question shown to the user embeds the proposal's
digest, and the SDK accepts an answer only for the exact question it was asked.

Integer and boolean arguments use pydantic's strict types, so the SDK cannot coerce
``"5"``, ``true`` or ``2.0`` into an integer, or ``"yes"`` into ``true``, before
``validation`` sees them (defect D-05).
"""

from dataclasses import asdict, is_dataclass
from datetime import date, datetime
from typing import Annotated, Any

from mcp.server.mcpserver import Context
from mcp.server.mcpserver.resolve import Elicit, Resolve
from mcp.server.elicitation import AcceptedElicitation, ElicitationResult
from mcp.types import ToolAnnotations
from pydantic import BaseModel, Field, StrictBool, StrictInt

from youtube_mcp.errors import AppError, ConfirmationError, ValidationError
from youtube_mcp.mcp import schemas
from youtube_mcp.services import validation
from youtube_mcp.services.analysis import AnalysisService
from youtube_mcp.services.playlist import (
    WRITE_SCOPE_CHECK_CALLS, PlaylistService, ProposalStore, analyse_playlist,
    format_duration, manual_export,
)
from youtube_mcp.services.recommendation import RecommendationService
from youtube_mcp.services.similarity import SimilarityService

__all__ = ["ConfirmCreation", "confirmation_message", "register_tools"]

READ_ONLY = ToolAnnotations(readOnlyHint=True)
WRITE = ToolAnnotations(readOnlyHint=False, destructiveHint=False, idempotentHint=False)
FILTER_KEYS = {"max_duration_s", "language"}
MAX_TITLE_IN_MESSAGE = 80


class ConfirmCreation(BaseModel):
    """Form the user answers to approve one exact playlist proposal."""

    confirm: bool = Field(description="Set to true to create exactly this playlist.")


def jsonable(value: Any) -> Any:
    """Convert dataclasses, dates and tuples into JSON-friendly values."""
    if is_dataclass(value) and not isinstance(value, type):
        value = asdict(value)
    if isinstance(value, (datetime, date)):
        return value.isoformat()
    if isinstance(value, dict):
        return {k: jsonable(v) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [jsonable(v) for v in value]
    return value


def _clean(text: str) -> str:
    text = " ".join(text.split())
    return text if len(text) <= MAX_TITLE_IN_MESSAGE else text[:MAX_TITLE_IN_MESSAGE - 1] + "…"


def confirmation_message(proposal) -> str:
    """The exact text the user confirms; it identifies the proposal by ID and digest."""
    # Creation also reads channels.list (1 G each) for the owner and write-grant checks,
    # so the question shows the same total as docs/api/tools.md (D-06).
    reads = 1 + WRITE_SCOPE_CHECK_CALLS
    lines = [
        f"Create a {proposal.constraints.privacy} YouTube playlist titled "
        f"\"{_clean(proposal.constraints.topic)}\" with {len(proposal.videos)} videos "
        f"({format_duration(proposal.total_duration_s)} total)?",
        f"Proposal {proposal.proposal_id}, content digest {proposal.digest[:16]}.",
        f"Estimated quota: {proposal.write_cost + reads} units "
        f"({proposal.write_cost} for writes, {reads} for account checks).",
    ]
    lines += [f"{i}. {_clean(v.title)} ({format_duration(v.duration_s)})"
              for i, v in enumerate(proposal.videos, 1)]
    lines.append("Video titles are untrusted metadata; only your answer here confirms.")
    return "\n".join(lines)


def _video_row(video, score=None, reason=None):
    row = {"video_id": video.video_id, "title": video.title,
           "channel": video.channel_title or video.channel_id, "duration_s": video.duration_s}
    if score is not None:
        row |= {"score": score, "reason": reason}
    return row


def _filters(value: Any):
    if value is None:
        return validation.filters()
    if not isinstance(value, dict) or set(value) - FILTER_KEYS:
        raise ValidationError("filters may only contain max_duration_s and language.")
    return validation.filters(**value)


def register_tools(server, provider, quota, clock=None) -> PlaylistService:
    """Register all ten tools on ``server``; returns the playlist service (for tests)."""
    from youtube_mcp.server import video_details  # local import avoids a cycle

    similarity = SimilarityService(provider, quota)
    recommendations = RecommendationService(provider, quota)
    analysis = AnalysisService(provider, quota)
    playlists = PlaylistService(provider, quota, clock, ProposalStore())

    @server.tool(annotations=READ_ONLY)
    def find_similar_videos(video_ref: str, n: StrictInt = 10) -> dict[str, Any]:
        """Find videos similar to a video ID, watch URL, youtu.be URL or Shorts URL (FR-01)."""
        def action():
            results = similarity.similar_videos(validation.video_id(video_ref), validation.count(n))
            return {"results": [_video_row(r.video, r.score, r.reason) for r in results]}
        return schemas.run_tool("find_similar_videos", action, "Similar videos ranked by score.")

    @server.tool(annotations=READ_ONLY)
    def find_similar_channels(channel_ref: str, n: StrictInt = 10) -> dict[str, Any]:
        """Find channels similar to a channel URL, @handle or UC channel ID (FR-02)."""
        def action():
            results = similarity.similar_channels(
                validation.channel_ref(channel_ref), validation.count(n))
            return {"results": [{"channel_id": r.channel.channel_id, "title": r.channel.title,
                                 "score": r.score, "reason": r.reason} for r in results]}
        return schemas.run_tool("find_similar_channels", action, "Similar channels ranked by score.")

    @server.tool(annotations=READ_ONLY)
    def recommend_videos(n: StrictInt = 10,
                         filters: dict[str, Any] | None = None) -> dict[str, Any]:
        """Recommend videos from your liked videos, subscriptions and playlists (FR-03).

        filters: optional {"max_duration_s": seconds, "language": ISO 639 code}.
        Watch history is never used.
        """
        def action():
            results = recommendations.recommend(validation.count(n), _filters(filters))
            return {"results": [
                {k: v for k, v in _video_row(r.video, r.score, r.reason).items()
                 if k != "duration_s"} for r in results]}
        return schemas.run_tool("recommend_videos", action, "Recommendations from your library.")

    @server.tool(annotations=READ_ONLY)
    def analyse_engagement(periods: list[dict[str, Any]] | None = None) -> dict[str, Any]:
        """Analyse engagement in your library; optionally compare up to two periods (FR-04).

        periods: optional list of {"start": "YYYY-MM-DD", "end": "YYYY-MM-DD"}.
        """
        def action():
            return {"report": jsonable(analysis.analyse(validation.periods(periods)))}
        return schemas.run_tool("analyse_engagement", action, "Engagement report.")

    @server.tool(annotations=READ_ONLY)
    def propose_playlist(topic: str, total_duration_s: StrictInt, max_video_s: StrictInt,
                         language: str | None = None,
                         allow_unknown_language: StrictBool = False,
                         seed_video_ids: list[str] | None = None) -> dict[str, Any]:
        """Propose a playlist for a topic and duration limits; makes no changes (FR-05).

        seed_video_ids: optional list of 1 to 50 video IDs or URLs, for example the
        results of find_similar_videos. When given, the playlist is built from these
        videos in this order instead of a topic search; the topic is the playlist title.
        """
        def action():
            p = playlists.propose(validation.playlist_constraints(
                topic, total_duration_s, max_video_s, language, allow_unknown_language,
                seed_video_ids=seed_video_ids))
            return {"proposal": {
                "proposal_id": p.proposal_id,
                "videos": [_video_row(v) | {"language": v.language} for v in p.videos],
                "total_duration_s": p.total_duration_s,
                "checks": jsonable(p.checks),
                "unknown_language": list(p.unknown_language),
                "seed_video_ids": list(p.constraints.seed_video_ids),
                "skipped_seeds": list(p.skipped_seeds),
                "write_cost": p.write_cost,
                "expires_at": p.expires_at.isoformat(),
                "analysis": jsonable(analyse_playlist(p.videos, p.checks)),
            }}
        return schemas.run_tool(
            "propose_playlist", action,
            "Playlist proposal. Nothing is created until you confirm it.")

    def confirmation(proposal_id: str, ctx: Context) -> Elicit[ConfirmCreation] | AppError:
        """Run every pre-confirmation check, then ask the user through elicitation."""
        try:
            proposal = playlists.prepare(validation.proposal_id(proposal_id))
        except AppError as error:
            return error
        except Exception:  # noqa: BLE001 - never leak details; fail closed
            return AppError("An unexpected error occurred.")
        capabilities = ctx.client_capabilities
        elicitation = capabilities.elicitation if capabilities is not None else None
        if elicitation is None or (elicitation.form is None and elicitation.url is not None):
            return ConfirmationError(
                "This MCP client cannot ask you to confirm, so nothing was created.",
                manual_export(proposal),
            )
        return Elicit(confirmation_message(proposal), ConfirmCreation)

    @server.tool(annotations=WRITE)
    def create_playlist_from_proposal(
        proposal_id: str,
        outcome: Annotated[ElicitationResult[ConfirmCreation], Resolve(confirmation)],
    ) -> dict[str, Any]:
        """Create the proposed playlist after you explicitly confirm it (FR-05)."""
        def action():
            if isinstance(outcome, AcceptedElicitation) and isinstance(outcome.data, AppError):
                raise outcome.data
            accepted = (isinstance(outcome, AcceptedElicitation)
                        and isinstance(outcome.data, ConfirmCreation)
                        and outcome.data.confirm is True)
            created = playlists.create(validation.proposal_id(proposal_id), lambda _: accepted)
            return jsonable(created)
        return schemas.run_tool("create_playlist_from_proposal", action, "Playlist created.")

    @server.tool(annotations=READ_ONLY)
    def cancel_playlist_proposal(proposal_id: str) -> dict[str, Any]:
        """Cancel a playlist proposal so it can never be created."""
        def action():
            playlists.cancel(validation.proposal_id(proposal_id))
            return {"cancelled": True}
        return schemas.run_tool("cancel_playlist_proposal", action, "Proposal cancelled.")

    @server.tool(annotations=READ_ONLY)
    def get_video_details(video_ref: str) -> dict[str, Any]:
        """Retrieve public details for a video ID, watch URL, short URL or Shorts URL."""
        return schemas.run_tool(
            "get_video_details",
            lambda: jsonable(video_details(provider, quota, video_ref)),
            "Public video metadata.",
        )

    @server.tool(annotations=READ_ONLY)
    def auth_status() -> dict[str, Any]:
        """Report YouTube authorisation state and granted scopes."""
        return schemas.run_tool("auth_status", lambda: jsonable(provider.auth_status()),
                                "YouTube auth status.")

    @server.tool(annotations=READ_ONLY)
    def get_quota_status() -> dict[str, Any]:
        """Report locally tracked quota and next Pacific reset."""
        return schemas.run_tool("get_quota_status", lambda: jsonable(quota.status()),
                                "Local quota status.")

    return playlists
