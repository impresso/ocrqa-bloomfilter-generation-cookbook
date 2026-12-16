#!/usr/bin/env python3
"""
Check words against a bloom filter from compressed JSONL frequency files or raw text.

This script reads either:
1. BZ2-compressed JSONL file containing word frequencies for articles
2. Raw text file (line by line) with word tokenization and subtokenization

The script checks each word against a bloom filter, and outputs JSON with known and 
unknown words sorted by inverse frequency.

The script applies the same normalization (via subtokens()) as used during bloom filter
creation to ensure accurate word matching.

Bloom filter sources:
- Local file path: /path/to/filter.bloom
- HuggingFace URL: https://huggingface.co/org/repo/resolve/revision/file.bloom
- HuggingFace notation: hf://org/repo[@revision]/file.bloom (revision defaults to main)

Usage:
    # JSONL mode (default) - local bloom filter
    python check_words_bloom.py input.jsonl.bz2 lexicon.bloom > output.json
    
    # HuggingFace bloom filter (full URL)
    python check_words_bloom.py input.jsonl.bz2 \\
        https://huggingface.co/impresso-project/OCR-quality-assessment-unigram/resolve/simplifiedv2/ocrqa-wp_v2.0.0-en.bloom \\
        > output.json
    
    # HuggingFace bloom filter (short notation)
    python check_words_bloom.py input.jsonl.bz2 \\
        hf://impresso-project/OCR-quality-assessment-unigram@simplifiedv2/ocrqa-wp_v2.0.0-en.bloom \\
        > output.json
    
    # S3 input file
    python check_words_bloom.py s3://bucket/file.jsonl.bz2 \\
        lexicon.bloom > output.json
    
    # Raw text mode
    python check_words_bloom.py --mode text input.txt lexicon.bloom > output.json
    python check_words_bloom.py --mode text --encoding utf-8 \\
        ocr_words.txt lexicon.bloom > output.json

Input format (JSONL):
    {"id": "article-id", "freqs": {"word1": count1, "word2": count2, ...}}

Input format (text):
    One word per line or whitespace-separated words

Output format (JSON):
    {
        "knowns": [{"w": "word", "f": total_freq}, ...],
        "unknowns": [{"w": "word", "f": total_freq}, ...]
    }
"""

import argparse
import json
import re
import sys

from collections import defaultdict
from typing import Any, Dict, List, Tuple

from smart_open import open as smart_open
from pybloomfilter import BloomFilter
from huggingface_hub import hf_hub_download

from impresso_cookbook import get_transport_params  # type: ignore
from impresso_pipelines.ocrqa.ocrqa_pipeline import subtokens


def load_bloom_filter(bloom_filter_path: str) -> BloomFilter:
    """
    Load a bloom filter from a local path or HuggingFace URL.

    Supports multiple input formats:
    - Local file path: /path/to/filter.bloom
    - HuggingFace URL: https://huggingface.co/org/repo/resolve/revision/file.bloom
    - HuggingFace hub notation: hf://org/repo@revision/file.bloom

    Args:
        bloom_filter_path: Path or URL to the bloom filter

    Returns:
        Loaded BloomFilter instance

    Raises:
        ValueError: If URL format is invalid
        Exception: If file cannot be loaded
    """
    # Check if it's a HuggingFace URL
    if bloom_filter_path.startswith("https://huggingface.co/"):
        # Parse HuggingFace URL
        # Format: https://huggingface.co/{org}/{repo}/resolve/{revision}/{filename}
        parts = bloom_filter_path.replace("https://huggingface.co/", "").split("/")

        if len(parts) < 5 or parts[2] != "resolve":
            raise ValueError(
                f"Invalid HuggingFace URL format. Expected: "
                f"https://huggingface.co/{{org}}/{{repo}}/resolve/{{revision}}/{{filename}}"
            )

        org = parts[0]
        repo = parts[1]
        revision = parts[3]
        filename = "/".join(parts[4:])  # Handle nested paths
        repo_id = f"{org}/{repo}"

        print(
            f"Downloading from HuggingFace: {repo_id} (revision: {revision}, file:"
            f" {filename})",
            file=sys.stderr,
        )

        # Download using hf_hub_download (uses cache automatically)
        local_path = hf_hub_download(
            repo_id=repo_id, filename=filename, revision=revision
        )

        print(f"Downloaded to: {local_path}", file=sys.stderr)
        return BloomFilter.open(local_path)

    elif bloom_filter_path.startswith("hf://"):
        # Alternative notation: hf://org/repo[@revision]/filename
        # (revision defaults to main)
        path_part = bloom_filter_path[len("hf://") :]
        usage = (
            "Invalid HuggingFace notation. Expected:"
            " hf://org/repo[@revision]/filename"
        )
        parts = path_part.split("/", 2)
        if len(parts) < 3 or not parts[2]:
            raise ValueError(usage)
        org, repo, filename = parts
        repo, _, revision = repo.partition("@")
        revision = revision or "main"
        if not org or not repo:
            raise ValueError(usage)
        repo_id = f"{org}/{repo}"

        print(
            f"Downloading from HuggingFace: {repo_id} (revision: {revision}, file:"
            f" {filename})",
            file=sys.stderr,
        )

        local_path = hf_hub_download(
            repo_id=repo_id, filename=filename, revision=revision
        )

        print(f"Downloaded to: {local_path}", file=sys.stderr)
        return BloomFilter.open(local_path)

    else:
        # Local file path
        return BloomFilter.open(bloom_filter_path)


def get_bloom_filter_version(bloom_filter_path: str) -> str:
    """
    Extract the normalization version from the bloom filter file name.

    Only the file name is inspected, matching ``..._v{MAJOR}.{MINOR}...bloom``
    (e.g. ``ocrqa-wp_v2.0.1-de.bloom``), so directories or revisions that
    contain version-like strings cannot change the result.

    Args:
        bloom_filter_path: Path to the bloom filter file.

    Returns:
        The major version ("1" or "2").
    """
    name = bloom_filter_path.rstrip("/").rsplit("/", 1)[-1]
    match = re.search(r"_v(\d+)\.\d+", name)
    if match and match.group(1) in ("1", "2"):
        return match.group(1)
    raise ValueError(
        f"Unable to determine normalization version from file name {name!r};"
        " pass --subtokens-version 1 or 2"
    )


def process_jsonl_file(
    input_path: str, bloom_filter: BloomFilter, subtokens_version: str
) -> Tuple[Dict[str, int], Dict[str, int]]:
    """
    Process JSONL file and categorize words as known or unknown.

    The ``freqs`` keys are already normalized subtokens and are checked as-is.

    Args:
        input_path: Path to BZ2-compressed JSONL file (can be S3 path)
        bloom_filter: Loaded bloom filter for word checking
        subtokens_version: Unused; kept for a uniform interface with text mode.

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

                    # Keys are already subtokens produced by the OCR QA
                    # pipeline. Subtokenization is not idempotent (e.g. "'s"
                    # would split again), so look them up unchanged.
                    for token, count in freqs.items():
                        if token in bloom_filter:
                            known_words[token] += count
                        else:
                            unknown_words[token] += count

                    if line_num % 10000 == 0:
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
        f"Found {len(known_words)} known word types, "
        f"{len(unknown_words)} unknown word types",
        file=sys.stderr,
    )

    return dict(known_words), dict(unknown_words)


def process_text_file(
    input_path: str,
    bloom_filter: BloomFilter,
    subtokens_version: str,
    encoding: str = "utf-8",
) -> Tuple[Dict[str, int], Dict[str, int]]:
    """
    Process raw text file line by line and categorize words as known or unknown.

    Reads a text file line by line, applies subtokenization to each line, and checks
    tokens against the bloom filter. Tokens already in known/unknown dicts have
    their counters updated; new tokens are checked via the bloom filter.

    Args:
        input_path: Path to text file (can be S3 path)
        bloom_filter: Loaded bloom filter for word checking
        subtokens_version: Version of the subtokens function to use
        encoding: Text file encoding (default: utf-8)

    Returns:
        Tuple of (known_words, unknown_words) dicts with
        normalized token -> total_frequency
    """
    known_words: Dict[str, int] = defaultdict(int)
    unknown_words: Dict[str, int] = defaultdict(int)

    print(f"Processing text file {input_path}...", file=sys.stderr)

    line_num = 0
    word_count = 0

    try:
        with smart_open(
            input_path,
            "r",
            encoding=encoding,
            transport_params=get_transport_params(input_path),
        ) as f:
            for line_num, line in enumerate(f, 1):
                line = line.strip()
                if not line:
                    continue

                # Apply subtokenization directly to the entire line
                tokens = subtokens(line, version=subtokens_version)

                for token in tokens:
                    word_count += 1

                    # Check if word is already in our dictionaries
                    if token in known_words:
                        known_words[token] += 1
                    elif token in unknown_words:
                        unknown_words[token] += 1
                    else:
                        # New word - check bloom filter
                        if token in bloom_filter:
                            known_words[token] = 1
                        else:
                            unknown_words[token] = 1

                if line_num % 100000 == 0:
                    unique_words = len(known_words) + len(unknown_words)
                    ttr = unique_words / word_count if word_count > 0 else 0.0
                    print(
                        f"Processed {line_num:,} lines, {word_count:,} ocrqa tokens, "
                        f"{unique_words:,} unique ocrqa tokens (TTR: {ttr:.4f})...",
                        file=sys.stderr,
                    )

    except Exception as e:
        print(f"Error processing file: {e}", file=sys.stderr)
        raise

    print(
        f"Completed processing {line_num:,} lines, {word_count:,} tokens",
        file=sys.stderr,
    )
    print(
        f"Found {len(known_words)} known word types, "
        f"{len(unknown_words)} unknown word types",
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
        description=(
            "Check words against bloom filter from JSONL frequency file or raw text"
        ),
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # JSONL mode (default) - local file
  python check_words_bloom.py articles.jsonl.bz2 lexicon.bloom > results.json

  # S3 file
  python check_words_bloom.py s3://bucket/file.jsonl.bz2 lexicon.bloom > results.json

  # HuggingFace bloom filter (full URL)
  python check_words_bloom.py articles.jsonl.bz2 \\
      https://huggingface.co/impresso-project/OCR-quality-assessment-unigram/resolve/simplifiedv2/ocrqa-wp_v2.0.0-en.bloom \\
      > results.json

  # HuggingFace bloom filter (short notation)
  python check_words_bloom.py articles.jsonl.bz2 \\
      hf://impresso-project/OCR-quality-assessment-unigram@simplifiedv2/ocrqa-wp_v2.0.0-en.bloom \\
      > results.json

  # Raw text mode
  python check_words_bloom.py --mode text ocr_words.txt lexicon.bloom > results.json
  
  # Raw text mode with custom encoding
  python check_words_bloom.py --mode text --encoding latin-1 \\
      input.txt lexicon.bloom > results.json

  # With pretty printing
  python check_words_bloom.py input.jsonl.bz2 lexicon.bloom --pretty \\
      | jq . > results.json
        """,
    )
    parser.add_argument(
        "input_file",
        help="Path to input file: JSONL (BZ2-compressed) or raw text (can be S3 path)",
    )
    parser.add_argument(
        "bloom_filter",
        help=(
            "Path to bloom filter file. Supports local paths, HuggingFace URLs "
            "(https://huggingface.co/org/repo/resolve/revision/file.bloom), "
            "or HuggingFace notation (hf://org/repo[@revision]/file.bloom; default main)"
        ),
    )
    parser.add_argument(
        "--mode",
        choices=["jsonl", "text"],
        default="jsonl",
        help=(
            "Input file mode: 'jsonl' for JSONL frequency files (default), "
            "'text' for raw text files"
        ),
    )
    parser.add_argument(
        "--encoding",
        default="utf-8",
        help="Text file encoding (only for --mode text, default: utf-8)",
    )
    parser.add_argument(
        "--subtokens-version",
        choices=["1", "2"],
        help=(
            "Normalization version of the filter. Default: taken from the file"
            " name (_v1.x / _v2.x); required for generic names like wdict.bloom"
        ),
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
        bf = load_bloom_filter(args.bloom_filter)
        print(
            f"Bloom filter loaded ({len(bf)} capacity)",
            file=sys.stderr,
        )
    except Exception as e:
        print(f"Error loading bloom filter: {e}", file=sys.stderr)
        sys.exit(1)

    # Determine the bloom filter version
    try:
        subtokens_version = args.subtokens_version or get_bloom_filter_version(
            args.bloom_filter
        )
        print(f"Using subtokens version: {subtokens_version}", file=sys.stderr)
    except ValueError as e:
        print(f"Error: {e}", file=sys.stderr)
        sys.exit(1)

    # Process input file based on mode
    if args.mode == "text":
        print("Mode: Raw text file processing", file=sys.stderr)
        known_words, unknown_words = process_text_file(
            args.input_file, bf, subtokens_version, args.encoding
        )
    else:  # jsonl mode
        print("Mode: JSONL frequency file processing", file=sys.stderr)
        known_words, unknown_words = process_jsonl_file(
            args.input_file, bf, subtokens_version
        )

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

    num_known = len(output["knowns"])
    num_unknown = len(output["unknowns"])
    total_words = num_known + num_unknown

    print(f"Known word types:   {num_known:,}", file=sys.stderr)
    print(f"Unknown word types: {num_unknown:,}", file=sys.stderr)
    print(f"Total word types:   {total_words:,}", file=sys.stderr)

    # Compute and log ratio of unknown to known word types
    if num_known > 0:
        unknown_to_known_ratio = num_unknown / num_known
        print(
            f"Unknown/Known ratio (types): {unknown_to_known_ratio:.4f}",
            file=sys.stderr,
        )
    else:
        print(
            "Unknown/Known ratio (types): undefined (no known word types)",
            file=sys.stderr,
        )

    # Compute percentage of unknown word types
    if total_words > 0:
        unknown_percentage = (num_unknown / total_words) * 100
        print(
            f"Unknown word types percentage: {unknown_percentage:.2f}%",
            file=sys.stderr,
        )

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
