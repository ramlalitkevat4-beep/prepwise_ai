"""
Keyword Extraction Service.

Extracts meaningful domain keywords from reference answers and expected
concepts using preprocessed token frequencies and concept normalization.
"""
from collections import Counter

from .text_preprocessor import preprocess_text


def extract_keywords(text: str, max_keywords: int = 12) -> list[str]:
    """
    Extract top content keywords from text after stopword removal.
    Preserves informative multi-character terms ranked by frequency and length.
    """
    if not text or not text.strip():
        return []

    processed = preprocess_text(text)
    filtered = processed["filtered_tokens"]
    if not filtered:
        return []

    counts = Counter(filtered)
    # Sort by frequency descending, then longer tokens first, then alphabetically
    ranked = sorted(
        counts.items(),
        key=lambda item: (-item[1], -len(item[0]), item[0]),
    )
    return [word for word, _ in ranked[:max_keywords]]


def extract_reference_keywords(
    reference_answer: str,
    expected_concepts: list[str] | None = None,
    max_keywords: int = 15,
) -> list[str]:
    """
    Combine keywords from expected concepts and reference answer into
    a deduplicated list of target keywords.
    """
    combined_parts = []
    if expected_concepts:
        combined_parts.extend(str(c) for c in expected_concepts if c)
    if reference_answer:
        combined_parts.append(reference_answer)

    combined_text = " ".join(combined_parts)
    return extract_keywords(combined_text, max_keywords=max_keywords)
