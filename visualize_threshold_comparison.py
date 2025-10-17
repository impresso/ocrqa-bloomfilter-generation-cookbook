#!/usr/bin/env python3
"""
Visual comparison of adaptive vs. legacy thresholds.

Creates a simple ASCII chart showing how thresholds change with word length.
"""


def create_bar_chart(length, value, max_value=30, bar_char="█", scale=1):
    """Create a simple ASCII bar chart."""
    bar_length = int((value / max_value) * scale)
    bar = bar_char * bar_length
    return f"{length:2d} | {value:2d} | {bar}"


def main():
    print("=" * 70)
    print("VISUAL COMPARISON: ADAPTIVE vs LEGACY FREQUENCY THRESHOLDS")
    print("=" * 70)
    print()

    # Calculate thresholds for Wikipedia-size corpora
    base_freq = 100.0
    exponent = 1.5
    min_freq = 5
    max_display = 10

    print("ADAPTIVE MODE (base_freq=100, exponent=1.5, min_freq=5)")
    print("Optimized for Wikipedia-size corpora")
    print("-" * 70)
    print("Len | Thr | Chart (each █ ≈ 3.3 frequency units)")
    print("-" * 70)

    adaptive_thresholds = []
    for length in range(1, max_display + 1):
        threshold = max(min_freq, int(base_freq / (length**exponent)))
        adaptive_thresholds.append(threshold)
        print(create_bar_chart(length, threshold, max_value=100, scale=30))

    print()
    print("LEGACY MODE (single_char=100, multi_char=5)")
    print("Optimized for Wikipedia-size corpora")
    print("-" * 70)
    print("Len | Thr | Chart (each █ ≈ 3.3 frequency units)")
    print("-" * 70)

    legacy_thresholds = []
    for length in range(1, max_display + 1):
        threshold = 100 if length == 1 else 5
        legacy_thresholds.append(threshold)
        print(create_bar_chart(length, threshold, max_value=100, scale=30))

    print()
    print("=" * 70)
    print("KEY DIFFERENCES")
    print("=" * 70)
    print()

    for length in range(1, 6):
        adaptive = adaptive_thresholds[length - 1]
        legacy = legacy_thresholds[length - 1]
        diff = adaptive - legacy

        if diff > 0:
            symbol = "🔺 STRICTER"
            example = (
                "Filters more low-freq short words (reduces OCR noise)"
                if length <= 3
                else ""
            )
        elif diff < 0:
            symbol = "🔻 LOOSER"
            example = "Includes more words"
        else:
            symbol = "✓ SAME"
            example = "No difference"

        print(f"Length {length}: Adaptive={adaptive:2d}, Legacy={legacy:2d} [{symbol}]")
        if example:
            print(f"          → {example}")

    print()
    print("=" * 70)
    print("LINGUISTIC INTERPRETATION (Wikipedia-size corpora)")
    print("=" * 70)
    print(
        """
Length 1 (e.g., "a", "I"):
  - Both modes use threshold=100
  - Rationale: Single chars very common OR OCR artifacts
  - In Wikipedia: "a" appears ~3-5% of all tokens

Length 2 (e.g., "to", "of", "la", "de"):
  - Adaptive: threshold=35 (STRICTER)
  - Legacy: threshold=5
  - Impact: Adaptive filters ~86% of rare 2-char combinations
  - Benefit: Drastically reduces OCR noise like "th", "rd", "ng" from errors
  - In Wikipedia: legitimate 2-char words appear hundreds to thousands of times

Length 3 (e.g., "the", "and", "est"):
  - Adaptive: threshold=19 (STRICTER)
  - Legacy: threshold=5
  - Impact: Strong additional filtering for rare trigrams
  - Benefit: Catches OCR artifacts and partial word fragments

Length 4-6 (e.g., "word", "with", "which"):
  - Adaptive: gradually decreases from 12→8→6
  - Legacy: fixed at 5
  - Impact: Smooth transition to minimum threshold
  - Benefit: Balanced filtering for medium-length words

Length 7+ (e.g., "through", "information"):
  - Both converge to threshold=5
  - Rationale: Longer strings very unlikely to be random OCR errors

RECOMMENDATION FOR WIKIPEDIA-SIZE CORPORA:
  Use adaptive mode (default settings) for:
    - Historical newspaper archives (primary use case)
    - Large-scale digitized collections (millions of pages)
    - Variable OCR quality across time periods
    - Multi-language corpora with different word length distributions
  
  Increase thresholds further (base_freq=150, min_freq=8) if:
    - Your corpus is >100M tokens
    - OCR quality is particularly poor
    - You prefer precision over recall
"""
    )

    print("=" * 70)


if __name__ == "__main__":
    main()
