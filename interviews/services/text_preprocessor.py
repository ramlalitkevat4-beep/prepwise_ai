"""
NLP Text Preprocessing Service.

Handles text normalization, tokenization, stop-word removal, and stemming
using NLTK with a safe offline fallback so evaluation works reliably.
"""
import logging
import re

import nltk
from nltk.corpus import stopwords
from nltk.stem import PorterStemmer
from nltk.tokenize import word_tokenize

logger = logging.getLogger(__name__)

_STEMMER = PorterStemmer()

# Fallback English stopwords in case NLTK corpus data has not been downloaded yet
_FALLBACK_STOPWORDS = {
    "i", "me", "my", "myself", "we", "our", "ours", "ourselves", "you", "your",
    "yours", "yourself", "yourselves", "he", "him", "his", "himself", "she",
    "her", "hers", "herself", "it", "its", "itself", "they", "them", "their",
    "theirs", "themselves", "what", "which", "who", "whom", "this", "that",
    "these", "those", "am", "is", "are", "was", "were", "be", "been", "being",
    "have", "has", "had", "having", "do", "does", "did", "doing", "a", "an",
    "the", "and", "but", "if", "or", "because", "as", "until", "while", "of",
    "at", "by", "for", "with", "about", "against", "between", "into", "through",
    "during", "before", "after", "above", "below", "to", "from", "up", "down",
    "in", "out", "on", "off", "over", "under", "again", "further", "then",
    "once", "here", "there", "when", "where", "why", "how", "all", "any",
    "both", "each", "few", "more", "most", "other", "some", "such", "no", "nor",
    "not", "only", "own", "same", "so", "than", "too", "very", "s", "t", "can",
    "will", "just", "don", "should", "now", "also", "like", "use", "used",
    "using", "allows", "allow",
}


def get_stopwords():
    """Return English stopwords from NLTK, falling back to a curated set."""
    try:
        return set(stopwords.words("english"))
    except LookupError:
        try:
            nltk.download("stopwords", quiet=True)
            return set(stopwords.words("english"))
        except Exception:
            logger.warning("NLTK stopwords unavailable; using built-in stopword set.")
            return _FALLBACK_STOPWORDS


def clean_text(text: str) -> str:
    """Lowercase text, strip unnecessary punctuation, and normalize whitespace."""
    if not text or not isinstance(text, str):
        return ""
    lowered = text.lower()
    # Keep alphanumeric characters and spaces; replace punctuation/symbols with space
    cleaned = re.sub(r"[^a-z0-9\s]", " ", lowered)
    normalized = re.sub(r"\s+", " ", cleaned).strip()
    return normalized


def tokenize(text: str) -> list[str]:
    """Tokenize cleaned text using NLTK word_tokenize with regex fallback."""
    cleaned = clean_text(text)
    if not cleaned:
        return []
    try:
        return word_tokenize(cleaned)
    except LookupError:
        try:
            nltk.download("punkt", quiet=True)
            nltk.download("punkt_tab", quiet=True)
            return word_tokenize(cleaned)
        except Exception:
            return re.findall(r"[a-z0-9]+", cleaned)


def remove_stopwords(tokens: list[str]) -> list[str]:
    """Remove stopwords and single-character noise tokens."""
    stop_words = get_stopwords()
    return [t for t in tokens if t not in stop_words and len(t) > 1]


def stem_tokens(tokens: list[str]) -> list[str]:
    """Apply Porter stemming to normalize word variations."""
    return [_STEMMER.stem(token) for token in tokens]


def preprocess_text(text: str) -> dict:
    """
    Run the full preprocessing pipeline on input text.

    Returns a dictionary containing cleaned text, raw tokens,
    stopword-filtered tokens, and stemmed tokens.
    """
    cleaned = clean_text(text)
    tokens = tokenize(cleaned)
    filtered = remove_stopwords(tokens)
    stemmed = stem_tokens(filtered)
    return {
        "cleaned_text": cleaned,
        "tokens": tokens,
        "filtered_tokens": filtered,
        "stemmed_tokens": stemmed,
        "stemmed_text": " ".join(stemmed),
    }
