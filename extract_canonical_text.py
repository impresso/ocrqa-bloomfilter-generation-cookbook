#!/usr/bin/env python3

"""
Extract text from canonical page data with dehyphenation applied.

This script reads canonical page format data from an S3 prefix or local file
and extracts all text lines with proper dehyphenation handling.

The script processes the hierarchical structure:
- Pages contain regions
- Regions contain paragraphs
- Paragraphs contain lines
- Lines contain tokens

Dehyphenation logic:
- Tokens marked with 'hy': true are the first part of a hyphenated word (skipped)
- Tokens with 'nf' field contain the normalized (dehyphenated) form
- Regular tokens use the 'tx' field

Output: All text lines from all pages, one line per output line.

Example usage:
    # Process from S3 prefix:
    python extract_canonical_text.py \\
        -i s3://bucket/NEWSPAPER/pages/NEWSPAPER-YEAR/NEWSPAPER- \\
        -o output.txt

    # Process from local file:
    python extract_canonical_text.py \\
        -i local_pages.jsonl.bz2 \\
        -o output.txt

    # Output to stdout:
    python extract_canonical_text.py \\
        -i s3://bucket/NEWSPAPER/pages/NEWSPAPER-YEAR/NEWSPAPER-
"""

__version__ = "1.0.0"

import argparse
import json
import logging
import os
from collections import Counter
from typing import List

import smart_open
from impresso_cookbook import get_s3_client, setup_logging, yield_s3_objects

log = logging.getLogger(__name__)


def extract_text_from_page(page_data: dict) -> List[str]:
    """Extract text lines from a canonical page format with dehyphenation.

    Handles dehyphenation by using 'nf' (normalized form) for hyphenated tokens
    and skipping the first part of hyphenated words marked with 'hy'.

    :param dict page_data: Page data in canonical format
    :return: List of text lines from the page
    :rtype: List[str]
    """
    page_lines: List[str] = []

    if "r" not in page_data:
        return page_lines

    for region in page_data["r"]:
        if "p" in region:
            for paragraph in region["p"]:
                if "l" in paragraph:
                    for line in paragraph["l"]:
                        line_text = []

                        if "t" in line:
                            for token in line["t"]:
                                if "tx" not in token:
                                    continue

                                token_text = None
                                add_token = True

                                # Handle hyphenation
                                if "hy" in token and token.get("hy"):
                                    # First part of hyphenated word, skip it
                                    add_token = False
                                elif "nf" in token:
                                    # This is the second part with normalized form
                                    token_text = (
                                        token["nf"] if token["nf"] is not None else ""
                                    )
                                else:
                                    # Regular token
                                    token_text = (
                                        token["tx"] if token["tx"] is not None else ""
                                    )

                                # Add the token if it should be included
                                if add_token and token_text is not None:
                                    line_text.append(token_text)

                                    # Handle spacing: gn (glue next)
                                    if not token.get("gn", False):
                                        line_text.append(" ")

                        # Add the line if it has content
                        line_str = "".join(line_text).rstrip()
                        if line_str:
                            page_lines.append(line_str)

    return page_lines


def _percentile(hist: Counter, keys: List[int], p: float) -> int:
    """Nearest-rank percentile of a length histogram."""
    rank = max(1, -(-sum(hist.values()) * p // 100))
    seen = 0
    for k in keys:
        seen += hist[k]
        if seen >= rank:
            return k
    return keys[-1]


def process_canonical_pages(infile: str, outfile: str, s3_client=None) -> None:
    """Process canonical page data and extract all text lines.

    :param str infile: Input file path or S3 prefix
    :param str outfile: Output file path
    :param s3_client: S3 client for S3 operations
    """
    # Determine if we need to list S3 files
    page_files = []

    if infile.startswith("s3://") and not infile.endswith(".jsonl.bz2"):
        # This is a prefix pattern, list all matching files
        log.info("Listing files with S3 prefix: %s", infile)
        s3_path = infile[5:]  # Remove 's3://'
        bucket_name, prefix = s3_path.split("/", 1)

        # Use yield_s3_objects to get all matching files
        # Only process pages.jsonl.bz2 files, skip issues.jsonl.bz2 and others
        for key in yield_s3_objects(bucket_name, prefix):
            if key.endswith("pages.jsonl.bz2"):
                page_files.append(f"s3://{bucket_name}/{key}")

        log.info("Found %d pages files matching prefix %s", len(page_files), infile)

        if not page_files:
            raise FileNotFoundError(f"No pages files found under S3 prefix: {infile}")
    else:
        # Single file (S3 or local)
        page_files = [infile]

    # Process all page files
    total_lines = 0
    total_pages = 0
    pages_without_lines = 0
    # Histogram of line lengths (length -> count); keeps memory bounded.
    line_lengths: Counter = Counter()

    # Open output file
    with smart_open.open(outfile, mode="w", encoding="utf-8") as f_out:
        for page_file in page_files:
            log.debug("Processing page file: %s", page_file)

            if page_file.startswith("s3://"):
                transport_params = {"client": s3_client}
            else:
                transport_params = {}

            try:
                with smart_open.open(
                    page_file, transport_params=transport_params, encoding="utf-8"
                ) as reader:
                    for line in reader:
                        if not line.strip():
                            continue

                        page_data = json.loads(line)

                        # Extract text lines from this page
                        text_lines = extract_text_from_page(page_data)

                        if not text_lines:
                            pages_without_lines += 1
                            page_id = page_data.get("id", "unknown")
                            log.warning(
                                "Page %s (in file %s) has no text lines",
                                page_id,
                                page_file,
                            )

                        # Write all lines to output
                        for text_line in text_lines:
                            f_out.write(text_line + "\n")
                            total_lines += 1
                            line_lengths[len(text_line)] += 1

                        total_pages += 1

                        if total_pages % 100 == 0:
                            log.info(
                                "Processed %d pages, extracted %d lines",
                                total_pages,
                                total_lines,
                            )

            except Exception:
                log.exception("Error processing page file %s", page_file)
                raise

    # Calculate statistics
    avg_lines_per_page = total_lines / total_pages if total_pages > 0 else 0

    log.info("=" * 60)
    log.info("Extraction Statistics:")
    log.info("=" * 60)
    log.info("Total pages processed: %d", total_pages)
    log.info("Total lines extracted: %d", total_lines)
    log.info("Average lines per page: %.2f", avg_lines_per_page)
    log.info(
        "Pages without lines: %d (%.2f%%)",
        pages_without_lines,
        (pages_without_lines / total_pages * 100) if total_pages > 0 else 0,
    )

    if line_lengths:
        lengths = sorted(line_lengths)
        log.info("Line length distribution:")
        log.info("  Min: %d", lengths[0])
        for p in [10, 25, 50, 75, 90, 95, 99]:
            log.info("  P%d: %d", p, _percentile(line_lengths, lengths, p))
        log.info("  Max: %d", lengths[-1])
        log.info(
            "  Mean: %.2f", sum(k * v for k, v in line_lengths.items()) / total_lines
        )

    log.info("=" * 60)
    log.info("Output written to: %s", outfile)


def main():
    parser = argparse.ArgumentParser(
        description="Extract text from canonical page data with dehyphenation applied.",
        epilog=(
            "This script processes canonical page format data and extracts all text"
            " lines with proper dehyphenation handling."
        ),
    )

    # Input and Output Files
    parser.add_argument(
        "-i",
        "--infile",
        required=True,
        help=(
            "Path to input file or S3 prefix. For S3 prefix (e.g.,"
            " s3://bucket/NEWSPAPER/pages/NEWSPAPER-YEAR/NEWSPAPER-), all matching"
            " .jsonl.bz2 files will be processed."
        ),
    )
    parser.add_argument(
        "-o",
        "--outfile",
        default="/dev/stdout",
        help="Path to output file (default: stdout)",
    )

    # Logging options
    parser.add_argument(
        "--log-file", dest="log_file", help="Write log to FILE", metavar="FILE"
    )
    parser.add_argument(
        "--log-level",
        default="INFO",
        choices=["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"],
        help="Logging level (default: %(default)s)",
    )

    arguments = parser.parse_args()

    setup_logging(arguments.log_level, arguments.log_file)

    log.info("=" * 60)
    log.info("Program: %s (version %s)", __file__, __version__)
    log.info("Arguments:")
    log.info("  --infile: %s", arguments.infile)
    log.info("  --outfile: %s", arguments.outfile)
    log.info("  --log-level: %s", arguments.log_level)
    log.info("  --log-file: %s", arguments.log_file if arguments.log_file else "None")
    log.info("=" * 60)
    log.info("Starting canonical text extraction")

    # Initialize S3 client if needed
    s3_client = None
    if arguments.infile.startswith("s3://"):
        s3_client = get_s3_client()

    # Process the files
    try:
        process_canonical_pages(arguments.infile, arguments.outfile, s3_client)
    except BaseException:
        # Do not leave a partial output that make would treat as up to date.
        if not arguments.outfile.startswith("s3://") and os.path.exists(
            arguments.outfile
        ):
            os.remove(arguments.outfile)
        raise

    log.info("Text extraction completed successfully")


if __name__ == "__main__":
    main()
