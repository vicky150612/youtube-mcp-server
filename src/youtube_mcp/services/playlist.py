"""FR-05 playlist proposals and confirmed creation.

A proposal is immutable content: an unguessable ID (>= 128 random bits), a
SHA-256 digest of its canonical content, the owner's account fingerprint and a
15-minute expiry. Lifecycle state lives separately in ``ProposalStore`` so the
content whose digest is verified never changes. Candidates are scored with the
shared ``score_video``; untrusted metadata never influences anything but ranking.
With ``seed_video_ids`` (ADR-0012) candidates come from one ``videos.list`` call on
the seeds, in the order given, instead of a topic search.

Creation follows the plan's step order (Section 3): load, reject bad state, verify
digest, write-quota pre-check, write scope, explicit confirmation, then mark
``creating`` before any write so a replay can never create a second playlist.
"""

import hashlib
import json
import secrets
import statistics
from collections.abc import Callable, Sequence
from dataclasses import asdict, replace
from datetime import datetime, timedelta
from threading import RLock

from youtube_mcp.clock import SystemClock
from youtube_mcp.errors import (
    AppError, AuthRequiredError, ChannelRequiredError, ConfirmationError, ConstraintError,
    NotFoundError, OverBudgetError, ProposalStateError, ProviderError, QuotaExceededError,
    RateLimitedError,
)
from youtube_mcp.models import (
    ConstraintCheck, CreatedPlaylist, PlaylistAnalysis, PlaylistConstraints, PlaylistProposal,
    ProposalState, ScoredVideo, ShareCount, Video,
)
from youtube_mcp.services.similarity import (
    CANDIDATE_BATCHES, SEARCH_RESULTS, build_query, keywords, rank, score_video,
    search_candidates, tokens, total_cost,
)

__all__ = [
    "PROPOSAL_TTL",
    "ConfirmFn",
    "PlaylistService",
    "ProposalStore",
    "analyse_playlist",
    "format_duration",
    "manual_export",
    "proposal_digest",
]

ConfirmFn = Callable[[PlaylistProposal], bool]

PROPOSAL_TTL = timedelta(minutes=15)
ID_BYTES = 24  # 192 random bits (FR-05.9 requires at least 128)
WRITE_UNITS = 50  # playlists.insert and playlistItems.insert each cost 50 units
MAX_TITLE_CHARS = 150  # YouTube playlist title limit
WRITE_SCOPE_CHECK_CALLS = 2  # channels.list calls made while verifying the write grant
# Errors that stop adding further items: later calls would fail the same way.
STOP_ADDING = (QuotaExceededError, OverBudgetError, AuthRequiredError, ChannelRequiredError,
               RateLimitedError)
# Errors raised before a request reaches Google or rejected by it, so no playlist exists.
NOT_CREATED = (OverBudgetError, AuthRequiredError, ChannelRequiredError, QuotaExceededError,
               RateLimitedError)


def format_duration(seconds: int) -> str:
    hours, rest = divmod(seconds, 3600)
    minutes, secs = divmod(rest, 60)
    return f"{hours}:{minutes:02d}:{secs:02d}" if hours else f"{minutes}:{secs:02d}"


def manual_export(proposal: PlaylistProposal) -> str:
    """Plain-text list of the proposal's videos for adding them by hand."""
    lines = [f"{v.title} ({format_duration(v.duration_s or 0)}): "
             f"https://www.youtube.com/watch?v={v.video_id}" for v in proposal.videos]
    return "To add these videos yourself: " + "; ".join(lines)


def _shares(videos: Sequence[Video], name) -> tuple[ShareCount, ...]:
    counts: dict[str, list[int]] = {}
    for video in videos:
        entry = counts.setdefault(name(video), [0, 0])
        entry[0] += 1
        entry[1] += video.duration_s or 0
    ordered = sorted(counts.items(), key=lambda item: (-item[1][0], item[0]))
    return tuple(ShareCount(key, videos, seconds) for key, (videos, seconds) in ordered)


def analyse_playlist(videos: Sequence[Video],
                     checks: Sequence[ConstraintCheck] = ()) -> PlaylistAnalysis:
    """Summarise durations, channels, languages and checks of ``videos`` (deterministic).

    Pure function on internal models: no provider calls and no quota. Unknown
    durations count as 0 seconds and unknown languages as ``"unknown"``.
    """
    durations = [v.duration_s or 0 for v in videos]
    total = sum(durations)
    count = len(durations)
    shortest, longest = (min(durations), max(durations)) if durations else (0, 0)
    mean = round(total / count) if count else 0
    median = round(statistics.median(durations)) if count else 0
    channels = _shares(videos, lambda v: v.channel_title or v.channel_id or "unknown")
    languages = _shares(videos, lambda v: v.language or "unknown")
    passed = sum(1 for c in checks if c.passed)
    summary = (
        f"{count} video{'s' if count != 1 else ''}, {format_duration(total)} total"
        + (f" ({format_duration(shortest)} to {format_duration(longest)} each, median "
           f"{format_duration(median)})" if count else "")
        + f"; {len(channels)} channel{'s' if len(channels) != 1 else ''}"
        + (f"; languages: {', '.join(f'{s.name} {s.videos}' for s in languages)}"
           if languages else "")
        + (f"; {passed} of {len(checks)} checks passed" if checks else "")
        + "."
    )
    return PlaylistAnalysis(
        video_count=count, total_duration_s=total, shortest_s=shortest, longest_s=longest,
        mean_s=mean, median_s=median, channels=channels, languages=languages,
        checks_passed=passed, checks_total=len(checks), summary=summary,
    )


def _canonical(value):
    if isinstance(value, datetime):
        return value.isoformat()
    if isinstance(value, dict):
        return {k: _canonical(v) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [_canonical(v) for v in value]
    return value


def proposal_digest(proposal: PlaylistProposal) -> str:
    """SHA-256 of every field except proposal_id, digest and expires_at (sorted-key UTF-8 JSON)."""
    content = asdict(proposal)
    for field in ("proposal_id", "digest", "expires_at"):
        content.pop(field)
    data = json.dumps(_canonical(content), sort_keys=True, ensure_ascii=False,
                      separators=(",", ":"))
    return hashlib.sha256(data.encode("utf-8")).hexdigest()


class ProposalStore:
    """In-memory proposals and their lifecycle state (never persisted)."""

    def __init__(self):
        self._proposals: dict[str, PlaylistProposal] = {}
        self._states: dict[str, ProposalState] = {}
        self._lock = RLock()

    def add(self, proposal: PlaylistProposal) -> None:
        """Store a new proposal; the owner's earlier open proposals become ``superseded``."""
        with self._lock:
            for key, existing in self._proposals.items():
                if existing.owner == proposal.owner and self._states[key] == "proposed":
                    self._states[key] = "superseded"
            self._proposals[proposal.proposal_id] = proposal
            self._states[proposal.proposal_id] = "proposed"

    def get(self, proposal_id: str) -> tuple[PlaylistProposal, ProposalState] | None:
        with self._lock:
            if proposal_id not in self._proposals:
                return None
            return self._proposals[proposal_id], self._states[proposal_id]

    def transition(self, proposal_id: str, expected: ProposalState, new: ProposalState) -> bool:
        """Atomically move ``expected`` -> ``new``; False if the state was different."""
        with self._lock:
            if self._states.get(proposal_id) != expected:
                return False
            self._states[proposal_id] = new
            return True

    def set_state(self, proposal_id: str, new: ProposalState) -> None:
        with self._lock:
            self._states[proposal_id] = new


def _topic_video(topic: str) -> Video:
    # The topic is compared against title, description and tags of each candidate.
    return Video("", topic, "", tags=(topic,), description=topic)


class PlaylistService:
    """FR-05: playlist proposals, confirmed creation and cancellation."""

    def __init__(self, provider, quota, clock=None, store: ProposalStore | None = None):
        self.provider = provider
        self.quota = quota
        self.clock = clock or SystemClock()
        self.store = store if store is not None else ProposalStore()

    def propose(self, constraints: PlaylistConstraints) -> PlaylistProposal:
        """Select videos that satisfy ``constraints`` and store an immutable proposal.

        Makes no writes. Raises ``ConstraintError`` when the constraints cannot be met.
        """
        c = constraints
        if not 0 <= c.tolerance < 1:
            raise ConstraintError("The duration tolerance must be between 0 and 1.")
        if c.max_video_s > c.total_duration_s:
            raise ConstraintError("The maximum video length cannot exceed the total duration.")
        with self.quota.tool_scope():
            if c.seed_video_ids:
                self.quota.check(total_cost(self.quota, {"channels.list": 1, "videos.list": 1}))
                owner = self.provider.account_fingerprint()
                found = {v.video_id: v for v in self.provider.get_videos(list(c.seed_video_ids))}
            else:
                self.quota.check(total_cost(self.quota, {
                    "channels.list": 1, "videos.list": CANDIDATE_BATCHES, "search.list": 2,
                }))
                owner = self.provider.account_fingerprint()
                terms = keywords(tokens(c.topic), 6) or tokens(c.topic)
                ids = search_candidates(
                    lambda q, pages: self.provider.search_videos(
                        q, max_results=SEARCH_RESULTS, pages=pages),
                    [build_query(terms)], set(),
                )
                candidates = self.provider.get_videos(ids) if ids else []
        if c.seed_video_ids:
            ordered, skipped = [], []
            for key in c.seed_video_ids:
                video = found.get(key)
                if video is not None and self._eligible(c, video):
                    ordered.append(video)
                else:
                    skipped.append(key)  # private, deleted, unknown duration, too long, language
            selected, unknown = self._fill(c, ordered, seeded=True)
        else:
            skipped = []
            selected, unknown = self._select(c, candidates)
        total = sum(v.duration_s for v in selected)
        proposal = PlaylistProposal(
            proposal_id=secrets.token_urlsafe(ID_BYTES),
            digest="",
            owner=owner,
            constraints=c,
            videos=tuple(selected),
            total_duration_s=total,
            checks=self._checks(c, selected, unknown, total),
            unknown_language=tuple(unknown),
            write_cost=WRITE_UNITS * (1 + len(selected)),
            expires_at=self.clock.now() + PROPOSAL_TTL,
            skipped_seeds=tuple(skipped),
        )
        proposal = replace(proposal, digest=proposal_digest(proposal))
        self.store.add(proposal)
        return proposal

    @staticmethod
    def _eligible(c: PlaylistConstraints, video: Video) -> bool:
        if not video.available or video.duration_s is None or video.duration_s <= 0:
            return False  # unknown or unparseable duration cannot satisfy duration constraints
        if video.duration_s > c.max_video_s:
            return False
        if video.language is None:
            return c.allow_unknown_language
        return c.language is None or video.language == c.language

    def _select(self, c: PlaylistConstraints, candidates: list[Video]):
        topic = _topic_video(c.topic)
        unique = {v.video_id: v for v in candidates if self._eligible(c, v)}
        ranked = rank([ScoredVideo(v, *score_video(topic, v)) for v in unique.values()],
                      lambda s: s.video.video_id)
        return self._fill(c, [item.video for item in ranked])

    @staticmethod
    def _fill(c: PlaylistConstraints, ordered: list[Video], *, seeded: bool = False):
        """Greedily take ``ordered`` videos up to the target within the tolerance."""
        lower = c.total_duration_s * (1 - c.tolerance)
        upper = c.total_duration_s * (1 + c.tolerance)
        selected, total = [], 0
        for video in ordered:
            if total >= c.total_duration_s:
                break
            if total + video.duration_s <= upper:
                selected.append(video)
                total += video.duration_s
        if total < lower:
            source = "among the seed videos" if seeded else "for this topic"
            hint = ("Add more seed videos, lower the total duration, raise the maximum video "
                    "length, or allow unknown-language videos." if seeded else
                    "Broaden the topic, lower the total duration, raise the maximum video length, "
                    "or allow unknown-language videos.")
            raise ConstraintError(
                f"Only {format_duration(total)} of suitable videos were found {source}; "
                f"the target is {format_duration(c.total_duration_s)} (within 10%).",
                hint,
            )
        unknown = [v.video_id for v in selected if v.language is None]
        return selected, unknown

    @staticmethod
    def _checks(c, selected, unknown, total) -> tuple[ConstraintCheck, ...]:
        longest = max(v.duration_s for v in selected)
        lower = round(c.total_duration_s * (1 - c.tolerance))
        upper = round(c.total_duration_s * (1 + c.tolerance))
        if c.language:
            language = f"{len(selected) - len(unknown)} of {len(selected)} videos are in '{c.language}'"
        else:
            language = "No language requested"
        language += (f"; {len(unknown)} unknown-language video(s) included because you allowed "
                     "them and flagged" if unknown else "; unknown-language videos excluded")
        return (
            ConstraintCheck("max_video_length", longest <= c.max_video_s,
                            f"Longest video {format_duration(longest)}; limit "
                            f"{format_duration(c.max_video_s)}."),
            ConstraintCheck("total_within_tolerance", lower <= total <= upper,
                            f"Total {format_duration(total)}; target "
                            f"{format_duration(c.total_duration_s)} "
                            f"({format_duration(lower)} to {format_duration(upper)})."),
            ConstraintCheck("language", True, language + "."),
        )

    # Creation (FR-05.6 to FR-05.11)

    def _load(self, proposal_id: str) -> PlaylistProposal:
        found = self.store.get(proposal_id)
        if found is None:
            raise NotFoundError("Unknown playlist proposal.", "Generate a fresh proposal.")
        proposal, state = found
        if self.clock.now() >= proposal.expires_at:
            self.store.transition(proposal_id, "proposed", "expired")
            raise ProposalStateError("The proposal has expired.")
        if state != "proposed":
            raise ProposalStateError(f"The proposal can no longer be used (state: {state}).")
        if proposal_digest(proposal) != proposal.digest:
            raise ProposalStateError("The proposal content changed after it was generated.")
        return proposal

    def prepare(self, proposal_id: str) -> PlaylistProposal:
        """Steps 1-5: validate the proposal, pre-check write quota and obtain write scope.

        Makes no writes. Call before asking for confirmation; ``create`` repeats
        every check, so a stale preparation can never authorise a write.
        """
        proposal = self._load(proposal_id)
        with self.quota.tool_scope():
            self.quota.check(total_cost(self.quota, {
                "channels.list": 1 + WRITE_SCOPE_CHECK_CALLS,
                "playlists.insert": 1,
                "playlistItems.insert": len(proposal.videos),
            }))
            if self.provider.account_fingerprint() != proposal.owner:
                raise ProposalStateError("The proposal belongs to a different YouTube account.")
            self.provider.ensure_write_scope()
        return proposal

    def create(self, proposal_id: str, confirm: ConfirmFn) -> CreatedPlaylist:
        """Create the playlist only after ``confirm`` explicitly accepts this exact proposal."""
        proposal = self.prepare(proposal_id)
        try:
            accepted = confirm(proposal) is True
        except Exception:  # noqa: BLE001 - an unsupported or failed elicitation fails closed
            accepted = False
        if not accepted:
            raise ConfirmationError(
                "The playlist was not created because it was not explicitly confirmed.",
                manual_export(proposal),
            )
        if self.clock.now() >= proposal.expires_at:
            self.store.transition(proposal_id, "proposed", "expired")
            raise ProposalStateError("The proposal expired before it was confirmed.")
        if not self.store.transition(proposal_id, "proposed", "creating"):
            raise ProposalStateError("The proposal is already being created or was used.")
        return self._write(proposal)

    def _write(self, proposal: PlaylistProposal) -> CreatedPlaylist:
        title = proposal.constraints.topic[:MAX_TITLE_CHARS]
        with self.quota.tool_scope():
            try:
                playlist_id = self.provider.create_playlist(title, proposal.constraints.privacy)
            except NOT_CREATED:
                self.store.set_state(proposal.proposal_id, "proposed")  # nothing was created
                raise
            except AppError:
                # The request may have reached Google; never allow a retry that could duplicate.
                self.store.set_state(proposal.proposal_id, "cancelled")
                raise ProviderError(
                    "Playlist creation failed and may not have completed.",
                    "Check your YouTube playlists before generating a fresh proposal.",
                ) from None
            added, failed = [], []
            stopped = False
            for video in proposal.videos:
                if stopped:
                    failed.append(video.video_id)
                    continue
                try:
                    self.provider.add_playlist_item(playlist_id, video.video_id)
                    added.append(video.video_id)
                except STOP_ADDING:
                    failed.append(video.video_id)
                    stopped = True
                except AppError:
                    failed.append(video.video_id)
        self.store.set_state(proposal.proposal_id, "partially-created" if failed else "created")
        added_videos = [v for v in proposal.videos if v.video_id in set(added)]
        return CreatedPlaylist(
            playlist_id=playlist_id,
            url=f"https://www.youtube.com/playlist?list={playlist_id}",
            added=tuple(added),
            failed=tuple(failed),
            analysis=analyse_playlist(added_videos, proposal.checks),
        )

    def cancel(self, proposal_id: str) -> None:
        """Cancel an open proposal (local state only; makes no provider call)."""
        found = self.store.get(proposal_id)
        if found is None:
            raise NotFoundError("Unknown playlist proposal.", "Generate a fresh proposal.")
        if found[1] == "cancelled":
            return
        if not self.store.transition(proposal_id, "proposed", "cancelled"):
            raise ProposalStateError(f"The proposal cannot be cancelled (state: {found[1]}).")
