#!/usr/bin/env python3
"""
Demonstration of the adaptive frequency threshold function.

This script shows how the threshold changes with word length under different modes.
"""


def get_frequency_threshold_adaptive(
    word_length: int,
    base_freq: float = 500.0,
    exponent: float = 2.0,
    min_freq: int = 2,
) -> int:
    """
    Calculate adaptive frequency threshold using power-law decay.

    Args:
        word_length: Length of the word in characters
        base_freq: Base frequency for calculation (default: 500.0)
        exponent: Power-law exponent (default: 2.0)
        min_freq: Minimum threshold floor (default: 2)

    Returns:
        Minimum frequency threshold for this word length
    """
    if word_length <= 0:
        return int(base_freq)
    threshold = base_freq / (word_length**exponent)
    return max(min_freq, int(threshold))


def get_frequency_threshold_legacy(
    word_length: int, single_char_freq: int = 500, multi_char_freq: int = 2
) -> int:
    """
    Calculate frequency threshold using legacy binary approach.

    Args:
        word_length: Length of the word in characters
        single_char_freq: Threshold for single characters (default: 500)
        multi_char_freq: Threshold for multi-character words (default: 2)

    Returns:
        Minimum frequency threshold for this word length
    """
    return single_char_freq if word_length == 1 else multi_char_freq


def main():
    print("=" * 70)
    print("FREQUENCY THRESHOLD COMPARISON")
    print("=" * 70)
    print()

    # Parameters for Wikipedia-size corpora (aggressive filtering)
    base_freq = 500.0
    exponent = 2.0
    min_freq = 2

    print("Adaptive Mode Parameters (Wikipedia-size corpora):")
    print(f"  - Base frequency: {base_freq}")
    print(f"  - Exponent: {exponent} (quadratic decay)")
    print(f"  - Minimum frequency: {min_freq}")
    print(f"  - Formula: max({min_freq}, {base_freq} / length^{exponent})")
    print()

    print("Legacy Mode Parameters (Wikipedia-size corpora):")
    print("  - Single character threshold: 500")
    print("  - Multi-character threshold: 2")
    print()

    # Display thresholds
    print("-" * 70)
    print(f"{'Length':<10} {'Adaptive':<15} {'Legacy':<15} {'Notes':<30}")
    print("-" * 70)

    for length in range(1, 16):
        adaptive = get_frequency_threshold_adaptive(
            length, base_freq, exponent, min_freq
        )
        legacy = get_frequency_threshold_legacy(length)

        notes = ""
        if length == 1:
            notes = "Very common/OCR-prone"
        elif length == 2:
            notes = "Function words"
        elif length <= 4:
            notes = "Short content words"
        elif length <= 7:
            notes = "Average words"
        else:
            notes = "Longer/technical words"

        print(f"{length:<10} {adaptive:<15} {legacy:<15} {notes:<30}")

    print("-" * 70)
    print()

    # Show alternative exponents
    print("=" * 70)
    print("EFFECT OF DIFFERENT EXPONENTS (base_freq=500, min_freq=2)")
    print("=" * 70)
    print()
    print(
        f"{'Length':<10} {'exp=1.0':<12} {'exp=1.5':<12} "
        f"{'exp=2.0':<12} {'exp=2.5':<12}"
    )
    print("-" * 70)

    for length in range(1, 11):
        exp_1_0 = get_frequency_threshold_adaptive(length, base_freq, 1.0, min_freq)
        exp_1_5 = get_frequency_threshold_adaptive(length, base_freq, 1.5, min_freq)
        exp_2_0 = get_frequency_threshold_adaptive(length, base_freq, 2.0, min_freq)
        exp_2_5 = get_frequency_threshold_adaptive(length, base_freq, 2.5, min_freq)

        print(f"{length:<10} {exp_1_0:<12} {exp_1_5:<12} {exp_2_0:<12} {exp_2_5:<12}")

    print("-" * 70)
    print()
    print("Interpretation:")
    print("  - Lower exponent (1.0): Gentler decay, higher thresholds for medium words")
    print("  - Higher exponent (2.5): Steeper decay, reaches minimum threshold faster")
    print("  - Recommended: 1.5 balances linguistic intuition and OCR noise filtering")
    print()


if __name__ == "__main__":
    main()
