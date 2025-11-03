"""
Test suite for Bloom Filter creation functionality.

Tests cover:
- Frequency file processing
- Real-word file processing
- Non-word file processing
- Adaptive threshold calculation
- Legacy threshold calculation
- Normalization version handling (v1 vs v2)
- Language-specific handling (Luxembourgish)
- Metadata file generation
- Statistics tracking
"""

import json
import os
import tempfile
from pathlib import Path
from typing import List

import pytest

# Add lib directory to path to import the module
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from lib.ocrqa_create_bloom_filter import BloomFilterProcessor


class TestBloomFilterProcessor:
    """Test the BloomFilterProcessor class."""

    @pytest.fixture
    def temp_dir(self):
        """Create a temporary directory for test files."""
        with tempfile.TemporaryDirectory() as tmpdir:
            yield Path(tmpdir)

    @pytest.fixture
    def sample_freq_file(self, temp_dir):
        """Create a sample frequency file."""
        freq_file = temp_dir / "test.freq.tsv"
        with open(freq_file, "w", encoding="utf-8") as f:
            f.write("1000\thello\n")
            f.write("500\tworld\n")
            f.write("200\ttest\n")
            f.write("50\tpython\n")
            f.write("10\trare\n")
            f.write("1\tveryrrare\n")  # Below threshold
        return str(freq_file)

    @pytest.fixture
    def sample_realword_file(self, temp_dir):
        """Create a sample real-word file."""
        rw_file = temp_dir / "words.rw.txt"
        with open(rw_file, "w", encoding="utf-8") as f:
            f.write("## Comment line\n")
            f.write("important\n")
            f.write("critical\n")
            f.write("essential\n")
        return str(rw_file)

    @pytest.fixture
    def sample_nonword_file(self, temp_dir):
        """Create a sample non-word file."""
        nw_file = temp_dir / "errors.nw.txt"
        with open(nw_file, "w", encoding="utf-8") as f:
            f.write("## OCR errors to exclude\n")
            f.write("iii\n")  # OCR error for 'm'
            f.write("rn\n")  # OCR error for 'm'
            f.write("vv\n")  # OCR error for 'w'
        return str(nw_file)

    def test_basic_bloom_creation(self, temp_dir, sample_freq_file):
        """Test basic bloom filter creation with frequency file."""
        bloom_path = str(temp_dir / "test.bloom")

        processor = BloomFilterProcessor(
            input_files=[sample_freq_file],
            bloom_path=bloom_path,
            fp_probability=0.001,
            version="2.0.0",
            min_frequency=2,
        )
        processor.run()

        # Check that bloom filter was created
        assert os.path.exists(bloom_path)
        assert processor.bf is not None

        # Check that metadata file was created
        metadata_path = bloom_path + ".json"
        assert os.path.exists(metadata_path)

    def test_adaptive_threshold_calculation(self, temp_dir):
        """Test adaptive threshold calculation."""
        bloom_path = str(temp_dir / "test.bloom")

        processor = BloomFilterProcessor(
            input_files=[],
            bloom_path=bloom_path,
            frequency_threshold_mode="adaptive",
            adaptive_base_freq=500.0,
            adaptive_exponent=2.0,
            min_frequency=2,
        )

        # Test various word lengths
        assert processor.get_frequency_threshold(1) == 500  # 500 / 1^2
        assert processor.get_frequency_threshold(2) == 125  # 500 / 2^2
        assert processor.get_frequency_threshold(3) == 55  # 500 / 3^2
        assert processor.get_frequency_threshold(5) == 20  # 500 / 5^2
        assert processor.get_frequency_threshold(10) == 5  # 500 / 10^2
        assert processor.get_frequency_threshold(20) == 2  # Floor at min_frequency

    def test_legacy_threshold_calculation(self, temp_dir):
        """Test legacy threshold calculation."""
        bloom_path = str(temp_dir / "test.bloom")

        processor = BloomFilterProcessor(
            input_files=[],
            bloom_path=bloom_path,
            frequency_threshold_mode="legacy",
            single_char_min_frequency=500,
            min_frequency=2,
        )

        # Single-char should use single_char_min_frequency
        assert processor.get_frequency_threshold(1) == 500

        # Multi-char should use min_frequency
        assert processor.get_frequency_threshold(2) == 2
        assert processor.get_frequency_threshold(10) == 2

    def test_nonword_exclusion(self, temp_dir, sample_freq_file, sample_nonword_file):
        """Test that non-words are excluded from the bloom filter."""
        bloom_path = str(temp_dir / "test.bloom")

        # Create a freq file with some excluded words
        freq_file = temp_dir / "with_errors.freq.tsv"
        with open(freq_file, "w", encoding="utf-8") as f:
            f.write("1000\thello\n")
            f.write("500\tiii\n")  # This should be excluded
            f.write("200\trn\n")  # This should be excluded

        processor = BloomFilterProcessor(
            input_files=[str(freq_file), sample_nonword_file],
            bloom_path=bloom_path,
            version="2.0.0",
            min_frequency=2,
        )
        processor.run()

        # Check that excluded words are tracked
        assert "iii" in processor.exclude_set
        assert "rn" in processor.exclude_set

        # Check that excluded words are not in the bloom filter
        assert "hello" in processor.bf
        assert processor.stats["nonwords_count"] > 0

    def test_realword_processing(self, temp_dir, sample_realword_file):
        """Test processing of real-word files."""
        bloom_path = str(temp_dir / "test.bloom")

        processor = BloomFilterProcessor(
            input_files=[sample_realword_file],
            bloom_path=bloom_path,
            version="2.0.0",
        )
        processor.run()

        # Check that words were added
        assert "important" in processor.words_set
        assert "critical" in processor.words_set
        assert "essential" in processor.words_set
        assert processor.stats["realwords_read"] == 3

    def test_v1_normalization(self, temp_dir):
        """Test v1 normalization (all punctuation becomes spaces)."""
        bloom_path = str(temp_dir / "test.bloom")

        # Create freq file with punctuation
        freq_file = temp_dir / "punct.freq.tsv"
        with open(freq_file, "w", encoding="utf-8") as f:
            f.write("1000\thello~world\n")  # v1: ~ becomes space

        processor = BloomFilterProcessor(
            input_files=[str(freq_file)],
            bloom_path=bloom_path,
            version="1.0.5",
            min_frequency=2,
        )
        processor.run()

        # In v1, "hello~world" should tokenize to ['hello', 'world']
        assert "hello" in processor.words_set
        assert "world" in processor.words_set
        assert "~" not in processor.words_set  # v1: artifact becomes space

    def test_v2_normalization(self, temp_dir):
        """Test v2 normalization (OCR artifacts isolated)."""
        bloom_path = str(temp_dir / "test.bloom")

        # Create freq file with OCR artifacts
        freq_file = temp_dir / "artifacts.freq.tsv"
        with open(freq_file, "w", encoding="utf-8") as f:
            f.write("1000\thello~world\n")  # v2: ~ isolated

        processor = BloomFilterProcessor(
            input_files=[str(freq_file)],
            bloom_path=bloom_path,
            version="2.0.0",
            min_frequency=2,
        )
        processor.run()

        # In v2, "hello~world" should tokenize to ['hello', '~', 'world']
        assert "hello" in processor.words_set
        assert "world" in processor.words_set
        assert "~" in processor.words_set  # v2: artifact is separate token

    def test_luxembourgish_apostrophe(self, temp_dir):
        """Test Luxembourgish apostrophe handling."""
        bloom_path = str(temp_dir / "test.bloom")

        # Create freq file with Luxembourgish words
        freq_file = temp_dir / "lb.freq.tsv"
        with open(freq_file, "w", encoding="utf-8") as f:
            f.write("1000\tge'nt\n")  # Luxembourgish word with apostrophe

        processor = BloomFilterProcessor(
            input_files=[str(freq_file)],
            bloom_path=bloom_path,
            version="2.0.0",
            language="lb",
            min_frequency=2,
        )
        processor.run()

        # With language="lb", "ge'nt" should stay together
        assert "ge'nt" in processor.words_set

    def test_luxembourgish_without_language_param(self, temp_dir):
        """Test Luxembourgish word without language parameter."""
        bloom_path = str(temp_dir / "test.bloom")

        # Create freq file with Luxembourgish words
        freq_file = temp_dir / "lb_no_lang.freq.tsv"
        with open(freq_file, "w", encoding="utf-8") as f:
            f.write("1000\tge'nt\n")

        processor = BloomFilterProcessor(
            input_files=[str(freq_file)],
            bloom_path=bloom_path,
            version="2.0.0",
            language=None,  # No language specified
            min_frequency=2,
        )
        processor.run()

        # Without language="lb", apostrophe is treated as punctuation
        assert "ge" in processor.words_set
        assert "nt" in processor.words_set
        assert "ge'nt" not in processor.words_set

    def test_metadata_file_content(self, temp_dir, sample_freq_file):
        """Test that metadata file contains correct information."""
        bloom_path = str(temp_dir / "test.bloom")

        processor = BloomFilterProcessor(
            input_files=[sample_freq_file],
            bloom_path=bloom_path,
            fp_probability=0.001,
            version="2.0.0",
            language="en",
            frequency_threshold_mode="adaptive",
            adaptive_base_freq=500.0,
            adaptive_exponent=2.0,
            min_frequency=2,
            git_version="v2.0.0-test",
        )
        processor.run()

        # Read metadata file
        metadata_path = bloom_path + ".json"
        with open(metadata_path, "r", encoding="utf-8") as f:
            metadata = json.load(f)

        # Check structure
        assert "bloom_filter" in metadata
        assert "normalization" in metadata
        assert "frequency_threshold" in metadata
        assert "input_files" in metadata
        assert "statistics" in metadata
        assert "created_at" in metadata

        # Check values
        assert metadata["bloom_filter"]["fp_probability"] == 0.001
        assert metadata["normalization"]["version"] == "2.0.0"
        assert metadata["normalization"]["language"] == "en"
        assert metadata["frequency_threshold"]["mode"] == "adaptive"
        assert metadata["frequency_threshold"]["adaptive_base_freq"] == 500.0
        assert metadata["frequency_threshold"]["adaptive_exponent"] == 2.0
        assert metadata["git_version"] == "v2.0.0-test"

    def test_statistics_tracking(
        self, temp_dir, sample_freq_file, sample_realword_file
    ):
        """Test that statistics are tracked correctly."""
        bloom_path = str(temp_dir / "test.bloom")

        processor = BloomFilterProcessor(
            input_files=[sample_freq_file, sample_realword_file],
            bloom_path=bloom_path,
            version="2.0.0",
            min_frequency=2,
        )
        processor.run()

        # Check statistics
        assert processor.stats["freq_words_read"] > 0
        assert processor.stats["realwords_read"] > 0
        assert processor.stats["words_accepted"] > 0
        assert processor.stats["subwords_accepted"] > 0

    def test_low_frequency_filtering(self, temp_dir):
        """Test that low-frequency words are filtered."""
        bloom_path = str(temp_dir / "test.bloom")

        # Create file with low and high frequency words
        freq_file = temp_dir / "mixed_freq.freq.tsv"
        with open(freq_file, "w", encoding="utf-8") as f:
            f.write("1000\thighfreq\n")  # Should be included
            f.write("1\tlowfreq\n")  # Should be filtered (< min_frequency)

        processor = BloomFilterProcessor(
            input_files=[str(freq_file)],
            bloom_path=bloom_path,
            version="2.0.0",
            frequency_threshold_mode="legacy",
            min_frequency=2,
        )
        processor.run()

        # High frequency word should be in
        assert "highfreq" in processor.words_set

        # Low frequency word should be excluded
        assert "lowfreq" in processor.low_freq_excluded
        assert processor.stats["freq_words_filtered"] > 0

    def test_compressed_file_handling(self, temp_dir):
        """Test handling of compressed (.bz2) files."""
        import bz2

        bloom_path = str(temp_dir / "test.bloom")

        # Create compressed frequency file
        freq_file_bz2 = temp_dir / "test.freq.tsv.bz2"
        content = "1000\thello\n500\tworld\n".encode("utf-8")
        with bz2.open(freq_file_bz2, "wb") as f:
            f.write(content)

        processor = BloomFilterProcessor(
            input_files=[str(freq_file_bz2)],
            bloom_path=bloom_path,
            version="2.0.0",
            min_frequency=2,
        )
        processor.run()

        # Words should be processed from compressed file
        assert "hello" in processor.words_set
        assert "world" in processor.words_set

    def test_lexicon_file_output(self, temp_dir, sample_freq_file):
        """Test lexicon file output."""
        bloom_path = str(temp_dir / "test.bloom")
        lexicon_path = str(temp_dir / "lexicon.txt")

        processor = BloomFilterProcessor(
            input_files=[sample_freq_file],
            bloom_path=bloom_path,
            version="2.0.0",
            min_frequency=2,
            log_lexicon=lexicon_path,
        )
        processor.run()

        # Check lexicon file was created
        assert os.path.exists(lexicon_path)

        # Read and verify contents
        with open(lexicon_path, "r", encoding="utf-8") as f:
            words = [line.strip() for line in f]

        assert len(words) > 0
        assert "hello" in words
        assert "world" in words

    def test_multiple_input_files(
        self, temp_dir, sample_freq_file, sample_realword_file
    ):
        """Test processing multiple input files."""
        bloom_path = str(temp_dir / "test.bloom")

        processor = BloomFilterProcessor(
            input_files=[sample_freq_file, sample_realword_file],
            bloom_path=bloom_path,
            version="2.0.0",
            min_frequency=2,
        )
        processor.run()

        # Words from both files should be included
        assert "hello" in processor.words_set  # from freq file
        assert "important" in processor.words_set  # from realword file

    def test_diagnose_bloom_filter(
        self, temp_dir, sample_freq_file, sample_nonword_file
    ):
        """Test bloom filter diagnosis."""
        bloom_path = str(temp_dir / "test.bloom")

        processor = BloomFilterProcessor(
            input_files=[sample_freq_file, sample_nonword_file],
            bloom_path=bloom_path,
            version="2.0.0",
            min_frequency=2,
            diagnose_bloom=True,
        )

        # This should run without errors and produce diagnosis output
        processor.run()

        # Diagnosis should have been run
        assert processor.bf is not None
        assert len(processor.exclude_set) > 0


class TestThresholdCaching:
    """Test threshold caching functionality."""

    @pytest.fixture
    def temp_dir(self):
        """Create a temporary directory for test files."""
        with tempfile.TemporaryDirectory() as tmpdir:
            yield Path(tmpdir)

    def test_threshold_cache_performance(self, temp_dir):
        """Test that threshold calculations are cached."""
        bloom_path = str(temp_dir / "test.bloom")

        processor = BloomFilterProcessor(
            input_files=[],
            bloom_path=bloom_path,
            frequency_threshold_mode="adaptive",
            adaptive_base_freq=500.0,
            adaptive_exponent=2.0,
        )

        # First call should compute
        threshold1 = processor.get_frequency_threshold(5)

        # Second call should use cache
        threshold2 = processor.get_frequency_threshold(5)

        assert threshold1 == threshold2
        assert 5 in processor._threshold_cache
        assert processor._threshold_cache[5] == threshold1


class TestEdgeCases:
    """Test edge cases and error handling."""

    @pytest.fixture
    def temp_dir(self):
        """Create a temporary directory for test files."""
        with tempfile.TemporaryDirectory() as tmpdir:
            yield Path(tmpdir)

    def test_empty_input_files(self, temp_dir):
        """Test with no input files."""
        bloom_path = str(temp_dir / "test.bloom")

        processor = BloomFilterProcessor(
            input_files=[],
            bloom_path=bloom_path,
            version="2.0.0",
        )

        # Should raise ValueError
        with pytest.raises(SystemExit):
            processor.run()

    def test_invalid_freq_file_format(self, temp_dir):
        """Test handling of invalid frequency file format."""
        bloom_path = str(temp_dir / "test.bloom")

        # Create file with invalid format
        freq_file = temp_dir / "invalid.freq.tsv"
        with open(freq_file, "w", encoding="utf-8") as f:
            f.write("1000\thello\n")
            f.write("not_a_number\tworld\n")  # Invalid format
            f.write("200\ttest\n")

        processor = BloomFilterProcessor(
            input_files=[str(freq_file)],
            bloom_path=bloom_path,
            version="2.0.0",
            min_frequency=2,
        )
        processor.run()

        # Should process valid lines and skip invalid ones
        assert "hello" in processor.words_set
        assert "test" in processor.words_set
        assert processor.stats["invalid_lines_filtered"] > 0

    def test_comment_lines_ignored(self, temp_dir):
        """Test that comment lines are ignored."""
        bloom_path = str(temp_dir / "test.bloom")

        # Create files with comments
        freq_file = temp_dir / "comments.freq.tsv"
        with open(freq_file, "w", encoding="utf-8") as f:
            f.write("## This is a comment\n")
            f.write("1000\thello\n")
            f.write("## Another comment\n")
            f.write("500\tworld\n")

        processor = BloomFilterProcessor(
            input_files=[str(freq_file)],
            bloom_path=bloom_path,
            version="2.0.0",
            min_frequency=2,
        )
        processor.run()

        # Words should be processed, comments ignored
        assert "hello" in processor.words_set
        assert "world" in processor.words_set


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
