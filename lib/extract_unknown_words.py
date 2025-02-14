#!/usr/bin/env python3
"""
Extract Unknown Words

This script extracts the list of unknown words from a JSONL file by adding all unknown_words for a language in a counter and then returns a single JSON with the frequencies of all unknowns and the token.

Usage:
    python extract_unknown_words.py [-h] [-o OUTPUT] [-l LANGUAGE] input_file

Example:
    python extract_unknown_words.py -o unknown_words.json -l de input.jsonl

Dependencies:
    - smart_open: Flexible file handling (local/cloud storage)
"""

import argparse
import json
import logging
from collections import Counter
from typing import Dict, Any, Optional, Sequence

from smart_open import open as smart_open
import sys
import re
from s3_to_local_stamps import get_s3_client


class SmartFileHandler(logging.FileHandler):
    def _open(self) -> any:
        """Open the log file using smart_open and return a file-like object."""
        return smart_open(self.baseFilename, self.mode, encoding="utf-8")


def list_s3_files_with_prefix(bucket: str, prefix: str) -> Sequence[str]:
    """List all files in an S3 bucket with a given prefix.

    Args:
        bucket (str): S3 bucket name.
        prefix (str): Prefix to filter files.

    Returns:
        Sequence[str]: List of file keys.
    """
    s3 = get_s3_client()
    response = s3.list_objects_v2(Bucket=bucket, Prefix=prefix)
    files = [content["Key"] for content in response.get("Contents", [])]
    return [file for file in files if file.endswith("jsonl.bz2")]


def extract_unknown_words_from_s3(
    bucket: str, prefix: str, language: str
) -> Dict[str, int]:
    """Extract unknown words from JSONL.bz2 files in an S3 bucket and return their frequencies.

    Args:
        bucket (str): S3 bucket name.
        prefix (str): Prefix to filter files.
        language (str): Language for which the statistics should be collected.

    Returns:
        Dict[str, int]: Frequencies of unknown words.
    """
    counter = Counter()
    total_lines = 0
    matching_lines = 0
    files = list_s3_files_with_prefix(bucket, prefix)
    s3 = get_s3_client()
    transport_params = {"client": s3}
    for file_key in files:
        logging.info(f"Processing file: {file_key}")
        with smart_open(
            f"s3://{bucket}/{file_key}",
            "rb",
            transport_params=transport_params,
        ) as f:
            for line in f:
                total_lines += 1
                data = json.loads(line)
                if data.get("lg") == language and "unk_freq" in data:
                    matching_lines += 1
                    counter.update(data["unk_freq"])
    logging.info(f"Total lines read: {total_lines}")
    logging.info(f"Matching lines for language '{language}': {matching_lines}")
    logging.info(f"Total unknown words found: {sum(counter.values())}")
    return dict(counter.most_common())


def extract_unknown_words(input_file: str, language: str) -> Dict[str, int]:
    """Extract unknown words from a JSONL file and return their frequencies.

    Args:
        input_file (str): Path to the input JSONL file.
        language (str): Language for which the statistics should be collected.

    Returns:
        Dict[str, int]: Frequencies of unknown words.
    """
    counter = Counter()
    total_lines = 0
    matching_lines = 0
    with smart_open(input_file, "r", encoding="utf-8") as f:
        for line in f:
            total_lines += 1
            data = json.loads(line)
            if data.get("lg") == language and "unk_freq" in data:
                matching_lines += 1
                counter.update(data["unk_freq"])
    logging.info(f"Total lines read: {total_lines}")
    logging.info(f"Matching lines for language '{language}': {matching_lines}")
    logging.info(f"Total unknown words found: {sum(counter.values())}")
    return dict(counter.most_common())


def parse_arguments(args: Optional[Sequence[str]] = None) -> argparse.Namespace:
    """Parse command-line arguments.

    Args:
        args (Optional[Sequence[str]]): Command-line arguments.

    Returns:
        argparse.Namespace: Parsed argument namespace.
    """
    parser = argparse.ArgumentParser(
        description="Extract Unknown Words from JSONL File",
        formatter_class=argparse.RawTextHelpFormatter,
    )
    parser.add_argument(
        "--input_file",
        type=str,
        help="Input JSONL file containing unknown words",
    )
    parser.add_argument(
        "-o",
        "--output",
        type=str,
        default="unknown_words.json",
        help="Path to store the output JSON file (default: %(default)s)",
    )
    parser.add_argument(
        "-t",
        "--tsv-output",
        type=str,
        help="Path to store the output TSV file",
    )
    parser.add_argument(
        "-e",
        "--txt-output",
        type=str,
        help="Path to store the output TXT file",
    )
    parser.add_argument(
        "--min-freq",
        type=int,
        default=2,
        help=(
            "Minimum frequency for words to be included in the TXT file (default:"
            " %(default)s)"
        ),
    )
    parser.add_argument(
        "-l",
        "--language",
        type=str,
        required=True,
        help="Language for which the statistics should be collected",
    )
    parser.add_argument(
        "--log-level",
        default="INFO",
        choices=["DEBUG", "INFO", "WARNING", "ERROR"],
        help="Logging level (default: INFO)",
    )
    parser.add_argument("--log-file", type=str, help="Log file path")
    parser.add_argument(
        "--s3-prefix",
        type=str,
        help="S3 path prefix (s3://BUCKET/PREFIX) to read JSONL.bz2 files",
    )
    return parser.parse_args(args)


def main(args: Optional[Sequence[str]] = None) -> None:
    """Main function to run the unknown words extraction process.

    Args:
        args (Optional[Sequence[str]]): Command-line arguments.
    """

    if args is None:
        args = sys.argv[1:]
    options = parse_arguments(args)

    handlers = [logging.StreamHandler()]
    if options.log_file:
        handlers.append(SmartFileHandler(options.log_file, mode="w"))
    logging.basicConfig(
        level=options.log_level,
        format="%(asctime)-15s %(filename)s:%(lineno)d %(levelname)s: %(message)s",
        handlers=handlers,
        force=True,
    )

    logging.info(f"Processing input file: {options.input_file}")
    if options.s3_prefix:
        match = re.match(r"s3://([^/]+)/(.+)", options.s3_prefix)
        if not match:
            logging.error("Invalid S3 prefix format. Expected s3://BUCKET/PREFIX")
            sys.exit(1)
        bucket, prefix = match.groups()
        unknown_words = extract_unknown_words_from_s3(bucket, prefix, options.language)
    else:
        unknown_words = extract_unknown_words(options.input_file, options.language)

    # Output JSON file
    with open(options.output, "w", encoding="utf-8") as f:
        json.dump(unknown_words, f, ensure_ascii=False, indent=2)
    logging.info(f"Unknown words frequencies saved to {options.output}")

    # Output TSV file if specified
    if options.tsv_output:
        with open(options.tsv_output, "w", encoding="utf-8") as f:
            for word, freq in sorted(
                unknown_words.items(), key=lambda item: item[1], reverse=True
            ):
                f.write(f"{freq}\t{word}\n")
        logging.info(f"Unknown words frequencies saved to {options.tsv_output}")

    # Output TXT file if specified
    if options.txt_output:
        with open(options.txt_output, "w", encoding="utf-8") as f:
            for word, freq in sorted(
                unknown_words.items(), key=lambda item: item[1], reverse=True
            ):
                if freq >= options.min_freq:
                    f.write(f"{word.capitalize()}\n")
        logging.info(f"Words with minimum frequency saved to {options.txt_output}")


if __name__ == "__main__":
    main()
