#!/usr/bin/env python3
"""
Test script demonstrating OCR artifact detection improvements.

This script shows how the updated normalization approach preserves OCR artifact
characters as separate tokens, enabling better error detection in OCR QA workflows.
"""

from lib.ocrqa_normalization import subtokens


def test_artifact_preservation():
    """Test that OCR artifacts are preserved as separate tokens."""
    test_cases = [
        # (input, expected_tokens, description)
        (
            "hello~world",
            ["hello", "~", "world"],
            "Tilde artifact isolated",
        ),
        (
            "test|||here",
            ["test", "|||", "here"],
            "Consecutive pipes kept together",
        ),
        (
            "foo|~|bar",
            ["foo", "|", "~", "|", "bar"],
            "Different artifacts separated",
        ),
        (
            "word§section",
            ["word", "§", "section"],
            "Section symbol isolated",
        ),
        (
            "price£100",
            ["price", "£", "000"],
            "Pound sign isolated",
        ),
        (
            "foo^bar",
            ["foo", "^", "bar"],
            "Caret isolated",
        ),
        (
            "under_score",
            ["under", "_", "score"],
            "Underscore isolated",
        ),
        (
            "test¦broken",
            ["test", "¦", "broken"],
            "Broken bar isolated",
        ),
    ]

    print("=" * 70)
    print("OCR Artifact Preservation Tests")
    print("=" * 70)
    print()

    all_passed = True
    for input_text, expected, description in test_cases:
        result = subtokens(input_text)
        passed = result == expected
        all_passed = all_passed and passed

        status = "✅ PASS" if passed else "❌ FAIL"
        print(f"{status}: {description}")
        print(f"  Input:    {input_text!r}")
        print(f"  Expected: {expected}")
        print(f"  Got:      {result}")
        print()

    return all_passed


def test_normal_punctuation_removal():
    """Test that normal punctuation is still replaced with spaces."""
    test_cases = [
        # (input, expected_subtokens, description)
        (
            "Hello, World!",
            ["Hello", "World"],
            "Commas and exclamation removed",
        ),
        (
            "(test)",
            ["test"],
            "Parentheses removed",
        ),
        (
            'He said "hello"',
            ["He", "said", "hello"],
            "Quotes removed",
        ),
        (
            "price: $100",
            ["price", "$000"],
            "Colon removed, dollar preserved as artifact",
        ),
    ]

    print("=" * 70)
    print("Normal Punctuation Removal Tests")
    print("=" * 70)
    print()

    all_passed = True
    for input_text, expected, description in test_cases:
        result = subtokens(input_text)
        passed = result == expected
        all_passed = all_passed and passed

        status = "✅ PASS" if passed else "❌ FAIL"
        print(f"{status}: {description}")
        print(f"  Input:    {input_text!r}")
        print(f"  Expected: {expected}")
        print(f"  Got:      {result}")
        print()

    return all_passed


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
    print("\n")
    print("=" * 70)
    print("OCR Artifact Detection Test Suite")
    print("=" * 70)
    print()

    passed_artifact = test_artifact_preservation()
    passed_punctuation = test_normal_punctuation_removal()
    demonstrate_ocr_qa_benefit()

    print("=" * 70)
    print("Summary")
    print("=" * 70)
    if passed_artifact and passed_punctuation:
        print("✅ All tests passed!")
        exit(0)
    else:
        print("❌ Some tests failed")
        exit(1)
