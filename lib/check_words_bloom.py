#!/usr/bin/env python3
"""
Check words against a bloom filter from compressed JSONL frequency files.

This script reads a BZ2-compressed JSONL file containing word frequencies for articles,
checks each word against a bloom filter, and outputs JSON with known and unknown words
sorted by inverse frequency.

The script applies the same normalization (via subtokens()) as used during bloom filter
creation to ensure accurate word matching.

Usage:
    python check_words_bloom.py input.jsonl.bz2 lexicon.bloom > output.json
    python check_words_bloom.py s3://bucket/file.jsonl.bz2 \\
        lexicon.bloom > output.json

Input format (JSONL):
    {"id": "article-id", "freqs": {"word1": count1, "word2": count2, ...}}

Output format (JSON):
    {
        "knowns": [{"w": "word", "f": total_freq}, ...],
        "unknowns": [{"w": "word", "f": total_freq}, ...]
    }
"""

import argparse
import json
import sys
from collections import defaultdict
from typing import Any, Dict, List, Tuple

from smart_open import open as smart_open
from pybloomfilter import BloomFilter

from impresso_cookbook import get_transport_params  # type: ignore
from lib.ocrqa_normalization import subtokens


def process_jsonl_file(
    input_path: str, bloom_filter: BloomFilter
) -> Tuple[Dict[str, int], Dict[str, int]]:
    """
    Process JSONL file and categorize words as known or unknown.

    Applies the same normalization (subtokens()) as used during bloom filter creation
    to ensure accurate word matching.

    Args:
        input_path: Path to BZ2-compressed JSONL file (can be S3 path)
        bloom_filter: Loaded bloom filter for word checking

    Returns:
        Tuple of (known_words, unknown_words) dicts with
        normalized token -> total_frequency
    """
    known_words: Dict[str, int] = defaultdict(int)
    unknown_words: Dict[str, int] = defaultdict(int)

    print(f"Processing {input_path}...", file=sys.stderr)

    try:
        with smart_open(
            input_path,
            "r",
            encoding="utf-8",
            transport_params=get_transport_params(input_path),
        ) as f:
            for line_num, line in enumerate(f, 1):
                if not line.strip():
                    continue

                try:
                    data = json.loads(line)
                    freqs = data.get("freqs", {})

                    for word, count in freqs.items():
                        # Apply same normalization as bloom filter creation
                        tokens = subtokens(word)
                        for token in tokens:
                            if token in bloom_filter:
                                known_words[token] += count
                            else:
                                unknown_words[token] += count

                    if line_num % 1000 == 0:
                        print(
                            f"Processed {line_num} articles...",
                            file=sys.stderr,
                        )

                except json.JSONDecodeError as e:
                    print(
                        f"Warning: Failed to parse line {line_num}: {e}",
                        file=sys.stderr,
                    )
                    continue

    except Exception as e:
        print(f"Error processing file: {e}", file=sys.stderr)
        raise

    print(
        f"Completed processing {line_num} articles",
        file=sys.stderr,
    )
    print(
        f"Found {len(known_words)} known words, {len(unknown_words)} unknown words",
        file=sys.stderr,
    )

    return dict(known_words), dict(unknown_words)


def format_output(
    known_words: Dict[str, int], unknown_words: Dict[str, int]
) -> Dict[str, List[Dict[str, Any]]]:
    """
    Format output as JSON with words sorted by inverse frequency (highest first).

    Args:
        known_words: Dict of known word -> frequency
        unknown_words: Dict of unknown word -> frequency

    Returns:
        Dict with "knowns" and "unknowns" lists
    """
    # Sort by frequency descending (inverse frequency = highest first)
    knowns_sorted = sorted(known_words.items(), key=lambda x: x[1], reverse=True)
    unknowns_sorted = sorted(unknown_words.items(), key=lambda x: x[1], reverse=True)

    return {
        "knowns": [{"w": word, "f": freq} for word, freq in knowns_sorted],
        "unknowns": [{"w": word, "f": freq} for word, freq in unknowns_sorted],
    }


def main():
    """Main entry point."""
    parser = argparse.ArgumentParser(
        description="Check words against bloom filter from JSONL frequency file",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Local file
  python check_words_bloom.py articles.jsonl.bz2 lexicon.bloom > results.json

  # S3 file
  python check_words_bloom.py s3://bucket/file.jsonl.bz2 lexicon.bloom > results.json

  # With pretty printing
  python check_words_bloom.py input.jsonl.bz2 lexicon.bloom | jq . > results.json
        """,
    )
    parser.add_argument(
        "input_file",
        help="Path to BZ2-compressed JSONL file (can be S3 path)",
    )
    parser.add_argument(
        "bloom_filter",
        help="Path to bloom filter file",
    )
    parser.add_argument(
        "--pretty",
        action="store_true",
        help="Pretty-print JSON output",
    )

    args = parser.parse_args()

    # Load bloom filter
    print(f"Loading bloom filter from {args.bloom_filter}...", file=sys.stderr)
    try:
        bf = BloomFilter.open(args.bloom_filter)
        print(
            f"Bloom filter loaded ({len(bf)} capacity)",
            file=sys.stderr,
        )
    except Exception as e:
        print(f"Error loading bloom filter: {e}", file=sys.stderr)
        sys.exit(1)

    # Process input file
    known_words, unknown_words = process_jsonl_file(args.input_file, bf)

    # Format and output results
    output = format_output(known_words, unknown_words)

    # Output JSON
    if args.pretty:
        json.dump(output, sys.stdout, indent=2, ensure_ascii=False)
    else:
        json.dump(output, sys.stdout, ensure_ascii=False)

    print(file=sys.stdout)  # Add newline at end

    # Summary to stderr
    print("\n" + "=" * 70, file=sys.stderr)
    print("SUMMARY", file=sys.stderr)
    print("=" * 70, file=sys.stderr)
    print(f"Known words:   {len(output['knowns']):,}", file=sys.stderr)
    print(f"Unknown words: {len(output['unknowns']):,}", file=sys.stderr)

    if output["knowns"]:
        top_known = output["knowns"][0]
        print(
            f"Most frequent known:   '{top_known['w']}' ({top_known['f']:,})",
            file=sys.stderr,
        )

    if output["unknowns"]:
        top_unknown = output["unknowns"][0]
        print(
            f"Most frequent unknown: '{top_unknown['w']}' ({top_unknown['f']:,})",
            file=sys.stderr,
        )

    print("=" * 70, file=sys.stderr)


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\nInterrupted by user", file=sys.stderr)
        sys.exit(130)
    except Exception as e:
        print(f"Error: {e}", file=sys.stderr)
        sys.exit(1)
