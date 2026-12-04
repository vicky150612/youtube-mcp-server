"""Rank Second Brain notes for a question, for the brain-query skill (SK-03).

Scores each note by query terms in its title (x3), exact requirement IDs in
its frontmatter (x5) and BM25-normalised term matches in its body, then prints
the best notes with the line numbers of matching lines so answers can cite them.

Usage: python scripts/brain_search.py "question text" [--top N] [--root DIR]
"""
import argparse
import math
import re
import sys
from collections import Counter
from pathlib import Path

import yaml

REQ_ID = re.compile(r"\b(?:FR|NFR|SK|TQ|SB|SE|AIP|OD|CON|BR)-\d+(?:\.\d+)?\b", re.IGNORECASE)
WORD = re.compile(r"[a-z0-9][a-z0-9-]{2,}")
STOP = {"the", "and", "for", "with", "what", "which", "how", "does", "why", "when", "are",
        "our", "that", "this", "from", "into", "should", "can", "use", "used", "about", "who"}
SKIP = {"note-template.md"}


def split_note(text):
    match = re.match(r"---\r?\n(.*?)\r?\n---(?:\r?\n|$)", text, re.DOTALL)
    if not match:
        return {}, text
    data = yaml.safe_load(match[1])
    return (data if isinstance(data, dict) else {}), text[match.end():]


def terms(query):
    return [w for w in WORD.findall(query.lower()) if w not in STOP]


def search(query, root=".", top=5):
    root = Path(root)
    # Repeating a word in the question should not multiply its importance.
    words = list(dict.fromkeys(terms(query)))
    ids = {m.upper() for m in REQ_ID.findall(query)}
    notes = []
    document_frequency = {word: 0 for word in words}

    for path in sorted((root / "brain").rglob("*.md")):
        if path.name in SKIP:
            continue
        text = path.read_text(encoding="utf-8-sig")
        data, body = split_note(text)
        lowered = body.lower()
        body_terms = Counter(WORD.findall(lowered))
        word_count = max(1, sum(body_terms.values()))
        frequencies = {word: body_terms[word] for word in words}
        for word, frequency in frequencies.items():
            if frequency:
                document_frequency[word] += 1
        notes.append((path, text, data, body, frequencies, word_count))

    document_count = len(notes)
    average_length = (
        sum(note[5] for note in notes) / document_count if document_count else 1.0
    )
    results = []
    for path, text, data, body, frequencies, word_count in notes:
        title = str(data.get("title") or path.stem)
        reqs = {str(r).upper() for r in (data.get("requirements") or [])}
        score = 3 * sum(w in title.lower() for w in words) + 5 * len(ids & reqs)

        # BM25 rewards coverage of the question, saturates repeated matches,
        # and normalises for note length so long notes do not win by volume.
        k1 = 1.2
        b = 1.0
        length_factor = 1 - b + b * word_count / average_length
        for word, frequency in frequencies.items():
            if not frequency:
                continue
            frequency_weight = math.log(
                1 + (document_count - document_frequency[word] + 0.5)
                / (document_frequency[word] + 0.5)
            )
            score += frequency_weight * frequency * (k1 + 1) / (
                frequency + k1 * length_factor
            )
        score += sum(math.log1p(body.upper().count(i)) for i in ids)
        if score <= 0:
            continue
        offset = text[: len(text) - len(body)].count("\n")
        lines = [(offset + n, line.strip()) for n, line in enumerate(body.splitlines(), 1)
                 if line.strip() and (any(w in line.lower() for w in words)
                                      or any(i in line.upper() for i in ids))]
        results.append({"path": path.relative_to(root).as_posix(), "title": title,
                        "score": round(score, 2), "lines": lines[:3]})
    results.sort(key=lambda r: (-r["score"], r["path"]))
    return results[:top]


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("query")
    parser.add_argument("--top", type=int, default=5)
    parser.add_argument("--root", default=".")
    args = parser.parse_args(argv)
    results = search(args.query, args.root, args.top)
    if not results:
        print("No matching notes. The vault does not answer this question.")
        return 1
    for r in results:
        link = r["path"].removesuffix(".md")
        print(f"{r['score']:>6}  [[{link}]]  {r['title']}")
        for number, line in r["lines"]:
            print(f"        L{number}: {line[:110]}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
