#!/usr/bin/env python3
"""
OCR Quality Assurance Bloom Filter Generator

This script generates Bloom Filter dictionaries for OCR Quality Assurance by processing
word frequency files from Wikipedia dumps and curated lexicon files. The resulting
Bloom Filters enable efficient word verification in OCR post-processing workflows.

Key Features
------------
- **Multi-source processing**: Handles frequency files, real-word lexicons,
  and exclusion lists
- **Intelligent filtering**: Adaptive frequency thresholds based on word
  length (power-law decay)
- **Version-aware normalization**: Supports v1 (legacy) and v2 (OCR artifact
  isolation)
- **Language-specific handling**: Special support for Luxembourgish apostrophes
- **Compressed file support**: Reads .gz and .bz2 files transparently
- **Cloud storage**: Supports S3 and other cloud storage via smart_open
- **Comprehensive metadata**: Generates JSON metadata files documenting all parameters
- **Quality diagnostics**: Optional bloom filter validation against known/excluded words

Input File Formats
------------------
Frequency files (.freq.tsv):
    <count>\\t<word>
    Example:
        1000\\thello
        500\\tworld

Real-word files (.rw.txt):
    <word>
    One word per line (no tokenization, only normalization applied)
    Lines starting with ## are comments
    Example:
        ## Important words
        important
        mother-in-law
        it's

Non-word files (.nw.txt):
    <word>
    One word per line (no tokenization, only normalization applied)
    Words to exclude from the bloom filter
    Example:
        ## OCR errors
        iii
        rn

All formats support .gz and .bz2 compression.

Normalization Versions
----------------------
Version 1 (Legacy):
    All punctuation and special characters converted to spaces
    Example: "hello~world" → ['hello', 'world']
    Command: --version 1

Version 2 (Modern):
    OCR artifacts isolated as separate tokens
    Example: "hello~world" → ['hello', '~', 'world']
    Luxembourgish support: "ge'nt" → ["ge'nt"] (with --language lb)
    Command: --version 2

Note: The version parameter is an integer (1 or 2), not a semantic version.
Output filenames use semantic versions (e.g., v1.0.6, v2.0.0) for dictionary changes.

Frequency Thresholds
--------------------
Adaptive mode (recommended):
    threshold = max(min_frequency, adaptive_base_freq / word_length^exponent)
    
    Example with base_freq=2500, exponent=2.0, min_freq=2:
    - Length 1: threshold = 2500 (very aggressive)
    - Length 5: threshold = 100 (moderate)
    - Length 10: threshold = 25 (gentle)
    - Length 15+: threshold = 2 (floor)

Legacy mode:
    Binary threshold: single_char_min_frequency for length=1, min_frequency otherwise

Usage Examples
--------------
Build with v2 normalization for German:
    python ocrqa_create_bloom_filter.py \\
        --version 2.0.0 \\
        --frequency-threshold-mode adaptive \\
        --adaptive-base-freq 2500.0 \\
        --adaptive-exponent 2.0 \\
        -o de.bloom \\
        dewiki.freq.tsv.bz2 modern_spelling.rw.txt

Build for Luxembourgish with language-specific handling:
    python ocrqa_create_bloom_filter.py \\
        --version 2.0.0 \\
        --language lb \\
        --adaptive-base-freq 100.0 \\
        --adaptive-exponent 1.5 \\
        -o lb.bloom \\
        lbwiki.freq.tsv.bz2

With diagnostics and lexicon output:
    python ocrqa_create_bloom_filter.py \\
        --diagnose-bloom \\
        --log-lexicon output.lexicon.txt \\
        -o output.bloom \\
        frequency.freq.tsv words.rw.txt errors.nw.txt

Output Files
------------
For output path 'output.bloom', the following files are created:
- output.bloom: Binary bloom filter
- output.bloom.json: Metadata file with all configuration parameters
- output.bloom.log: Processing log (if --log-file specified)
- output.lexicon.txt: All accepted words (if --log-lexicon specified)

Dependencies
------------
- impresso-pipelines: Text normalization functions (ocrqa module)
- impresso-cookbook: Utilities for S3, logging, and configuration
- pybloomfilter: Space-efficient probabilistic data structure
- smart_open: Flexible file handling for local and cloud storage

Notes
-----
The Bloom Filter's size and false positive rate are determined by:
1. Input vocabulary size (number of unique words)
2. Specified false positive probability (--probability)

Lower probabilities result in larger filters but fewer false positives.
Typical values: 0.001 (0.1%), 0.00001 (0.001%)

See Also
--------
- CONTRIBUTING.md: Comprehensive development documentation
- configs/README.md: Configuration file documentation
- tests/README.md: Test suite documentation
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
from impresso_pipelines.ocrqa.ocrqa_pipeline import subtokens, normalize_text

# Needed to load environment variables for S3 credentials
load_dotenv()

log = logging.getLogger(__name__)


def get_effective_filename(filename: str) -> str:
    """
    Remove compression extension from filename.

    Args:
        filename: Path to a file, potentially with .gz or .bz2 extension

    Returns:
        Filename without compression extension

    Examples:
        >>> get_effective_filename("file.freq.tsv.bz2")
        'file.freq.tsv'
        >>> get_effective_filename("file.txt")
        'file.txt'
    """
    if filename.endswith(".gz"):
        return filename[:-3]
    elif filename.endswith(".bz2"):
        return filename[:-4]
    else:
        return filename


class BloomFilterProcessor:
    """
    Create Bloom Filters from lexicon sources with configurable filtering.

    This processor handles the complete workflow of bloom filter creation:
    1. Processes multiple input files (frequency, real-word, non-word)
    2. Applies version-specific normalization to all words
    3. Filters words based on adaptive frequency thresholds
    4. Excludes explicitly listed non-words
    5. Creates bloom filter with specified false positive rate
    6. Generates comprehensive metadata and optional diagnostics

    The processor uses intelligent frequency thresholds that account for word length:
    shorter words require higher frequencies (more common, but OCR errors likely),
    while longer words require lower frequencies (less common, OCR errors unlikely).

    Attributes:
        input_files: Paths to input files (.freq.tsv, .rw.txt, .nw.txt)
        bloom_path: Output path for the bloom filter file
        fp_probability: Target false positive probability (0.0-1.0)
        version: Normalization version (1 or 2)
        language: Optional language code for language-specific normalization
        frequency_threshold_mode: "adaptive" or "legacy" thresholding
        adaptive_base_freq: Base frequency for adaptive power-law calculation
        adaptive_exponent: Exponent for adaptive power-law decay
        min_frequency: Floor threshold for very long words
        words_set: Set of words to include in bloom filter
        exclude_set: Set of words explicitly excluded from bloom filter
        low_freq_excluded: Set of words excluded due to low frequency
        bf: The created BloomFilter object
        stats: Dictionary of processing statistics

    Example:
        >>> processor = BloomFilterProcessor(
        ...     input_files=["wiki.freq.tsv.bz2", "words.rw.txt"],
        ...     bloom_path="output.bloom",
        ...     version=2,
        ...     frequency_threshold_mode="adaptive",
        ...     adaptive_base_freq=2500.0,
        ...     adaptive_exponent=2.0
        ... )
        >>> processor.run()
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
        log_lexicon: Optional[str] = None,
        version: int = 2,
        language: Optional[str] = None,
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
        self.log_lexicon = log_lexicon
        self.version = version
        self.language = language
        self.stats: Dict[str, int] = collections.defaultdict(int)

        # Configure the module-specific logger
        setup_logging(self.log_level, self.log_file, logger=log)

        # Initialize S3 client and timestamp
        self.s3_client = get_s3_client()
        self.timestamp = get_timestamp()

        if self.git_version:
            log.info(f"Git version: {self.git_version}")

        log.info(f"Using normalization version: {self.version}")
        if self.language:
            log.info(f"Language-specific handling: {self.language}")

        log.info(f"Frequency threshold mode: {self.frequency_threshold_mode}")
        if self.frequency_threshold_mode == "adaptive":
            log.info(
                f"Adaptive parameters: base_freq={self.adaptive_base_freq},"
                f" exponent={self.adaptive_exponent}, min={self.min_frequency}"
            )

        # Create cached threshold function for performance
        # (avoid recomputing for same word lengths millions of times)
        self._threshold_cache: Dict[int, int] = {}

    def get_frequency_threshold(self, word_length: int) -> int:
        """
        Calculate the minimum frequency threshold for a word based on its length.

        Implements an adaptive threshold based on linguistic principles:
        - Shorter words require higher frequency (more common, but OCR errors likely)
        - Longer words require lower frequency (less common, OCR errors unlikely)
        - Uses power-law decay: threshold = max(min_freq, base_freq / length^exponent)

        Results are cached to avoid recomputing for same word lengths.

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
        # Check cache first
        if word_length in self._threshold_cache:
            return self._threshold_cache[word_length]

        # Compute threshold
        if self.frequency_threshold_mode == "legacy":
            # Original binary approach
            if word_length == 1:
                threshold = self.single_char_min_frequency
            else:
                threshold = self.min_frequency
        elif self.frequency_threshold_mode == "adaptive":
            # Power-law decay: threshold decreases with word length
            if word_length <= 0:
                threshold = self.single_char_min_frequency
            else:
                threshold_float = self.adaptive_base_freq / (
                    word_length**self.adaptive_exponent
                )
                threshold = max(self.min_frequency, int(threshold_float))
        else:
            raise ValueError(
                f"Unknown frequency threshold mode: {self.frequency_threshold_mode}"
            )

        # Cache and return
        self._threshold_cache[word_length] = threshold
        log.info(f"Frequency threshold for word length {word_length}: {threshold}")
        return threshold

    def process_frequency_file(self, path: str) -> None:
        """
        Process a frequency file and filter words based on length-adaptive thresholds.

        Frequency files contain tab-separated <count>\\t<word> pairs. Words are
        normalized and tokenized, then filtered based on their frequency count
        and length. Words with frequency below the threshold for their length
        are excluded.

        Args:
            path: Path to frequency file (.freq.tsv), optionally compressed

        Raises:
            Exception: If file cannot be read or contains invalid format

        Side Effects:
            - Updates self.words_set with accepted words
            - Updates self.exclude_set with words from exclusion list
            - Updates self.low_freq_excluded with filtered low-frequency words
            - Updates self.stats with processing counts
            - Logs warnings for invalid lines
        """
        log.info(f"Processing frequency file: {path}")
        try:
            with smart_open(
                path, "r", encoding="utf-8", transport_params=get_transport_params(path)
            ) as f:
                for line in f:
                    # Skip comment lines
                    if line.startswith("##"):
                        continue

                    line_clean = line.rstrip().lower()
                    parts = line_clean.split("\t")
                    self.stats["freq_words_read"] += 1

                    # Validate format: must be <count>\t<word>
                    if len(parts) == 2 and parts[0].isdigit():
                        word = parts[1]
                        word_len = len(word)
                        freq_count = int(parts[0])
                        threshold = self.get_frequency_threshold(word_len)

                        # Filter words below length-based threshold
                        if freq_count < threshold:
                            if word_len == 1:
                                self.stats["single_char_words_filtered"] += 1
                            else:
                                self.stats["freq_words_filtered"] += 1
                            tokens = subtokens(
                                word, version=str(self.version), language=self.language
                            )
                            self.low_freq_excluded.update(tokens)
                            continue

                        self.stats["words_accepted"] += 1
                    else:
                        # Log invalid format but continue processing
                        log.warning(
                            f"Skipping invalid line in frequency file {path}: "
                            f"'{line.strip()}' (expected format: <count>\\t<word>)"
                        )
                        self.stats["invalid_lines_filtered"] += 1
                        continue

                    # Normalize and tokenize word
                    tokens = subtokens(
                        word, version=str(self.version), language=self.language
                    )

                    # Apply exclusion list
                    filtered_tokens = [t for t in tokens if t not in self.exclude_set]

                    # Update word set and statistics
                    self.words_set.update(filtered_tokens)
                    self.stats["subwords_accepted"] += len(filtered_tokens)
                    self.stats["subwords_filtered"] += len(tokens) - len(
                        filtered_tokens
                    )
                    self.stats["low_freq_excluded"] = len(self.low_freq_excluded)
        except Exception as e:
            log.error(f"Error processing frequency file {path}: {e}", exc_info=True)
            raise

    def process_nonword_file(self, path: str) -> None:
        """
        Process a non-word file to build the exclusion list.

        Non-word files (.nw.txt) contain words that should never be included
        in the bloom filter, typically OCR errors and artifacts that should
        be filtered out. Lines starting with ## are treated as comments.

        Like real-word files, non-word files are NOT tokenized - each line
        is treated as a single word that is only normalized. This gives curators
        control over exactly what to exclude.

        Args:
            path: Path to non-word file (.nw.txt), optionally compressed

        Raises:
            Exception: If file cannot be read

        Side Effects:
            - Updates self.exclude_set with normalized words from file
            - Updates self.stats with processing counts
        """
        log.info(f"Processing nonword file: {path}")
        try:
            with smart_open(
                path, "r", encoding="utf-8", transport_params=get_transport_params(path)
            ) as f:
                for line in f:
                    # Skip comment lines
                    if line.startswith("##"):
                        continue

                    line_clean = line.rstrip().lower()
                    self.stats["nonwords_read"] += 1

                    entries = self._lexicon_entries(line_clean)
                    if not entries:
                        continue

                    # Add to exclusion set
                    self.exclude_set.update(entries)
                    self.stats["nonwords_count"] += len(entries)

            log.info(
                f"Exclusion list built: {len(self.exclude_set)} words "
                "will be filtered from bloom filter"
            )
        except Exception as e:
            log.error(f"Error processing nonword file {path}: {e}", exc_info=True)
            raise

    def _lexicon_entries(self, line: str) -> List[str]:
        """
        Turn one curated lexicon line (.nw.txt / .rw.txt) into filter entries.

        v2: the line is normalized only and becomes one entry, so curators
        control tokenization (one line = one entry).
        v1: the v1 consumer splits normalized text on whitespace (punctuation
        becomes spaces), so lines are split the same way, as before v2.
        """
        if str(self.version) == "1":
            return subtokens(line, version="1", language=self.language)
        normalized = normalize_text(
            line, version=str(self.version), language=self.language
        )
        return [normalized] if normalized else []

    def process_realword_file(self, path: str) -> None:
        """
        Process a real-word file to add curated vocabulary.

        Real-word files (.rw.txt) contain one word per line, representing
        curated vocabulary that should always be included regardless of
        frequency. Lines starting with ## are treated as comments.

        Unlike frequency files, real-word files are NOT tokenized - each line
        is treated as a single word that is only normalized (apostrophe/hyphen
        variants converted to ASCII, digits to '0'). This gives curators full
        control: to include "it's" as one token, put it on one line; to include
        "it" and "'s" separately, put them on separate lines.

        Args:
            path: Path to real-word file (.rw.txt), optionally compressed

        Raises:
            Exception: If file cannot be read

        Side Effects:
            - Updates self.words_set with normalized words from file
            - Updates self.stats with processing counts
            - Respects exclusion list (words in exclude_set are filtered out)
        """
        log.info(f"Processing real-word file: {path}")
        try:
            with smart_open(
                path, "r", encoding="utf-8", transport_params=get_transport_params(path)
            ) as f:
                for line in f:
                    # Skip comment lines
                    if line.startswith("##"):
                        continue

                    line_clean = line.rstrip().lower()
                    self.stats["realwords_read"] += 1

                    for normalized_word in self._lexicon_entries(line_clean):
                        # Apply exclusion list
                        if normalized_word not in self.exclude_set:
                            self.words_set.add(normalized_word)
                            self.stats["realwords_accepted"] += 1
                        else:
                            self.stats["realwords_nonwords_filtered"] += 1
        except Exception as e:
            log.error(f"Error processing realword file {path}: {e}", exc_info=True)
            raise

    def process_file(self, path: str) -> None:
        """
        Route file to appropriate processor based on file extension.

        Determines file type from extension (after removing .gz/.bz2 if present):
        - .freq.tsv: Frequency file with <count>\\t<word> format (tokenized)
        - .nw.txt: Non-word exclusion list (normalized only, NOT tokenized)
        - Other: Real-word lexicon file (normalized only, NOT tokenized)

        Args:
            path: Path to input file, optionally compressed
        """
        effective_path = get_effective_filename(path)
        if effective_path.endswith(".freq.tsv"):
            self.process_frequency_file(path)
        elif effective_path.endswith(".nw.txt"):
            self.process_nonword_file(path)
        else:
            self.process_realword_file(path)

    def run(self) -> None:
        """
        Execute the complete bloom filter creation workflow.

        Processing steps:
        1. Sort input files (non-word files first for proper exclusion)
        2. Process each file according to its type
        3. Clean up low-frequency exclusions (remove if part of high-frequency word)
        4. Create bloom filter with collected vocabulary
        5. Generate metadata JSON file
        6. Optionally write lexicon text file
        7. Optionally run diagnostic validation

        Raises:
            ValueError: If no input files provided
            Exception: If any processing step fails

        Side Effects:
            - Creates bloom filter file at self.bloom_path
            - Creates metadata JSON file at self.bloom_path + ".json"
            - Optionally creates lexicon file if self.log_lexicon specified
            - Logs comprehensive processing statistics
            - Exits with status 1 on error
        """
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

            # Process all input files
            for file in sorted_files:
                self.process_file(file)

            # Clean up low-frequency exclusions: if a low-frequency token appears
            # as part of a high-frequency word, keep it (not truly low-frequency)
            log.info(
                "Low-frequency exclusions before cleanup: "
                f"{len(self.low_freq_excluded)} tokens"
            )
            for w in self.words_set:
                if w in self.low_freq_excluded:
                    self.low_freq_excluded.remove(w)
            self.stats["low_freq_excluded"] = len(self.low_freq_excluded)
            log.info(
                "Low-frequency exclusions after cleanup: "
                f"{len(self.low_freq_excluded)} tokens"
            )
            log.info("Lexical processing complete.")

            # Log comprehensive statistics
            log.info("Processing Statistics:")
            for key, value in sorted(self.stats.items()):
                log.info(f"  {key}: {value:,}")

            # Create bloom filter with optimal size
            count_estimate = len(self.words_set)
            log.info(
                f"Creating bloom filter with {count_estimate:,} unique words/tokens"
            )
            log.info(f"Target false positive probability: {self.fp_probability}")

            self.bf = BloomFilter(count_estimate, self.fp_probability, self.bloom_path)
            for w in self.words_set:
                self.bf.add(w)
            log.info(f"Bloom filter created successfully: {self.bloom_path}")

            # Write metadata JSON file
            self.write_metadata_file()

            # Write lexicon to file if requested
            if self.log_lexicon:
                self.write_lexicon_file()

            if self.diagnose_bloom:
                self.diagnose_bloom_filter()

        except Exception as e:
            log.error(f"Error during bloom filter creation: {e}", exc_info=True)
            sys.exit(1)

    def write_lexicon_file(self) -> None:
        """
        Write all accepted words to a text file for inspection.

        Creates a sorted list of all words included in the bloom filter,
        one word per line. Useful for debugging and manual inspection.

        Raises:
            Exception: If file cannot be written

        Side Effects:
            - Creates text file at self.log_lexicon path
            - Logs file creation and word count
        """
        if not self.log_lexicon:
            return
        try:
            log.info(f"Writing lexicon to {self.log_lexicon}...")
            with open(self.log_lexicon, "w", encoding="utf-8") as f:
                for word in sorted(self.words_set):
                    f.write(f"{word}\n")
            log.info(
                f"Lexicon written to {self.log_lexicon} ({len(self.words_set)} words)"
            )
        except Exception as e:
            log.error(
                f"Error writing lexicon file {self.log_lexicon}: {e}",
                exc_info=True,
            )
            raise

    def write_metadata_file(self) -> None:
        """
        Generate comprehensive metadata JSON file documenting bloom filter creation.

        The metadata file contains complete information for reproducibility:
        - Bloom filter configuration (path, false positive rate, word count)
        - Normalization settings (version, language)
        - Frequency threshold configuration (mode and parameters)
        - Input file list
        - Processing statistics
        - Creation timestamp
        - Optional git version and lexicon file path

        The metadata file is written to <bloom_path>.json

        Raises:
            Exception: If JSON file cannot be written

        Side Effects:
            - Creates JSON file at self.bloom_path + ".json"
            - Logs file creation
        """
        metadata_path = f"{self.bloom_path}.json"
        try:
            log.info(f"Writing metadata to {metadata_path}...")

            # Build frequency threshold configuration
            freq_threshold_config: Dict[str, Any] = {
                "mode": self.frequency_threshold_mode,
                "min_frequency": self.min_frequency,
            }

            # Add mode-specific parameters
            if self.frequency_threshold_mode == "adaptive":
                freq_threshold_config["adaptive_base_freq"] = self.adaptive_base_freq
                freq_threshold_config["adaptive_exponent"] = self.adaptive_exponent
            elif self.frequency_threshold_mode == "legacy":
                freq_threshold_config["single_char_min_frequency"] = (
                    self.single_char_min_frequency
                )

            # Build main metadata structure
            metadata: Dict[str, Any] = {
                "bloom_filter": {
                    "path": self.bloom_path,
                    "fp_probability": self.fp_probability,
                    "word_count": len(self.words_set),
                },
                "normalization": {
                    "version": self.version,
                    "language": self.language,
                },
                "frequency_threshold": freq_threshold_config,
                "input_files": self.input_files,
                "statistics": dict(self.stats),
                "created_at": self.timestamp,
            }

            # Add optional fields if present
            if self.git_version:
                metadata["git_version"] = self.git_version

            if self.log_lexicon:
                metadata["lexicon_file"] = self.log_lexicon

            # Write JSON file
            with open(metadata_path, "w", encoding="utf-8") as f:
                json.dump(metadata, f, indent=2, ensure_ascii=False)

            log.info(f"Metadata written to {metadata_path}")
        except Exception as e:
            log.error(
                f"Error writing metadata file {metadata_path}: {e}",
                exc_info=True,
            )
            raise

    def diagnose_bloom_filter(self) -> None:
        """
        Validate bloom filter quality by testing against known word sets.

        Performs three diagnostic tests:
        1. Checks for false positives: excluded words that appear in filter
        2. Checks for false negatives: known words missing from filter
        3. Checks for low-frequency false positives: filtered words in filter

        Logs detailed results including counts and proportions for each test.
        This helps validate that the bloom filter was created correctly and
        meets expected quality standards.

        Note:
            Some false positives are expected due to the probabilistic nature
            of bloom filters. The rate should match fp_probability.
            False negatives should be zero (bloom filters never have false negatives).

        Side Effects:
            - Logs warning for each unexpected word found
            - Logs summary statistics with counts and proportions
        """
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
    """
    Parse and validate command-line arguments.

    Sets up argument parser with comprehensive help text and validation.
    All arguments have sensible defaults suitable for Wikipedia-scale corpora.

    Args:
        args: Command-line arguments (defaults to sys.argv if None)

    Returns:
        Parsed and validated argument namespace

    Example:
        >>> args = parse_arguments(['--version', '2.0.0', 'wiki.freq.tsv'])
        >>> print(args.version)
        '2.0.0'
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
        "--diagnose-bloom",
        action="store_true",
        help="Test the bloom filter against excluded and known words",
    )
    parser.add_argument(
        "--git-version",
        type=str,
        help="Git version information to record in the log file",
    )
    parser.add_argument(
        "--log-lexicon",
        type=str,
        help="Write all accepted words to this file (one per line)",
        metavar="FILE",
    )
    parser.add_argument(
        "--version",
        type=int,
        default=2,
        choices=[1, 2],
        help=(
            "Normalization version (1 or 2). "
            "Version 1: all punctuation becomes spaces. "
            "Version 2: OCR artifacts isolated as separate tokens. "
            "(default: %(default)s)"
        ),
    )
    parser.add_argument(
        "--language",
        type=str,
        help=(
            "Language code (e.g., 'lb' for Luxembourgish). "
            "Used for language-specific normalization in v2+. "
            "Currently only affects Luxembourgish apostrophe handling."
        ),
    )
    return parser.parse_args(args)


def load_configuration(config_path: Optional[str]) -> Dict[str, Any]:
    """
    Load configuration from a JSON file.

    Supports both local and cloud storage paths via smart_open.
    Returns empty dictionary if no config path provided.

    Args:
        config_path: Path to JSON configuration file (local or S3)

    Returns:
        Configuration dictionary, or empty dict if config_path is None

    Raises:
        JSONDecodeError: If file contains invalid JSON
        Exception: If file cannot be read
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
    """
    Main entry point for bloom filter creation.

    Orchestrates the complete workflow:
    1. Parse command-line arguments
    2. Load optional JSON configuration
    3. Initialize BloomFilterProcessor with merged configuration
    4. Execute bloom filter creation

    Args:
        args: Command-line arguments (defaults to sys.argv if None)

    Side Effects:
        - Creates bloom filter and associated files
        - Logs to console and optionally to file
        - May exit with non-zero status on error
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
        log_lexicon=options.log_lexicon,
        version=options.version,
        language=options.language,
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
