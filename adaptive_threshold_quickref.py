#!/usr/bin/env python3
"""
Quick reference for adaptive frequency threshold values.

This shows concrete examples of the threshold function with different parameters.
"""


def show_thresholds(base_freq, exponent, min_freq):
    """Display threshold table for given parameters."""
    print(f"\nParameters: base={base_freq}, exp={exponent}, min={min_freq}")
    print(f"Formula: max({min_freq}, {base_freq} / length^{exponent})")
    print("-" * 40)
    print(f"{'Length':<10} {'Threshold':<15} {'Ratio':<15}")
    print("-" * 40)

    prev_threshold = None
    for length in range(1, 11):
        threshold = max(min_freq, int(base_freq / (length**exponent)))
        ratio = f"{prev_threshold / threshold:.2f}x" if prev_threshold else "-"
        print(f"{length:<10} {threshold:<15} {ratio:<15}")
        prev_threshold = threshold if threshold > min_freq else None


if __name__ == "__main__":
    print("=" * 60)
    print("ADAPTIVE FREQUENCY THRESHOLD - QUICK REFERENCE")
    print("=" * 60)

    # Default recommended settings for Wikipedia-size corpora
    show_thresholds(base_freq=500.0, exponent=2.0, min_freq=2)

    # Conservative settings (more filtering, poor OCR quality)
    show_thresholds(base_freq=1000.0, exponent=2.2, min_freq=2)

    # Permissive settings (less filtering, smaller corpus ~10-50M tokens)
    show_thresholds(base_freq=200.0, exponent=1.5, min_freq=2)

    print("\n" + "=" * 60)
    print("USAGE EXAMPLES")
    print("=" * 60)
    print(
        """
# Default adaptive mode (Wikipedia-size corpora, aggressive filtering):
python ocrqa_create_bloom_filter.py -o lexicon.bloom input.freq.tsv words.rw.txt

# Conservative filtering (poor OCR quality, very large corpus):
python ocrqa_create_bloom_filter.py -o lexicon.bloom \\
    --adaptive-base-freq 1000 --adaptive-exponent 2.2 --min-frequency 2 \\
    input.freq.tsv words.rw.txt

# Permissive filtering (smaller corpus, 10-50M tokens):
python ocrqa_create_bloom_filter.py -o lexicon.bloom \\
    --adaptive-base-freq 200 --adaptive-exponent 1.5 --min-frequency 2 \\
    input.freq.tsv words.rw.txt

# Legacy mode (backward compatible):
python ocrqa_create_bloom_filter.py -o lexicon.bloom \\
    --frequency-threshold-mode legacy \\
    --single-char-min-frequency 500 --min-frequency 2 \\
    input.freq.tsv words.rw.txt
    """
    )
