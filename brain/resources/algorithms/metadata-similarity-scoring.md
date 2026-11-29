---
title: Metadata-based similarity scoring for FR-01 and FR-02
created: 2026-11-29
source: "YT-MCP-SRS.pdf v1.0 (§2.5 CON-03; §4 intro; §4.1 FR-01.4, FR-01.6; §4.2 FR-02.3; §5.4 NFR-10 and Explainability; §6.3 Similarity method); Project_1_YouTube_MCP.pdf §2 Implementation Note; Wikipedia, Jaccard index, 'Weighted Jaccard similarity and distance' (accessed 2026-11-29), https://en.wikipedia.org/wiki/Jaccard_index"
requirements: [FR-01, FR-02, CON-03, NFR-10]
issues: [9, 10]
author: ChadDadChag
---

# Summary

YouTube Data API v3 has no related-videos or related-channels endpoint, so
FR-01 and FR-02 must compute similarity from metadata. SRS §6.3 sets the
method. Each text feature gets a weighted Jaccard score on normalised tokens,
and each categorical feature gets an exact-match score. The feature scores are
then combined using fixed weights. Any feature that is missing is left out, and
the remaining weights are renormalised. Results must be deterministic, sorted by
descending score, and each one needs a reason. No similarity threshold applies.

# Key findings

## Source-grounded findings

**Why metadata similarity**
- The API offers no related-videos, related-channels or watch-history
  endpoints, so similarity "is computed from metadata". Examples given are
  TF-IDF, cosine/Jaccard and weighted scoring (SRS §2.5, CON-03).
- The Project Statement says the same thing. It suggests "simple techniques"
  such as TF-IDF, cosine similarity over feature vectors, and basic weighted
  scoring (Project_1_YouTube_MCP.pdf §2, Implementation Note).

**Fixed method (SRS §6.3, "Similarity method (deterministic)")**
- Video weights: title 0.40, description 0.20, tags 0.20, category 0.10,
  channel 0.10. These sum to 1.00.
- Channel weights: title 0.20, description 0.35, keywords 0.25, topics 0.15,
  recent uploads 0.05. These sum to 1.00.
- Text uses "weighted Jaccard overlap on normalised tokens". Categorical
  fields use exact match.
- "missing features are omitted and weights renormalised."
- FR-01.4 requires an explainable metadata method that uses the §6.3 weights.
  FR-01.6 says a source video with no tags or description is still scored on
  its remaining fields. FR-02.3 says channel candidates come from provider
  search and are scored on channel features.

**Weighted Jaccard (Wikipedia, Jaccard index, 'Weighted Jaccard similarity
and distance' (accessed 2026-11-29))**
- For vectors x = (x_1, …, x_n) and y = (y_1, …, y_n) with all real
  x_i, y_i ≥ 0, the Jaccard similarity index is
  `J_W(x, y) = Σ_i min(x_i, y_i) / Σ_i max(x_i, y_i)`.
  The article also calls it Ruzicka similarity, marked "citation needed".
- The matching Jaccard distance (Soergel distance) is
  `d_JW(x, y) = 1 − J_W(x, y)`.
- The section generalises the index to non-negative measurable functions:
  the integral of min(f, g) divided by the integral of max(f, g). For
  measurable sets A and B, it states `J_μ(A, B) = J(χ_A, χ_B)`, where χ is
  the characteristic function of each set.
- Computing the index for two vectors "typically requires a single pass over
  the data", which is O(n) in the number of dimensions. For sparse vectors,
  iterating only over non-zero elements makes it O(k), where k is the number
  of non-zero attributes.
- The section's pseudocode loops over the union of keys, treating a missing
  key as 0. It adds `min` to an intersection sum and `max` to a union sum,
  then returns their ratio.
- MinHashing and locality-sensitive hashing are mentioned as ways to
  approximate the index at larger scale.

**Output rules (SRS §4 intro, §5.4)**
- Results for FR-01 to FR-04 are sorted by descending score, and each one has a
  reason. `n` defaults to 10, with a range of 1–50. No hard similarity
  threshold applies. Every request goes through the quota pre-check.
- NFR-10: similarity gives identical output for identical input.
- Explainability: each ranked result carries a short reason based on the
  metadata features that contributed to its score.

## Worked examples (illustrative, not from the sources)

*Weighted Jaccard on token counts.* Suppose source title tokens are
`{python: 2, tutorial: 1}` and candidate title tokens are
`{python: 1, tutorial: 1, beginner: 1}`.
- Σmin = 1 + 1 + 0 = 2
- Σmax = 2 + 1 + 1 = 4
- J_W = 0.50

This example uses counts as weights. The weighting scheme is still open; see
the open questions below.

*Renormalisation (FR-01.6).* Suppose the source video has no tags and no
description. The features left are title (0.40), category (0.10) and channel
(0.10), so the divisor is 0.40 + 0.10 + 0.10 = 0.60. Now suppose the title
J_W is 0.50, the category matches (1), and the channel differs (0):
`score = (0.40·0.50 + 0.10·1 + 0.10·0) / 0.60 = 0.30 / 0.60 = 0.50`.
Without renormalisation, the same video would score 0.30. That would penalise
it for metadata it does not have, not for being less similar.

# Relevance to YouTube MCP

- This is the core algorithm behind `find_similar_videos` (FR-01) and
  `find_similar_channels` (FR-02). The architecture plan also reuses
  `score_video` for FR-03 and FR-05, so the same rules apply wherever videos
  are ranked.
- TQ-01 (SRS §6.4) requires unit tests for similarity scoring. The examples
  above can serve as fixture-based test cases, including the
  no-tags/no-description case from FR-01.6.

# Decisions or implications

These points are interpretation, not source text.

- **Follow SRS §6.3, not the Project Statement's menu.** The Project Statement
  and CON-03 list TF-IDF and cosine as examples. SRS §6.3 fixes weighted
  Jaccard with fixed feature weights. The SRS is the requirements authority, so
  implement §6.3. Switching to TF-IDF or cosine scoring would need an approved
  SRS change.
- **Empty token sets.** The Wikipedia section does not discuss the case where
  both vectors are all zero. Its formula then has a zero denominator, and its
  pseudocode divides without a guard. The implementation needs an explicit
  rule for this case; see the open questions.
- **Feature typing.** For videos, the text features are title, description and
  tags. Category and channel are categorical and use exact match on category ID
  and channel ID. The SRS does not say whether channel "topics" and "recent
  uploads" count as text or categorical. Both choices need team agreement.
- **Score range.** Neither source states a range. It follows from the formula,
  though: each min is at most the matching max, so J_W is between 0 and 1
  whenever the denominator is non-zero. Exact match also gives 0 or 1, and the
  renormalised weights sum to 1. So the final score should be in [0, 1].
- **Reasons.** Each result's reason can name the features with the largest
  weighted contributions, for example "shared title terms: python, tutorial;
  same category". That satisfies the Explainability rule without extra API
  calls.
- **No threshold.** Low-scoring candidates are still returned, up to `n`. Do
  not filter them out by score.
- **Existing design alignment.** The architecture plan
  (`docs/architecture/Architecture_and_Interface_Plan.md`, "Determinism
  (NFR-10)") already proposes several rules, all still pending team review:
  - lowercase plus Unicode NFKC, splitting on non-alphanumerics
  - rounding scores to 4 decimal places
  - breaking ties by ascending ID

  This note does not change those proposals.

# Related notes
- [[brain/resources/youtube-api/api-methods]]: the provider methods that
  supply candidates and metadata
- [[brain/projects/youtube-mcp/overview]]: the FR-01/FR-02 and NFR-10 summary
- [[docs/architecture/Architecture_and_Interface_Plan]]: the
  `services/similarity.py` contract

# Open questions
- **Text normalisation.** The SRS says only "normalised tokens". The
  architecture plan proposes lowercase, NFKC, and splitting on
  non-alphanumerics. Should stop words be removed? Should stemming be applied?
  How should multilingual titles and hashtags be handled? Tags may be
  multi-word phrases: should they be kept whole or tokenised?
- **Token weighting.** The SRS does not say how the token weights (x_i, y_i
  in the formula) are set. Options are binary presence, raw counts, or TF-IDF over the candidate
  pool. TF-IDF depends on the candidate set, which raises a determinism
  concern: it is still deterministic for identical input, but the scores are
  less stable across calls.
- **Tie-breaking.** NFR-10 needs a stable order. The architecture plan rounds
  scores to 4 decimal places before sorting, then breaks ties by ascending ID;
  this is still pending team review.
- **Meaning of "missing".** Does "missing" refer to the source feature
  (FR-01.6), the candidate feature, or either one? What should happen when
  both token sets are empty, which makes the formula's denominator zero?
  Neither the SRS nor the Wikipedia section covers this case. What should happen when every
  feature is missing? For channels, FR-02.4 allows an "insufficient metadata"
  error.
- **Channel features.** Should topics and recent uploads be scored as text or
  as categorical features? See Decisions above.
