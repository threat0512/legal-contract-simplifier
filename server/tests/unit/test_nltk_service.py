from __future__ import annotations

from app.service.nltk_service import NLTKService


def _make_clean_instance(monkeypatch):
    """Create a NLTKService instance but avoid doing heavy _setup_nltk work.

    We monkeypatch NLTKService._setup_nltk to a no-op so tests run offline.
    """
    # Reset singleton state
    NLTKService._instance = None
    NLTKService._initialized = False

    monkeypatch.setattr(NLTKService, "_setup_nltk", lambda self: None)
    return NLTKService.get_instance()


def test_clean_text_basic(monkeypatch):
    svc = _make_clean_instance(monkeypatch)
    messy = "  Hello\nWorld! \x00 This\tis\ta  test.  "
    cleaned = svc.clean_text(messy)
    assert "\n" not in cleaned
    assert "\t" not in cleaned
    assert cleaned.startswith("Hello World") or "Hello World" in cleaned


def test_tokenize_and_extract_metadata(monkeypatch):
    svc = _make_clean_instance(monkeypatch)
    text = "Hello world. This is a test! Is it working? Yes."

    # Ensure we use the fallback tokenizers by forcing module globals to None
    try:
        import app.service.nltk_service as nsmod

        monkeypatch.setattr(nsmod, "sent_tokenize", None)
        monkeypatch.setattr(nsmod, "word_tokenize", None)
    except Exception:
        # If module import fails for some reason, rely on instance methods
        pass

    sentences = svc.tokenize_sentences(text)
    assert len(sentences) >= 3

    metadata = svc.extract_sentences_with_metadata(text)
    assert all("text" in s and "word_count" in s for s in metadata)
    assert metadata[0]["position"] == 0


def test_filter_and_stats(monkeypatch):
    svc = _make_clean_instance(monkeypatch)
    sentences = [
        {"text": "One two three", "word_count": 3},
        {"text": "Short", "word_count": 1},
        {"text": "A longer sentence with many words here", "word_count": 7},
    ]

    filtered = svc.filter_sentences_by_length(sentences, min_words=2, max_words=6)
    assert all(2 <= s["word_count"] <= 6 for s in filtered)

    stats = svc.get_text_statistics("One two three. Another sentence.")
    assert stats["sentence_count"] >= 2
    assert stats["word_count"] >= stats["sentence_count"]
