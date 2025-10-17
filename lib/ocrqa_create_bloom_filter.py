#!/usr/bin/env python3
"""
OCR Quality Assurance Bloom Filter Generator

This script generates Bloom Filter files for OCR Quality Assurance (QA) by processing
word frequency files and real-word lexicon files. The resulting Bloom Filter enables
rapid word verification in OCR post-processing workflows.

Features:
- Processes frequency files (tab-separated: count<tab>word), real-word lexicon files, and exclude-word files.
- Handles multiple input files simultaneously.
- Supports compressed input files with extensions .gz and .bz2.
- Applies Unicode normalization (NFKC) to ensure consistent character representation.
- Normalizes text by converting all digits to '0' and removing punctuation.
- Supports cloud storage through smart_open library.
- Configurable false positive probability for the Bloom Filter.
- Comprehensive logging with multiple output options.
- New Options:
    • --min-frequency: Minimum frequency count to include an item (default: 2).
    • Files with the suffix ".nw.txt" are explicitly processed to extract words that
      should never be added to the Bloom Filter.

Usage:
    python ocrqa_create_bloom_filter.py [-h] [-o OUTPUT] [-p PROB] [--log-level LEVEL]
                                          [-l LOG_FILE] [--config CONFIG]
                                          [--min-frequency MIN_FREQ]
                                          input_files [input_files ...]

Input Formats:
    Frequency files: <count>\t<word> (must end with .freq.tsv)
    Real-word files: <word> (one per line, lines starting with '##' are ignored)
    Exclude-word files: <word> (one per line, words to exclude, must end with .nw.txt)
    Compressed files: supported with extensions .gz and .bz2

Example:
    python ocrqa_create_bloom_filter.py -o lexicon.bloom -p 0.001 freq.freq.tsv words.rw.txt

Dependencies:
    - pybloomfilter: Space-efficient probabilistic data structure
    - smart_open: Flexible file handling (local/cloud storage)
    - unicodedata: Unicode character normalization

Note:
    The Bloom Filter's size and accuracy are determined by the input vocabulary size
    and the specified false positive probability. Lower probabilities result in
    larger filter sizes but fewer false positives.
"""

import argparse
import collections
import json
import logging
import sys
from typing import Dict, Any, Optional, Sequence, Set, List

from dotenv import load_dotenv
from smart_open import open as smart_open
from pybloomfilter import BloomFilter

from impresso_cookbook import (  # type: ignore
    get_s3_client,
    get_timestamp,
    setup_logging,
    get_transport_params,
)
from ocrqa_normalization import subtokens

# Needed to load environment variables for S3 credentials
load_dotenv()

log = logging.getLogger(__name__)


def get_effective_filename(filename: str) -> str:
    """
    Returns the filename without the .gz or .bz2 suffix, if present.
    """
    if filename.endswith(".gz"):
        return filename[:-3]
    elif filename.endswith(".bz2"):
        return filename[:-4]
    else:
        return filename


class BloomFilterProcessor:
    """
    Processor class to create a Bloom Filter from frequency and real-word files.

    Attributes:
        input_files (Sequence[str]): List of input file paths.
        bloom_path (str): Path to store the bloom filter.
        fp_probability (float): Desired false positive probability.
        min_frequency (int): Minimum frequency to include an item.
        words_set (Set[str]): Set of words to be added.
        exclude_set (Set[str]): Set of words from *.nw.txt files.
    """

    def __init__(
        self,
        input_files: Sequence[str],
        bloom_path: str = "wdict.bloom",
        fp_probability: float = 0.001,
        config: Optional[Dict[str, Any]] = None,
        log_level: str = "INFO",
        log_file: Optional[str] = None,
        min_frequency: int = 2,
        single_char_min_frequency: int = 500,
        frequency_threshold_mode: str = "adaptive",
        adaptive_base_freq: float = 500.0,
        adaptive_exponent: float = 2.0,
        git_version: Optional[str] = None,
        diagnose_bloom: bool = False,
    ) -> None:
        self.input_files = input_files
        self.bloom_path = bloom_path
        self.fp_probability = fp_probability
        self.words_set: Set[str] = set()
        self.exclude_set: Set[str] = set()
        self.low_freq_excluded: Set[str] = set()
        self.bf: Optional[BloomFilter] = None
        self.config = config or {}
        self.log_level = log_level
        self.log_file = log_file
        self.min_frequency = min_frequency
        self.single_char_min_frequency = single_char_min_frequency
        self.frequency_threshold_mode = frequency_threshold_mode
        self.adaptive_base_freq = adaptive_base_freq
        self.adaptive_exponent = adaptive_exponent
        self.git_version = git_version
        self.diagnose_bloom = diagnose_bloom
        self.stats: Dict[str, int] = collections.defaultdict(int)

        # Configure the module-specific logger
        setup_logging(self.log_level, self.log_file, logger=log)

        # Initialize S3 client and timestamp
        self.s3_client = get_s3_client()
        self.timestamp = get_timestamp()

        if self.git_version:
            log.info(f"Git version: {self.git_version}")

        log.info(f"Frequency threshold mode: {self.frequency_threshold_mode}")
        if self.frequency_threshold_mode == "adaptive":
            log.info(
                f"Adaptive parameters: base_freq={self.adaptive_base_freq},"
                f" exponent={self.adaptive_exponent}, min={self.min_frequency}"
            )

    def get_frequency_threshold(self, word_length: int) -> int:
        """
        Calculate the minimum frequency threshold for a word based on its length.

        Implements an adaptive threshold based on linguistic principles:
        - Shorter words require higher frequency (more common, but OCR errors likely)
        - Longer words require lower frequency (less common, OCR errors unlikely)
        - Uses power-law decay: threshold = max(min_freq, base_freq / length^exponent)

        Args:
            word_length (int): Length of the word in characters

        Returns:
            int: Minimum frequency threshold for this word length

        Examples:
            With defaults for Wikipedia-size corpora
            (base_freq=500, exponent=2.0, min_freq=2):
            - Length 1: threshold = 500
            - Length 2: threshold = 125
            - Length 3: threshold = 55
            - Length 4: threshold = 31
            - Length 5: threshold = 20
            - Length 6: threshold = 13
            - Length 7: threshold = 10
            - Length 8: threshold = 7
            - Length 9: threshold = 6
            - Length 10: threshold = 5
            - Length 11: threshold = 4
            - Length 12: threshold = 3
            - Length 15+: threshold = 2
        """
        if self.frequency_threshold_mode == "legacy":
            # Original binary approach
            if word_length == 1:
                return self.single_char_min_frequency
            else:
                return self.min_frequency
        elif self.frequency_threshold_mode == "adaptive":
            # Power-law decay: threshold decreases with word length
            if word_length <= 0:
                return self.single_char_min_frequency
            threshold = self.adaptive_base_freq / (word_length**self.adaptive_exponent)
            return max(self.min_frequency, int(threshold))
        else:
            raise ValueError(
                f"Unknown frequency threshold mode: {self.frequency_threshold_mode}"
            )

    def process_frequency_file(self, path: str) -> None:
        """Process a frequency file and update the word set accordingly."""
        log.info(f"Processing frequency file: {path}")
        try:
            with smart_open(
                path, "r", encoding="utf-8", transport_params=get_transport_params(path)
            ) as f:
                for line in f:
                    if line.startswith("##"):
                        continue
                    line_clean = line.rstrip().lower()
                    parts = line_clean.split("\t")
                    self.stats["freq_words_read"] += 1

                    if len(parts) == 2 and parts[0].isdigit():
                        word = parts[1]
                        word_len = len(word)
                        freq_count = int(parts[0])
                        threshold = self.get_frequency_threshold(word_len)

                        if freq_count < threshold:
                            if word_len == 1:
                                self.stats["single_char_words_filtered"] += 1
                            else:
                                self.stats["freq_words_filtered"] += 1
                            tokens = subtokens(word)
                            self.low_freq_excluded.update(tokens)
                            continue

                        self.stats["words_accepted"] += 1
                    else:
                        log.warning(
                            f"Skipping invalid line in frequency file {path}:"
                            f" {line.strip()}"
                        )
                        self.stats["invalid_lines_filtered"] += 1
                        continue

                    tokens = subtokens(word)
                    filtered_tokens = [t for t in tokens if t not in self.exclude_set]

                    self.words_set.update(filtered_tokens)
                    self.stats["subwords_accepted"] += len(filtered_tokens)
                    self.stats["subwords_filtered"] += len(tokens) - len(
                        filtered_tokens
                    )
                    self.stats["low_freq_excluded"] += len(self.low_freq_excluded)
        except Exception as e:
            log.error(f"Error processing frequency file {path}: {e}", exc_info=True)
            raise

    def process_nonword_file(self, path: str) -> None:
        """Process a nonword file and update the exclude set accordingly."""
        log.info(f"Processing nonword file: {path}")
        try:
            with smart_open(
                path, "r", encoding="utf-8", transport_params=get_transport_params(path)
            ) as f:
                for line in f:
                    if line.startswith("##"):
                        continue
                    line_clean = line.rstrip().lower()
                    self.stats["nonwords_read"] += 1

                    tokens = subtokens(line_clean)
                    log.info(f"Nonword tokens: {tokens}")
                    self.exclude_set.update(tokens)
                    self.stats["nonwords_count"] += len(tokens)
            log.info(
                f"Excluded {len(self.exclude_set)} words that should never be added"
            )
        except Exception as e:
            log.error(f"Error processing nonword file {path}: {e}", exc_info=True)
            raise

    def process_realword_file(self, path: str) -> None:
        """Process a real-word file and update the word set accordingly."""
        log.info(f"Processing real-word file: {path}")
        try:
            with smart_open(
                path, "r", encoding="utf-8", transport_params=get_transport_params(path)
            ) as f:
                for line in f:
                    if line.startswith("##"):
                        continue
                    line_clean = line.rstrip().lower()
                    self.stats["realwords_read"] += 1

                    tokens = subtokens(line_clean)
                    filtered_tokens = [t for t in tokens if t not in self.exclude_set]

                    self.words_set.update(filtered_tokens)
                    self.stats["realwords_accepted"] += len(filtered_tokens)
                    self.stats["realwords_nonwords_filtered"] += len(tokens) - len(
                        filtered_tokens
                    )
        except Exception as e:
            log.error(f"Error processing realword file {path}: {e}", exc_info=True)
            raise

    def process_file(self, path: str) -> None:
        """Process an input file and update the word or exclude sets accordingly."""
        effective_path = get_effective_filename(path)
        if effective_path.endswith(".freq.tsv"):
            self.process_frequency_file(path)
        elif effective_path.endswith(".nw.txt"):
            self.process_nonword_file(path)
        else:
            self.process_realword_file(path)

    def run(self) -> None:
        """Run the bloom filter creation process."""
        try:
            log.info("Starting Bloom Filter creation...")
            if not self.input_files:
                raise ValueError("No input files provided.")

            # Sort input files: process .nw.txt files first
            # (strip .gz or .bz2 suffix if needed for checking)
            sorted_files = sorted(
                self.input_files,
                key=lambda f: 0 if get_effective_filename(f).endswith(".nw.txt") else 1,
            )

            for file in sorted_files:
                self.process_file(file)

            # Remove low-frequency word parts that come from high-frequency words
            log.info(
                "low_freq_excluded before removing parts from high-frequency words:"
                f" {len(self.low_freq_excluded)}"
            )
            for w in self.words_set:
                if w in self.low_freq_excluded:
                    self.low_freq_excluded.remove(w)
            self.stats["low_freq_excluded"] = len(self.low_freq_excluded)
            log.info(
                "low_freq_excluded after removing parts from high-frequency words:"
                f" {len(self.low_freq_excluded)}"
            )
            log.info("Lexical processing complete.")

            for k in self.stats:
                if k in self.stats:
                    log.info(f"  - {k}: {self.stats[k]}")

            count_estimate = len(self.words_set)
            log.info(f"Estimated word count: {count_estimate}")
            self.bf = BloomFilter(count_estimate, self.fp_probability, self.bloom_path)
            for w in self.words_set:
                self.bf.add(w)
            log.info(f"Bloom Filter created and saved to {self.bloom_path}")

            if self.diagnose_bloom:
                self.diagnose_bloom_filter()

        except Exception as e:
            log.error(f"Error during bloom filter creation: {e}", exc_info=True)
            sys.exit(1)

    def diagnose_bloom_filter(self) -> None:
        """Test the bloom filter against excluded and known words."""
        if self.bf is None:
            log.warning("Bloom filter not initialized. Skipping diagnosis.")
            return

        excluded_false_positives = 0
        for word in self.exclude_set:
            if word in self.bf:
                excluded_false_positives += 1
                log.warning(
                    f"Excluded word '{word}' found in bloom filter (false positive)"
                )

        known_absent = 0
        for word in self.words_set:
            if word not in self.bf:
                known_absent += 1
                log.warning(f"Known word '{word}' not found in bloom filter")

        log.info("Diagnosis Results:")
        log.info(f"  - Excluded words in bloom filter: {excluded_false_positives}")
        log.info(f"  - Known words not in bloom filter: {known_absent}")

        freq_excluded_false_positives = 0
        for word in self.low_freq_excluded:
            if word in self.bf:
                freq_excluded_false_positives += 1

        log.info(
            f"  - Low-frequency words in bloom filter: {freq_excluded_false_positives}"
        )
        # Calculate and log proportions
        if self.exclude_set:
            excluded_fp_proportion = excluded_false_positives / len(self.exclude_set)
            log.info(
                "  - Proportion of excluded words in bloom filter:"
                f" {excluded_fp_proportion:.8f}"
            )
        if self.words_set:
            known_absent_proportion = known_absent / len(self.words_set)
            log.info(
                "  - Proportion of known words not in bloom filter:"
                f" {known_absent_proportion:.8f}"
            )
        if self.low_freq_excluded:
            freq_excluded_fp_proportion = freq_excluded_false_positives / len(
                self.low_freq_excluded
            )
            log.info(
                "  - Proportion of low-frequency words in bloom filter:"
                f" {freq_excluded_fp_proportion:.8f}"
            )


def parse_arguments(args: Optional[List[str]] = None) -> argparse.Namespace:
    """Parse command-line arguments.

    Args:
        args (Optional[List[str]]): Command-line arguments.

    Returns:
        argparse.Namespace: Parsed argument namespace.
    """
    parser = argparse.ArgumentParser(
        description="Create Bloom Filter Files for OCR QA",
        formatter_class=argparse.RawTextHelpFormatter,
    )
    parser.add_argument(
        "input_files",
        nargs="+",
        type=str,
        help=(
            "Input files (frequency files have two tabulator-separated columns,"
            " frequency first, then the word; real word files have just one column and"
            " lines starting with '##' are ignored)"
        ),
    )
    parser.add_argument(
        "-o",
        "--output",
        type=str,
        dest="bloom_path",
        default="wdict.bloom",
        help="Path to store the bloom filter (default: %(default)s)",
    )
    parser.add_argument(
        "-p",
        "--probability",
        type=float,
        dest="fp_probability",
        default=0.001,
        help="Desired false positive probability (default: %(default)s)",
    )
    parser.add_argument(
        "--log-level",
        default="INFO",
        choices=["DEBUG", "INFO", "WARNING", "ERROR"],
        help="Logging level (default: %(default)s)",
    )
    parser.add_argument(
        "--log-file", dest="log_file", help="Write log to FILE", metavar="FILE"
    )
    parser.add_argument("--config", type=str, help="JSON configuration file")
    parser.add_argument(
        "--min-frequency",
        type=int,
        default=2,
        help=(
            "Minimum frequency count floor for very long words"
            " (default: %(default)s, decays to this for 15+ char words)"
        ),
    )
    parser.add_argument(
        "--single-char-min-frequency",
        type=int,
        default=500,
        help=(
            "Minimum frequency for single-char words in legacy mode"
            " (default: %(default)s for Wikipedia-size corpora)"
        ),
    )
    parser.add_argument(
        "--frequency-threshold-mode",
        type=str,
        default="adaptive",
        choices=["adaptive", "legacy"],
        help=(
            "Frequency threshold mode: 'adaptive' uses length-based power-law decay,"
            " 'legacy' uses binary single-char vs multi-char (default: %(default)s)"
        ),
    )
    parser.add_argument(
        "--adaptive-base-freq",
        type=float,
        default=500.0,
        help=(
            "Base frequency for adaptive mode power-law calculation"
            " (default: %(default)s for Wikipedia-size corpora)"
        ),
    )
    parser.add_argument(
        "--adaptive-exponent",
        type=float,
        default=2.0,
        help=(
            "Exponent for adaptive mode power-law decay; higher values = steeper"
            " decay (default: %(default)s, quadratic decay)"
        ),
    )
    parser.add_argument(
        "--adaptive-exponent",
        type=float,
        default=1.5,
        help=(
            "Exponent for adaptive mode power-law decay; higher values = steeper"
            " decay (default: %(default)s)"
        ),
    )
    parser.add_argument(
        "--diagnose-bloom",
        action="store_true",
        help="Test the bloom filter against excluded and known words",
    )
    parser.add_argument(
        "--git-version",
        type=str,
        help="Git version information to record in the log file",
    )
    return parser.parse_args(args)


def load_configuration(config_path: Optional[str]) -> Dict[str, Any]:
    """Load configuration from a JSON file.

    Args:
        config_path (Optional[str]): Path to the configuration file.

    Returns:
        Dict[str, Any]: Loaded configuration dictionary.
    """
    config: Dict[str, Any] = {}
    if config_path:
        with smart_open(
            config_path, transport_params=get_transport_params(config_path)
        ) as f:
            config = json.load(f)
        log.info("Configuration loaded from %s", config_path)
    return config


def main(args: Optional[List[str]] = None) -> None:
    """Main function to run the Bloom Filter creation process.

    Args:
        args (Optional[List[str]]): Command-line arguments.
    """
    options: argparse.Namespace = parse_arguments(args)

    config = load_configuration(options.config)
    processor: BloomFilterProcessor = BloomFilterProcessor(
        input_files=options.input_files,
        bloom_path=options.bloom_path,
        fp_probability=options.fp_probability,
        config=config,
        log_level=options.log_level,
        log_file=options.log_file,
        min_frequency=options.min_frequency,
        single_char_min_frequency=options.single_char_min_frequency,
        frequency_threshold_mode=options.frequency_threshold_mode,
        adaptive_base_freq=options.adaptive_base_freq,
        adaptive_exponent=options.adaptive_exponent,
        git_version=options.git_version,
        diagnose_bloom=options.diagnose_bloom,
    )

    # Log the parsed options after logger is configured
    log.info("%s", options)

    processor.run()


if __name__ == "__main__":
    try:
        main()
    except Exception as e:
        log.error(f"Processing error: {e}", exc_info=True)
        sys.exit(2)
