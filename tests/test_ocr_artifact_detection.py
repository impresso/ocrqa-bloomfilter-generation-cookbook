#!/usr/bin/env python3
"""
Test script demonstrating OCR artifact detection improvements.

Normalization v2 keeps OCR artifact characters and punctuation as separate,
lowercased tokens, so that artifacts show up as unknown words in OCR QA.
"""

from functools import partial

import pytest

from impresso_pipelines.ocrqa.ocrqa_pipeline import subtokens as _subtokens

# OCR artifact preservation is the behavior of normalization v2
subtokens = partial(_subtokens, version="2")


ARTIFACT_CASES = [
    ("hello~world", ["hello", "~", "world"]),  # tilde isolated
    ("test|||here", ["test", "|||", "here"]),  # consecutive pipes kept together
    ("foo|~|bar", ["foo", "|", "~", "|", "bar"]),  # different artifacts separated
    ("word§section", ["word", "§", "section"]),  # section symbol isolated
    ("price£100", ["price", "£", "000"]),  # pound sign isolated, digits to 0
    ("foo^bar", ["foo", "^", "bar"]),  # caret isolated
    ("under_score", ["under", "_", "score"]),  # underscore isolated
    ("test¦broken", ["test", "¦", "broken"]),  # broken bar isolated
]

PUNCTUATION_CASES = [
    ("Hello, World!", ["hello", ",", "world", "!"]),
    ("(test)", ["(", "test", ")"]),
    ('He said "hello"', ["he", "said", '"', "hello", '"']),
    ("price: $100", ["price", ":", "$", "000"]),
]


@pytest.mark.parametrize("text,expected", ARTIFACT_CASES)
def test_artifact_preservation(text, expected):
    """OCR artifacts become separate tokens."""
    assert subtokens(text) == expected


@pytest.mark.parametrize("text,expected", PUNCTUATION_CASES)
def test_punctuation_tokenization(text, expected):
    """v2 lowercases and keeps ordinary punctuation as separate tokens."""
    assert subtokens(text) == expected


def demonstrate_ocr_qa_benefit():
    """Demonstrate how this improves OCR quality assessment."""
    print("=" * 70)
    print("OCR Quality Assessment Benefit Demonstration")
    print("=" * 70)
    print()

    # Simulate a bloom filter check (simplified)
    # In reality, these artifact characters won't be in the lexicon
    lexicon = {"hello", "world", "test", "here", "word", "section", "price", "000"}

    ocr_text_with_errors = [
        "hello~world",  # Should flag ~
        "test|||here",  # Should flag |||
        "word§section",  # Should flag §
        "price£100",  # Should flag £
    ]

    print("Simulated OCR text with artifacts:\n")
    for text in ocr_text_with_errors:
        tokens = subtokens(text)
        unknown_tokens = [t for t in tokens if t not in lexicon]

        print(f"Text: {text!r}")
        print(f"  Tokens: {tokens}")
        print(f"  Unknown tokens (OCR errors): {unknown_tokens}")
        print()

    print("Benefits:")
    print("  • OCR artifacts are now detected as 'unknown words'")
    print("  • Provides clearer signal of OCR quality issues")
    print("  • Can be used to calculate error rates and identify problem areas")
    print("  • Helps prioritize documents for manual review or re-OCR")
    print()


if __name__ == "__main__":
    demonstrate_ocr_qa_benefit()
