"""Explainable metadata similarity (FR-01, FR-02) and the shared scoring functions.

The module-level functions are the project's only scoring implementation;
FR-03 and FR-05 import ``score_video`` directly. Method (SRS 6.3):

- Text features use weighted Jaccard overlap (sum of min / sum of max token
  counts) on normalised tokens: Unicode NFKC, lowercase, split on
  non-alphanumerics. No locale or dictionary dependence.
- Categorical features (category, channel) use exact match.
- A feature missing on either side is omitted and the remaining weights are
  renormalised, so a video without tags or description is still scored.
- Scores are rounded to 4 decimal places; ranking is score descending, then
  ID ascending (NFR-10).

Metadata text is untrusted. Reasons quote only normalised alphanumeric tokens,
and nothing in metadata can change what the service does.
"""

import re
import unicodedata
from collections import Counter
from collections.abc import Iterable
from dataclasses import replace
from functools import lru_cache
from urllib.parse import unquote, urlsplit

from youtube_mcp.errors import InsufficientDataError, NotFoundError, UnavailableError
from youtube_mcp.models import Channel, QuotaCost, ScoredChannel, ScoredVideo, Video

__all__ = [
    "CHANNEL_WEIGHTS",
    "VIDEO_WEIGHTS",
    "SimilarityService",
    "build_query",
    "keywords",
    "rank",
    "score_channel",
    "score_video",
    "search_candidates",
    "tokens",
    "tokens_of",
    "total_cost",
    "weighted_jaccard",
]

VIDEO_WEIGHTS = {"title": 0.40, "description": 0.20, "tags": 0.20, "category": 0.10, "channel": 0.10}
CHANNEL_WEIGHTS = {
    "title": 0.20, "description": 0.35, "keywords": 0.25, "topics": 0.15, "recent_uploads": 0.05,
}
PHRASES = {
    "title": "shared title words", "description": "shared description words",
    "tags": "shared tag words", "keywords": "shared keywords", "topics": "shared topics",
    "recent_uploads": "shared words in recent uploads",
}

SEARCH_RESULTS = 50  # per search page (API maximum)
MAX_CANDIDATES = 100  # at most 2 search pages x 50 results
CANDIDATE_BATCHES = MAX_CANDIDATES // 50  # videos.list / channels.list batches of 50
RECENT_UPLOADS = 10
RECENT_UPLOADS_COST = 3  # channels.list + playlistItems.list + videos.list per channel
MAX_QUERY_TERMS = 6
MAX_QUERY_CHARS = 100

_TOKEN = re.compile(r"[^\W_]+")
# Fixed list used only to choose search keywords, never for scoring.
_STOPWORDS = frozenset(
    "a an and are as at be by for from how in into is it of on or our the this to vs what "
    "when why with you your".split()
)


@lru_cache(maxsize=8192)
def _normalised(text: str) -> tuple[str, ...]:
    return tuple(_TOKEN.findall(unicodedata.normalize("NFKC", text).lower()))


def tokens(text: str | None) -> list[str]:
    """Normalise ``text`` to tokens: NFKC, lowercase, split on non-alphanumerics."""
    return list(_normalised(text)) if text else []


def tokens_of(values: Iterable[str | None]) -> list[str]:
    return [token for value in values if value for token in _normalised(value)]


def weighted_jaccard(a: Counter, b: Counter) -> float:
    """Sum of minimum counts divided by sum of maximum counts (0 when both empty)."""
    keys = a.keys() | b.keys()
    top = sum(max(a[k], b[k]) for k in keys)
    return sum(min(a[k], b[k]) for k in keys) / top if top else 0.0


def keywords(values: Iterable[str], limit: int) -> list[str]:
    """Most frequent informative tokens, ties broken by first appearance."""
    counts, first = Counter(), {}
    for index, token in enumerate(values):
        if len(token) < 3 or token.isdigit() or token in _STOPWORDS:
            continue
        counts[token] += 1
        first.setdefault(token, index)
    return sorted(counts, key=lambda t: (-counts[t], first[t]))[:limit]


def _text_feature(source: list[str], candidate: list[str]):
    if not source or not candidate:
        return None
    a, b = Counter(source), Counter(candidate)
    shared = sorted(a.keys() & b.keys(), key=lambda t: (-min(a[t], b[t]), t))
    return weighted_jaccard(a, b), shared[:3]


def _exact_feature(source, candidate):
    if source is None or candidate is None:
        return None
    return (1.0 if source == candidate else 0.0), []


def _combine(features: dict, weights: dict[str, float], exact_reasons: dict[str, str]):
    present = {name: value for name, value in features.items() if value is not None}
    total = sum(weights[name] for name in present)
    if not total:
        return 0.0, "No comparable metadata."
    score = round(sum(weights[n] * present[n][0] for n in present) / total, 4)
    contributing = sorted(
        (name for name in present if present[name][0] > 0),
        key=lambda n: (-weights[n] * present[n][0], n),
    )
    parts = []
    for name in contributing:
        if name in exact_reasons:
            parts.append(exact_reasons[name])
        else:
            parts.append(f"{PHRASES[name]}: {', '.join(present[name][1])}")
    if not parts:
        return score, "No overlapping metadata."
    reason = "; ".join(parts[:3])
    return score, reason[0].upper() + reason[1:] + "."


def score_video(source: Video, candidate: Video) -> tuple[float, str]:
    """Score ``candidate`` against ``source`` with the SRS 6.3 video weights."""
    features = {
        "title": _text_feature(tokens(source.title), tokens(candidate.title)),
        "description": _text_feature(tokens(source.description), tokens(candidate.description)),
        "tags": _text_feature(tokens_of(source.tags), tokens_of(candidate.tags)),
        "category": _exact_feature(source.category_id, candidate.category_id),
        "channel": _exact_feature(source.channel_id or None, candidate.channel_id or None),
    }
    return _combine(features, VIDEO_WEIGHTS, {"category": "same category", "channel": "same channel"})


def _topic_tokens(topics: Iterable[str]) -> list[str]:
    names = []
    for topic in topics:
        segment = urlsplit(topic).path.rsplit("/", 1)[-1] if "://" in topic else topic
        names.append(unquote(segment).replace("_", " "))
    return tokens_of(names)


def _upload_tokens(channel: Channel) -> list[str]:
    return tokens_of(text for video in channel.recent_uploads for text in (video.title, *video.tags))


def _channel_profile(channel: Channel) -> dict[str, list[str]]:
    return {
        "title": tokens(channel.title),
        "description": tokens(channel.description),
        "keywords": tokens_of(channel.keywords),
        "topics": _topic_tokens(channel.topics),
        "recent_uploads": _upload_tokens(channel),
    }


def score_channel(source: Channel, candidate: Channel) -> tuple[float, str]:
    """Score ``candidate`` against ``source`` with the SRS 6.3 channel weights."""
    a, b = _channel_profile(source), _channel_profile(candidate)
    features = {name: _text_feature(a[name], b[name]) for name in CHANNEL_WEIGHTS}
    return _combine(features, CHANNEL_WEIGHTS, {})


def rank(items, key_id):
    """Sort scored items by score descending, then ID ascending (NFR-10)."""
    return sorted(items, key=lambda item: (-item.score, key_id(item)))


def total_cost(quota, ops: dict[str, int]) -> QuotaCost:
    """Sum ``quota.cost_of`` over ``{operation: calls}``; unknown operations fail closed."""
    costs = [quota.cost_of(op, calls=calls) for op, calls in ops.items() if calls]
    return QuotaCost(
        general=sum(c.general for c in costs),
        search=sum(c.search for c in costs),
        videos_insert=sum(c.videos_insert for c in costs),
    )


def build_query(terms: list[str]) -> str:
    return " ".join(terms[:MAX_QUERY_TERMS])[:MAX_QUERY_CHARS].strip()


def search_candidates(search, queries: list[str], exclude: set[str]) -> list[str]:
    """Run up to two search pages in total and return unique candidate IDs in order."""
    queries = list(dict.fromkeys(q for q in queries if q))[:2]
    found = []
    for query in queries:
        if len(queries) == 1:
            found += search(query, pages=2)
        else:
            found += search(query, pages=1)
    return [key for key in dict.fromkeys(found) if key not in exclude][:MAX_CANDIDATES]


class SimilarityService:
    """FR-01 similar videos and FR-02 similar channels over a ``YouTubeProvider``."""

    def __init__(self, provider, quota):
        self.provider = provider
        self.quota = quota

    # FR-01

    def similar_videos(self, video_id: str, n: int = 10) -> list[ScoredVideo]:
        """Rank videos similar to ``video_id`` (an already-validated 11-character ID)."""
        with self.quota.tool_scope():
            self.quota.check(total_cost(self.quota, {
                "videos.list": 1 + CANDIDATE_BATCHES, "search.list": 2,
            }))
            found = self.provider.get_videos([video_id])
            source = next((v for v in found if v.video_id == video_id), None)
            if source is None or not source.available:
                raise UnavailableError("The source video is private, deleted, or unavailable.")
            title_terms = keywords(tokens(source.title), 4)
            tag_terms = keywords(tokens_of(source.tags), 2)
            queries = [build_query(title_terms + tag_terms)]
            if source.channel_title:
                queries.append(build_query(tokens(source.channel_title) + title_terms[:2]))
            ids = search_candidates(
                lambda q, pages: self.provider.search_videos(
                    q, max_results=SEARCH_RESULTS, pages=pages),
                queries, {video_id},
            )
            candidates = self.provider.get_videos(ids) if ids else []
        scored = {}
        for video in candidates:
            if video.video_id == video_id or not video.available or video.video_id in scored:
                continue
            score, reason = score_video(source, video)
            scored[video.video_id] = ScoredVideo(video, score, reason)
        results, seen = [], {(tuple(tokens(source.title)), source.channel_id)}
        for item in rank(scored.values(), lambda s: s.video.video_id):
            duplicate = (tuple(tokens(item.video.title)), item.video.channel_id)
            if duplicate in seen:  # same title re-uploaded on the same channel
                continue
            seen.add(duplicate)
            results.append(item)
        return results[:n]

    # FR-02

    def similar_channels(self, channel_ref: str, n: int = 10) -> list[ScoredChannel]:
        """Rank channels similar to ``channel_ref`` (a validated UC ID or ``@handle``)."""
        is_handle = channel_ref.startswith("@")
        with self.quota.tool_scope():
            self.quota.check(total_cost(self.quota, {
                "channels.list": (1 if is_handle else 0) + 1 + RECENT_UPLOADS_COST
                + CANDIDATE_BATCHES + RECENT_UPLOADS_COST * n,
                "search.list": 2,
            }))
            channel_id = self.provider.resolve_channel(channel_ref) if is_handle else channel_ref
            found = self.provider.get_channels([channel_id])
            source = next((c for c in found if c.channel_id == channel_id), None)
            if source is None:
                raise NotFoundError("The channel could not be found.")
            source = replace(source, recent_uploads=tuple(
                self.provider.get_recent_uploads(channel_id, RECENT_UPLOADS)))
            profile = _channel_profile(source)
            if not any(profile[name] for name in CHANNEL_WEIGHTS if name != "title"):
                raise InsufficientDataError(
                    "The channel has too little public metadata to compare.",
                    "Try a channel with a description, keywords, topics or uploads.",
                )
            topic_terms = keywords(profile["keywords"] + profile["topics"] + profile["description"], 4)
            queries = [build_query(profile["title"]), build_query(topic_terms)]
            ids = search_candidates(
                lambda q, pages: self.provider.search_channels(q, max_results=SEARCH_RESULTS),
                queries, {channel_id},
            )
            candidates = [c for c in (self.provider.get_channels(ids) if ids else [])
                          if c.channel_id != channel_id]
            unique = list({c.channel_id: c for c in candidates}.values())
            # Fetch recent uploads only for the top n (weight 0.05) to bound quota.
            preliminary = rank([ScoredChannel(c, *score_channel(source, c)) for c in unique],
                               lambda s: s.channel.channel_id)[:n]
            enriched = []
            for item in preliminary:
                try:
                    uploads = tuple(self.provider.get_recent_uploads(
                        item.channel.channel_id, RECENT_UPLOADS))
                except NotFoundError:
                    uploads = ()
                enriched.append(replace(item.channel, recent_uploads=uploads))
        return rank([ScoredChannel(c, *score_channel(source, c)) for c in enriched],
                    lambda s: s.channel.channel_id)
