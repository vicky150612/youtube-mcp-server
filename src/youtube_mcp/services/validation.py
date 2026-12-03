"""Shared input validation, run by MCP tools before any service or provider call.

Every helper either returns a normalized value or raises ``ValidationError``
with a safe message, so invalid input never reaches the provider. See
``docs/architecture/Architecture_and_Interface_Plan.md`` Section 4 (input rules)
and the range comments on ``Period``, ``Filters`` and ``PlaylistConstraints``.
"""

import re
from collections.abc import Mapping, Sequence
from datetime import date
from typing import Any, get_args
from urllib.parse import parse_qs, urlsplit

from youtube_mcp.errors import ValidationError
from youtube_mcp.models import Filters, Period, PlaylistConstraints, Privacy

__all__ = [
    "MAX_COUNT",
    "MAX_PERIODS",
    "channel_ref",
    "count",
    "filters",
    "iso_date",
    "periods",
    "playlist_constraints",
    "proposal_id",
    "seed_video_ids",
    "video_id",
]

MAX_REF_LENGTH = 2048
MAX_COUNT = 50
MAX_SEEDS = 50  # one videos.list batch (ADR-0012)
MAX_PERIODS = 2
MIN_TOPIC, MAX_TOPIC = 1, 200
MIN_TOTAL_S, MAX_TOTAL_S = 60, 43_200
MIN_VIDEO_S = 60

VIDEO_ID = re.compile(r"[A-Za-z0-9_-]{11}")
CHANNEL_ID = re.compile(r"UC[A-Za-z0-9_-]{22}")
HANDLE = re.compile(r"@[A-Za-z0-9._-]{3,30}")
LANGUAGE = re.compile(r"[a-z]{2,3}")
ISO_DATE = re.compile(r"\d{4}-\d{2}-\d{2}")
CONTROL = re.compile(r"[\x00-\x1f\x7f]")
PROPOSAL_ID = re.compile(r"[A-Za-z0-9_-]{22,64}")
YOUTUBE_HOSTS = {"youtube.com", "www.youtube.com", "m.youtube.com"}

VIDEO_MESSAGE = "Use a YouTube video ID, watch URL, youtu.be URL or Shorts URL."
CHANNEL_MESSAGE = "Use a UC channel ID, an @handle, or a youtube.com channel URL."


def _text(value: Any, message: str) -> str:
    if not isinstance(value, str):
        raise ValidationError(message)
    value = value.strip()
    if not value or len(value) > MAX_REF_LENGTH or CONTROL.search(value):
        raise ValidationError(message)
    return value


def _url(value: str, message: str):
    try:
        url = urlsplit(value)
        host = (url.hostname or "").lower()
        port = url.port
    except ValueError:
        raise ValidationError(message) from None
    if url.scheme.lower() not in {"http", "https"} or url.username or url.password or port:
        raise ValidationError(message)
    return url, host


def _int(value: Any, name: str) -> int:
    if type(value) is not int:  # rejects bool, float and numeric strings
        raise ValidationError(f"{name} must be a whole number.")
    return value


def video_id(ref: Any) -> str:
    """Normalize a video ID, watch URL, ``youtu.be`` URL or Shorts URL to an 11-char ID."""
    ref = _text(ref, VIDEO_MESSAGE)
    if VIDEO_ID.fullmatch(ref):
        return ref
    url, host = _url(ref, VIDEO_MESSAGE)
    candidate = ""
    if host == "youtu.be":
        candidate = url.path.removeprefix("/")
    elif host in YOUTUBE_HOSTS:
        if url.path == "/watch":
            values = parse_qs(url.query).get("v", [])
            candidate = values[0] if len(values) == 1 else ""
        elif url.path.startswith("/shorts/"):
            candidate = url.path.removeprefix("/shorts/").removesuffix("/")
    if not VIDEO_ID.fullmatch(candidate):
        raise ValidationError(VIDEO_MESSAGE)
    return candidate


def channel_ref(ref: Any) -> str:
    """Normalize a channel reference to a ``UC...`` channel ID or an ``@handle``.

    Accepts a UC ID, an ``@handle``, or ``youtube.com/channel/UC...`` and
    ``youtube.com/@handle`` URLs. Resolving a handle is the provider's job.
    """
    ref = _text(ref, CHANNEL_MESSAGE)
    if "://" in ref:
        url, host = _url(ref, CHANNEL_MESSAGE)
        if host not in YOUTUBE_HOSTS:
            raise ValidationError(CHANNEL_MESSAGE)
        path = [part for part in url.path.split("/") if part]
        if len(path) == 2 and path[0] == "channel":
            ref = path[1]
        elif len(path) == 1 and path[0].startswith("@"):
            ref = path[0]
        else:
            raise ValidationError(CHANNEL_MESSAGE)
    if CHANNEL_ID.fullmatch(ref) or HANDLE.fullmatch(ref):
        return ref
    raise ValidationError(CHANNEL_MESSAGE)


def count(n: Any, *, name: str = "n") -> int:
    """Return ``n`` if it is an integer from 1 to 50."""
    n = _int(n, name)
    if not 1 <= n <= MAX_COUNT:
        raise ValidationError(f"{name} must be between 1 and {MAX_COUNT}.")
    return n


def iso_date(value: Any, *, name: str = "date") -> date:
    """Parse a strict ``YYYY-MM-DD`` date."""
    message = f"{name} must be a date in YYYY-MM-DD format."
    if not isinstance(value, str) or not ISO_DATE.fullmatch(value):
        raise ValidationError(message)
    try:
        return date.fromisoformat(value)
    except ValueError:
        raise ValidationError(message) from None


def periods(values: Any) -> tuple[Period, ...]:
    """Validate up to two ``{"start", "end"}`` periods with ``start <= end``."""
    if values is None:
        return ()
    if isinstance(values, (str, bytes, Mapping)) or not isinstance(values, Sequence):
        raise ValidationError("periods must be a list of {start, end} objects.")
    if len(values) > MAX_PERIODS:
        raise ValidationError(f"Provide at most {MAX_PERIODS} periods.")
    result = []
    for value in values:
        if not isinstance(value, Mapping) or set(value) != {"start", "end"}:
            raise ValidationError("Each period needs exactly a start and an end date.")
        start = iso_date(value["start"], name="start")
        end = iso_date(value["end"], name="end")
        if start > end:
            raise ValidationError("A period's start must be on or before its end.")
        result.append(Period(start, end))
    return tuple(result)


def seed_video_ids(values: Any) -> tuple[str, ...]:
    """Validate optional seed videos (ADR-0012): 1 to 50 video refs, normalised, de-duplicated.

    ``None`` means no seeds. Each entry accepts the same forms as ``video_id``; the
    first occurrence of a duplicate keeps its position.
    """
    if values is None:
        return ()
    if isinstance(values, (str, bytes, Mapping)) or not isinstance(values, Sequence):
        raise ValidationError("seed_video_ids must be a list of video IDs or URLs.")
    if not 1 <= len(values) <= MAX_SEEDS:
        raise ValidationError(f"seed_video_ids must contain 1 to {MAX_SEEDS} videos.")
    return tuple(dict.fromkeys(video_id(value) for value in values))


_seed_video_ids = seed_video_ids  # playlist_constraints has a parameter of the same name


def proposal_id(value: Any) -> str:
    """Return a syntactically valid proposal ID (URL-safe base64, 22 to 64 characters)."""
    if not isinstance(value, str) or not PROPOSAL_ID.fullmatch(value):
        raise ValidationError("Use the proposal_id returned by propose_playlist.")
    return value


def _language(value: Any) -> str | None:
    if value is None:
        return None
    if not isinstance(value, str) or not LANGUAGE.fullmatch(value.strip().lower()):
        raise ValidationError("language must be a 2- or 3-letter ISO 639 code, such as 'en'.")
    return value.strip().lower()


def filters(max_duration_s: Any = None, language: Any = None) -> Filters:
    """Validate optional recommendation filters."""
    if max_duration_s is not None:
        max_duration_s = _int(max_duration_s, "max_duration_s")
        if max_duration_s < 1:
            raise ValidationError("max_duration_s must be at least 1 second.")
    return Filters(max_duration_s=max_duration_s, language=_language(language))


def playlist_constraints(
    topic: Any,
    total_duration_s: Any,
    max_video_s: Any,
    language: Any = None,
    allow_unknown_language: Any = False,
    privacy: Any = "private",
    seed_video_ids: Any = None,
) -> PlaylistConstraints:
    """Validate playlist proposal inputs and return ``PlaylistConstraints``."""
    if not isinstance(topic, str):
        raise ValidationError("topic must be text.")
    topic = topic.strip()
    if not MIN_TOPIC <= len(topic) <= MAX_TOPIC or CONTROL.search(topic):
        raise ValidationError(
            f"topic must be {MIN_TOPIC} to {MAX_TOPIC} characters without control characters."
        )
    total = _int(total_duration_s, "total_duration_s")
    if not MIN_TOTAL_S <= total <= MAX_TOTAL_S:
        raise ValidationError(
            f"total_duration_s must be between {MIN_TOTAL_S} and {MAX_TOTAL_S} seconds."
        )
    longest = _int(max_video_s, "max_video_s")
    if not MIN_VIDEO_S <= longest <= total:
        raise ValidationError(
            f"max_video_s must be at least {MIN_VIDEO_S} seconds and at most total_duration_s."
        )
    if type(allow_unknown_language) is not bool:
        raise ValidationError("allow_unknown_language must be true or false.")
    if privacy not in get_args(Privacy):
        raise ValidationError("privacy must be private, unlisted or public.")
    seeds = _seed_video_ids(seed_video_ids)
    return PlaylistConstraints(
        topic=topic,
        total_duration_s=total,
        max_video_s=longest,
        language=_language(language),
        allow_unknown_language=allow_unknown_language,
        privacy=privacy,
        seed_video_ids=seeds,
    )
