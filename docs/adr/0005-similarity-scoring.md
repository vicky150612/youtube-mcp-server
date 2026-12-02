# ADR-0005: Weighted Jaccard similarity with fixed feature weights

- **Status:** Proposed (records the method merged in PR #42 and #43; resolves OD-07; needs team acceptance)
- **Date:** 2026-12-02 (drafted with the `brain-query` skill)
- **Deciders:** to be confirmed in review
- **Requirements:** FR-01, FR-02, FR-03, FR-05, NFR-10, OD-07, AC-01.3, AC-01.6
- **Issues/PRs:** #9, #10, #11; PR #42, #43, #44

## Context

The API has no related-videos or related-channels endpoint, so similarity is
computed locally from metadata with simple techniques
([[brain/resources/algorithms/metadata-similarity-scoring]]). The fields
available, and which may be missing or hidden, are mapped in
[[brain/resources/youtube-api/similarity-metadata-fields]]. Results must be
explainable (a reason per item) and deterministic (NFR-10), and a missing field
such as tags must degrade gracefully (AC-01.3).

## Options considered

1. **TF-IDF with cosine similarity.** Standard, but the IDF depends on the
   candidate set, so scores change with every search and are harder to
   explain.
2. **Weighted Jaccard per feature with fixed weights, renormalised over the
   features present.** Each feature score lies in [0, 1], gives a simple
   reason ("shared title words") and depends only on the two items compared.
3. **Embeddings.** Need a model or an external API. That adds a dependency
   and non-determinism, which goes beyond the brief's "simple techniques".

## Decision

Option 2, as the SRS v1.0 section 6.3 method, implemented once in
`services/similarity.py` and reused by FR-03 and FR-05.

| Videos | Weight | Channels | Weight |
| --- | --- | --- | --- |
| title | 0.40 | title | 0.20 |
| description | 0.20 | description | 0.35 |
| tags | 0.20 | keywords | 0.25 |
| category (exact) | 0.10 | topics | 0.15 |
| channel (exact) | 0.10 | recent uploads | 0.05 |

Text features use weighted Jaccard over token counts. Tokens are
NFKC-normalised, lowercased, split on non-alphanumerics, and stopwords are
removed. A feature missing on either side is omitted and the remaining weights
are renormalised. Scores are rounded to 4 decimals and sorted by score
descending, then by ID ascending. The reason lists the strongest shared
features.

## Consequences

- Scores are deterministic and comparable across runs. Unit tests pin them to
  hand-computed values.
- A video with no tags still gets a score from its other fields.
- Synonyms and cross-language matches are missed. That is acceptable for
  metadata-only similarity and is documented as a limitation.

## Sources

- [[brain/resources/algorithms/metadata-similarity-scoring]]
- [[brain/resources/youtube-api/similarity-metadata-fields]]
- [[brain/projects/youtube-mcp/similarity-research-ai-session]]
