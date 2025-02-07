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
import json
import logging
from typing import Dict, Any, Optional, Sequence, Set, List
import re
import unicodedata
from smart_open import open as smart_open
from pybloomfilter import BloomFilter
import sys


# New: Define SmartFileHandler at module level
class SmartFileHandler(logging.FileHandler):
    def _open(self) -> any:
        """Open the log file using smart_open and return a file-like object."""
        return smart_open(self.baseFilename, self.mode, encoding="utf-8")


# Compile regexes once for efficiency
PUNCT_RE: re.Pattern = re.compile(
    r"""
        [
        „|•<>!'"#%&\x27        # Quotes and general punctuation
        `()*,-./:;?@           # Basic ASCII punctuation
        [\\~\]_{}              # Brackets and special characters
        \xa1\xab\xb7\xbb\xbf   # Unicode punctuation (¡«·»¿)
        —^'                    # Em dash, caret, apostrophe
        ¦§£=                   # Special symbols (broken bar, section, pound, equals)
        ]
    """,
    re.VERBOSE,
)

DIGIT_RE: re.Pattern = re.compile(r"\d")


def delete_punctuation(s: str) -> str:
    """Remove punctuation from the input string s.

    Args:
        s (str): Input string.

    Returns:
        str: String with punctuation replaced by spaces.
    """
    return PUNCT_RE.sub(" ", s)


# Modified: Remove unused 'options' parameter.
def subtokens(w: str) -> List[str]:
    """Normalize and tokenize a word.

    Args:
        w (str): Input word.

    Returns:
        List[str]: List of normalized subtokens.
    """
    w = unicodedata.normalize("NFKC", w)
    w = DIGIT_RE.sub("0", w)
    w = delete_punctuation(w)
    return w.split()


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


class BloomFilterProcessor(object):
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
    ) -> None:
        self.input_files = input_files
        self.bloom_path = bloom_path
        self.fp_probability = fp_probability
        self.words_set: Set[str] = set()
        self.exclude_set: Set[str] = set()
        self.bf: Optional[BloomFilter] = None
        self.config = config or {}
        self.log_level = log_level
        self.log_file = log_file
        self.min_frequency = min_frequency
        self.setup_logging()

    def setup_logging(self) -> None:
        """Configure logging with stream and optional file handlers."""
        handlers = [logging.StreamHandler()]
        if self.log_file:
            handlers.append(SmartFileHandler(self.log_file, mode="w"))
        logging.basicConfig(
            level=self.log_level,
            format="%(asctime)s %(levelname)s: %(message)s",
            handlers=handlers,
            force=True,
        )

    def process_file(self, path: str) -> None:
        """Process an input file and update the word or exclude sets accordingly."""
        logging.info(f"Processing file: {path}")
        # Determine effective filename for extension checking.
        effective_path = get_effective_filename(path)
        with smart_open(path, "r", encoding="utf-8") as f:
            for line in f:
                if line.startswith("##"):
                    continue
                line_clean = line.rstrip().lower()
                parts = line_clean.split("\t")

                # Frequency file processing:
                if effective_path.endswith(".freq.tsv"):
                    if len(parts) == 2 and parts[0].isdigit():
                        if int(parts[0]) < self.min_frequency:
                            continue
                        word = parts[1]
                    else:
                        logging.warning(
                            f"Skipping invalid line in frequency file {path}:"
                            f" {line.strip()}"
                        )
                        continue
                else:
                    word = line_clean

                # Process nonword files: update exclude_set. Else filter tokens.
                if effective_path.endswith(".nw.txt"):
                    self.exclude_set.update(subtokens(word))
                else:
                    tokens = subtokens(word)
                    filtered_tokens = [t for t in tokens if t not in self.exclude_set]
                    self.words_set.update(filtered_tokens)

    def run(self) -> None:
        """Run the bloom filter creation process."""
        logging.info("Starting Bloom Filter creation...")
        if not self.input_files:
            raise ValueError("No input files provided.")

        # Sort input files by checking effective filename (strip .gz or .bz2 suffix if needed)
        sorted_files = sorted(
            self.input_files,
            key=lambda f: 0 if get_effective_filename(f).endswith(".nw.txt") else 1,
        )

        for file in sorted_files:
            self.process_file(file)
        # The difference_update is kept as an extra safeguard.
        if self.exclude_set:
            before = len(self.words_set)
            self.words_set.difference_update(self.exclude_set)
            after = len(self.words_set)
            logging.info(
                "Excluded %d words from bloom filter (words removed: %d)",
                len(self.exclude_set),
                before - after,
            )
        count_estimate = len(self.words_set)
        logging.info(f"Estimated word count: {count_estimate}")
        self.bf = BloomFilter(count_estimate, self.fp_probability, self.bloom_path)
        for w in self.words_set:
            self.bf.add(w)
        logging.info(f"Bloom Filter created and saved to {self.bloom_path}")


def parse_arguments(args: Optional[Sequence[str]] = None) -> argparse.Namespace:
    """Parse command-line arguments.

    Args:
        args (Optional[Sequence[str]]): Command-line arguments.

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
        help="Path to store the bloom filter (default: wdict.bloom)",
    )
    parser.add_argument(
        "-p",
        "--probability",
        type=float,
        dest="fp_probability",
        default=0.001,
        help="Desired false positive probability (default: 0.001)",
    )
    parser.add_argument(
        "--log-level",
        default="INFO",
        choices=["DEBUG", "INFO", "WARNING", "ERROR"],
        help="Logging level (default: INFO)",
    )
    parser.add_argument("-l", "--log-file", type=str, help="Log file path")
    parser.add_argument("--config", type=str, help="JSON configuration file")
    parser.add_argument(
        "--min-frequency",
        type=int,
        default=2,
        help="Minimum frequency count to include an item (default: 2)",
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
        with smart_open(config_path) as f:
            config = json.load(f)
        logging.info("Configuration loaded from %s", config_path)
    return config


def main(args: Optional[Sequence[str]] = None) -> None:
    """Main function to run the Bloom Filter creation process.

    Args:
        args (Optional[Sequence[str]]): Command-line arguments.
    """
    if args is None:
        args = sys.argv[1:]
    options = parse_arguments(args)
    config = load_configuration(options.config)
    processor = BloomFilterProcessor(
        input_files=options.input_files,
        bloom_path=options.bloom_path,
        fp_probability=options.fp_probability,
        config=config,
        log_level=options.log_level,
        log_file=options.log_file,
        min_frequency=options.min_frequency,
    )
    processor.run()


if __name__ == "__main__":
    main()
