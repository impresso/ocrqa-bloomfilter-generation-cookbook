#!/usr/bin/env python3
"""
Quick reference for adaptive frequency threshold values.

This shows concrete examples of the threshold function with different parameters.
"""

import argparse


def show_thresholds(base_freq, exponent, min_freq, max_length=20):
    """Display threshold table for given parameters."""
    print(f"# Parameters: base={base_freq}, exp={exponent}, min={min_freq}")
    print(f"# Formula: max({min_freq}, {base_freq} / length^{exponent})")
    print(f"# {'-' * 38}")
    print(f"# {'Length':<10} {'Threshold':<15} {'Ratio':<15}")
    print(f"# {'-' * 38}")

    prev_threshold = None
    for length in range(1, max_length + 1):
        threshold = max(min_freq, int(base_freq / (length**exponent)))
        ratio = f"{prev_threshold / threshold:.2f}x" if prev_threshold else "-"
        print(f"# {length:<10} {threshold:<15} {ratio:<15}")
        prev_threshold = threshold if threshold > min_freq else None


def main():
    parser = argparse.ArgumentParser(
        description="Display adaptive frequency threshold table",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Default settings (Wikipedia-size corpora)
  %(prog)s
  
  # Conservative settings (poor OCR quality)
  %(prog)s -b 1000 -e 2.2 -m 2
  
  # Permissive settings (smaller corpus)
  %(prog)s -b 200 -e 1.5 -m 2
  
  # Show longer table
  %(prog)s -l 20
        """,
    )
    parser.add_argument(
        "-b",
        "--base-freq",
        type=float,
        default=500.0,
        help="Base frequency for adaptive threshold (default: 500.0)",
    )
    parser.add_argument(
        "-e",
        "--exponent",
        type=float,
        default=2.0,
        help="Exponent for length scaling (default: 2.0)",
    )
    parser.add_argument(
        "-m",
        "--min-freq",
        type=int,
        default=2,
        help="Minimum frequency threshold (default: 2)",
    )
    parser.add_argument(
        "-l",
        "--max-length",
        type=int,
        default=20,
        help="Maximum word length to display (default: %(default)s)",
    )

    args = parser.parse_args()

    print("# " + "=" * 58)
    print("# ADAPTIVE FREQUENCY THRESHOLD - QUICK REFERENCE")
    print("# " + "=" * 58)

    show_thresholds(args.base_freq, args.exponent, args.min_freq, args.max_length)


if __name__ == "__main__":
    main()
