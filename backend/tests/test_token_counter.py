from backend.app.pricing.token_counter import count_tokens, estimate_output_tokens


def test_zero_for_empty():
    assert count_tokens("") == 0


def test_count_short_text_nonzero():
    assert count_tokens("Hello world") > 0


def test_fallback_consistent_with_chars():
    text = "a" * 400
    n = count_tokens(text)
    # tiktoken gives ~100, fallback gives ~101 -- both within ±15% of 100
    assert 75 <= n <= 130


def test_estimate_output_default():
    assert estimate_output_tokens(None) == 400
    assert estimate_output_tokens(0) == 400


def test_estimate_output_from_words():
    assert estimate_output_tokens(100) == int(100 * 1.3)
