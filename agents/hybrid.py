"""Fit a small latent semantic index to policy sentences only."""

import re
from functools import lru_cache

import numpy as np

STOP = set(
    [
        "a",
        "an",
        "the",
        "is",
        "what",
        "who",
        "how",
        "when",
        "which",
        "to",
        "and",
        "should",
        "does",
        "are",
        "i",
        "of",
        "for",
        "policy",
        "synthetic",
        "this",
    ]
)


def terms(text):
    return set(re.findall(r"[a-z0-9]+", text.lower().replace(",", ""))) - STOP


@lru_cache(maxsize=1)
def index(documents):
    sentences = [
        terms(line) for doc in documents for line in re.split(r"\n|[.?!]", doc) if line.strip()
    ]
    vocab = sorted(set.union(*sentences))
    matrix = np.array([[word in row for word in vocab] for row in sentences], dtype=float)
    idf = np.log((1 + len(sentences)) / (1 + matrix.sum(axis=0))) + 1
    _, _, basis = np.linalg.svd(matrix * idf, full_matrices=False)
    projection = idf[:, None] * basis[:8].T
    vectors = np.array([[w in terms(doc) for w in vocab] for doc in documents]) @ projection
    return (
        vocab,
        projection,
        vectors / np.maximum(np.linalg.norm(vectors, axis=1, keepdims=True), 1e-12),
    )


def search(directory, query):
    paths = sorted(directory.glob("*.md"))
    if not paths:
        return []
    docs = tuple(p.read_text(encoding="utf-8") for p in paths)
    vocab, projection, vectors = index(docs)
    words = terms(query)
    vector = np.array([w in words for w in vocab]) @ projection
    similarity = vectors @ vector / max(np.linalg.norm(vector), 1e-12)
    overlap = [len(words & terms(doc)) for doc in docs]
    # Require some direct evidence. Fuse the ranks, preserving ties.
    hits = []
    for i, count in enumerate(overlap):
        if count:
            score = sum(
                1 / (10 + sum(v > scores[i] for v in scores)) for scores in (overlap, similarity)
            )
            hits.append(
                {
                    "source": paths[i].name,
                    "score": round(float(score), 6),
                    "excerpt": " ".join(docs[i].split())[:500],
                }
            )
    return sorted(hits, key=lambda hit: hit["score"], reverse=True)[:3]
