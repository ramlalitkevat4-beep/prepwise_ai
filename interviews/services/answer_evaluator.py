"""
NLP & ML Answer Evaluation Engine.

Evaluates a candidate's text answer against expected concepts and a reference
answer using an explainable weighted formula:
  - 40% Concept Coverage (phrase and stem matching against expected concepts)
  - 30% Textual Similarity (TF-IDF Vectorizer + Cosine Similarity)
  - 20% Answer Completeness (non-redundant domain depth & structure)
  - 10% Relevant Keyword Coverage (extracted domain keyword overlap)

Note: Automated TF-IDF cosine similarity measures textual similarity rather than
complete semantic understanding and should be treated as practice guidance.
"""
import logging
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

from .keyword_extractor import extract_reference_keywords
from .text_preprocessor import preprocess_text

logger = logging.getLogger(__name__)

WEIGHT_CONCEPT = 0.40
WEIGHT_SIMILARITY = 0.30
WEIGHT_COMPLETENESS = 0.20
WEIGHT_KEYWORD = 0.10


def compute_tfidf_cosine_similarity(reference_text: str, user_text: str) -> float:
    """
    Compute TF-IDF cosine similarity (0 to 100) between preprocessed reference
    and user answer texts.
    """
    ref_proc = preprocess_text(reference_text)
    user_proc = preprocess_text(user_text)

    if not ref_proc["stemmed_text"] or not user_proc["stemmed_text"]:
        return 0.0

    try:
        vectorizer = TfidfVectorizer(ngram_range=(1, 2), min_df=1)
        tfidf_matrix = vectorizer.fit_transform(
            [ref_proc["stemmed_text"], user_proc["stemmed_text"]]
        )
        similarity = float(cosine_similarity(tfidf_matrix[0:1], tfidf_matrix[1:2])[0][0])
        return round(max(0.0, min(1.0, similarity)) * 100.0, 2)
    except ValueError:
        return 0.0


def evaluate_concept_coverage(
    expected_concepts: list[str],
    user_cleaned: str,
    user_stems: set[str],
) -> tuple[float, list[str], list[str]]:
    """
    Compare expected concepts against the user's answer using both exact phrase
    matching and stem overlap so morphological variants are recognized.
    """
    if not expected_concepts:
        return 100.0, [], []

    matched = []
    missing = []

    for concept in expected_concepts:
        concept_str = str(concept).strip()
        if not concept_str:
            continue

        concept_proc = preprocess_text(concept_str)
        concept_cleaned = concept_proc["cleaned_text"]
        concept_stems = set(concept_proc["stemmed_tokens"])

        # Fallback if all words in a concept were stopwords
        if not concept_stems and concept_proc["tokens"]:
            concept_stems = set(concept_proc["tokens"])

        is_matched = False
        if concept_cleaned and concept_cleaned in user_cleaned:
            is_matched = True
        elif concept_stems:
            overlap = len(concept_stems & user_stems)
            ratio = overlap / len(concept_stems)
            # 1-word concept needs exact stem; multi-word concept matches at >= 60% stems
            if len(concept_stems) == 1 and overlap == 1:
                is_matched = True
            elif len(concept_stems) >= 2 and ratio >= 0.6:
                is_matched = True

        if is_matched:
            matched.append(concept_str)
        else:
            missing.append(concept_str)

    total = len(matched) + len(missing)
    coverage = (len(matched) / total * 100.0) if total > 0 else 0.0
    return round(coverage, 2), matched, missing


def evaluate_completeness(
    user_filtered_tokens: list[str],
    expected_concepts: list[str],
    reference_answer: str,
    concept_coverage_pct: float,
) -> float:
    """
    Assess answer completeness without rewarding repetitive filler text.
    Combines unique domain vocabulary density with concept breadth.
    """
    unique_tokens = set(user_filtered_tokens)
    if not unique_tokens:
        return 0.0

    ref_proc = preprocess_text(reference_answer)
    ref_unique_count = max(len(set(ref_proc["filtered_tokens"])), len(expected_concepts) * 2, 8)
    # Cap target unique token count so concise well-explained answers score well
    target_unique = min(max(ref_unique_count, 8), 28)

    # Diversity ratio penalizes pure word repetition
    total_tokens = len(user_filtered_tokens)
    diversity_ratio = len(unique_tokens) / total_tokens if total_tokens else 0.0

    breadth_score = min(1.0, len(unique_tokens) / target_unique) * 100.0
    # Blend conceptual breadth with vocabulary diversity and concept coverage
    completeness = (0.55 * breadth_score) + (0.30 * concept_coverage_pct) + (0.15 * diversity_ratio * 100.0)
    return round(max(0.0, min(100.0, completeness)), 2)


def evaluate_keyword_coverage(
    reference_keywords: list[str],
    user_stems: set[str],
    user_filtered_set: set[str],
) -> float:
    """Measure proportion of extracted reference keywords found in the answer."""
    if not reference_keywords:
        return 100.0

    matched_count = 0
    for kw in reference_keywords:
        kw_proc = preprocess_text(kw)
        kw_stems = set(kw_proc["stemmed_tokens"])
        if (kw in user_filtered_set) or (kw_stems and kw_stems.issubset(user_stems)):
            matched_count += 1

    return round((matched_count / len(reference_keywords)) * 100.0, 2)


def _build_feedback(
    score: float,
    matched_concepts: list[str],
    missing_concepts: list[str],
    similarity_score: float,
    category: str,
) -> tuple[str, str]:
    """Generate clear, constructive strengths and improvement suggestions."""
    strengths_parts = []
    feedback_parts = []

    if matched_concepts:
        strengths_parts.append(
            f"Covered {len(matched_concepts)} key concept(s): {', '.join(matched_concepts)}."
        )
    if similarity_score >= 45:
        strengths_parts.append(
            "Your explanation aligns well with core reference terminology."
        )
    if score >= 75:
        strengths_parts.append("Strong, well-structured response overall.")

    if not strengths_parts:
        strengths_parts.append(
            "Attempted the question; adding specific technical terms and structure will strengthen your response."
        )

    if missing_concepts:
        feedback_parts.append(
            f"Include missing key concept(s): {', '.join(missing_concepts)}."
        )
    else:
        feedback_parts.append(
            "All listed core concepts were addressed. Consider adding a concise real-world example to stand out."
        )

    if similarity_score < 30:
        feedback_parts.append(
            "Use more precise domain phrasing and clarify definitions step by step."
        )

    if category == "Behavioral":
        feedback_parts.append(
            "For behavioral questions, structure your response clearly using Situation, Task, Action, and Result (STAR)."
        )

    return " ".join(strengths_parts), " ".join(feedback_parts)


def evaluate_answer(
    user_answer: str,
    reference_answer: str,
    expected_concepts: list[str] | None = None,
    category: str = "",
) -> dict:
    """
    Evaluate a user's interview answer and return transparent scoring metrics.

    Returns dict with:
      score, similarity_score, concept_coverage, completeness_score,
      keyword_coverage, matched_concepts, missing_concepts, strengths, feedback
    """
    concepts = [str(c).strip() for c in (expected_concepts or []) if str(c).strip()]
    cleaned_input = (user_answer or "").strip()

    if not cleaned_input:
        return {
            "score": 0.0,
            "similarity_score": 0.0,
            "concept_coverage": 0.0,
            "completeness_score": 0.0,
            "keyword_coverage": 0.0,
            "matched_concepts": [],
            "missing_concepts": concepts,
            "strengths": "No answer was submitted for this question.",
            "feedback": (
                "Write a structured response covering the expected concepts"
                + (f": {', '.join(concepts)}." if concepts else ".")
            ),
        }

    user_proc = preprocess_text(cleaned_input)
    if not user_proc["filtered_tokens"]:
        return {
            "score": 0.0,
            "similarity_score": 0.0,
            "concept_coverage": 0.0,
            "completeness_score": 0.0,
            "keyword_coverage": 0.0,
            "matched_concepts": [],
            "missing_concepts": concepts,
            "strengths": "Your response did not contain meaningful domain keywords.",
            "feedback": (
                "Provide a detailed explanation instead of filler words"
                + (f", focusing on: {', '.join(concepts)}." if concepts else ".")
            ),
        }

    effective_reference = reference_answer.strip() if reference_answer else " ".join(concepts)
    similarity_score = compute_tfidf_cosine_similarity(effective_reference, cleaned_input)

    user_stems = set(user_proc["stemmed_tokens"])
    user_filtered_set = set(user_proc["filtered_tokens"])

    concept_coverage, matched_concepts, missing_concepts = evaluate_concept_coverage(
        concepts,
        user_proc["cleaned_text"],
        user_stems,
    )

    completeness_score = evaluate_completeness(
        user_proc["filtered_tokens"],
        concepts,
        effective_reference,
        concept_coverage,
    )

    ref_keywords = extract_reference_keywords(effective_reference, concepts)
    keyword_coverage = evaluate_keyword_coverage(
        ref_keywords,
        user_stems,
        user_filtered_set,
    )

    weighted_score = (
        WEIGHT_CONCEPT * concept_coverage
        + WEIGHT_SIMILARITY * similarity_score
        + WEIGHT_COMPLETENESS * completeness_score
        + WEIGHT_KEYWORD * keyword_coverage
    )

    # Guard against empty concept match inflating score purely through length
    if concepts and not matched_concepts and similarity_score < 20:
        weighted_score = min(weighted_score, 30.0)

    final_score = round(max(0.0, min(100.0, weighted_score)), 1)

    strengths, feedback = _build_feedback(
        final_score,
        matched_concepts,
        missing_concepts,
        similarity_score,
        category,
    )

    return {
        "score": final_score,
        "similarity_score": round(similarity_score, 1),
        "concept_coverage": round(concept_coverage, 1),
        "completeness_score": round(completeness_score, 1),
        "keyword_coverage": round(keyword_coverage, 1),
        "matched_concepts": matched_concepts,
        "missing_concepts": missing_concepts,
        "strengths": strengths,
        "feedback": feedback,
    }
