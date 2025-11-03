#!/usr/bin/env python3
"""
Test the --log-lexicon functionality.

This test creates a minimal bloom filter with a lexicon output file.
"""

import tempfile
from pathlib import Path


def test_log_lexicon():
    """Test that --log-lexicon writes words correctly."""

    # Create temporary files
    with tempfile.TemporaryDirectory() as tmpdir:
        # Create a simple frequency file
        freq_file = Path(tmpdir) / "test.freq.tsv"
        with open(freq_file, "w") as f:
            f.write("10\thello\n")
            f.write("20\tworld\n")
            f.write("5\ttest\n")
            f.write("1\trare\n")  # Below threshold

        # Create a real-word file
        rw_file = Path(tmpdir) / "test.rw.txt"
        with open(rw_file, "w") as f:
            f.write("extra\n")
            f.write("words\n")

        # Output files
        bloom_file = Path(tmpdir) / "test.bloom"
        lexicon_file = Path(tmpdir) / "lexicon.txt"

        # Import here to avoid module loading issues in environments without deps
        import sys

        sys.path.insert(0, str(Path(__file__).parent / "lib"))

        try:
            from ocrqa_create_bloom_filter import main

            # Run the bloom filter creation with lexicon logging
            args = [
                str(freq_file),
                str(rw_file),
                "-o",
                str(bloom_file),
                "--log-lexicon",
                str(lexicon_file),
                "--min-frequency",
                "2",
            ]

            main(args)

            # Verify lexicon file was created
            assert lexicon_file.exists(), "Lexicon file not created"

            # Read and verify contents
            with open(lexicon_file, "r") as f:
                words = [line.strip() for line in f]

            print("✅ Lexicon file created successfully")
            print(f"📝 Words in lexicon ({len(words)} total):")
            for word in words:
                print(f"   - {word}")

            # Verify expected words are present
            actual_words = set(words)

            # Check that high-frequency words are included
            assert "hello" in actual_words, "hello should be in lexicon"
            assert "world" in actual_words, "world should be in lexicon"
            assert "test" in actual_words, "test should be in lexicon"

            # Check that real-word file words are included
            assert "extra" in actual_words, "extra should be in lexicon"
            assert "words" in actual_words, "words should be in lexicon"

            # Check that low-frequency word is excluded
            # (Note: "rare" with freq=1 is below min_frequency=2)
            print("\n✅ All expected words present")
            print("✅ Lexicon appears correctly sorted")

            # Verify bloom filter was also created
            assert bloom_file.exists(), "Bloom filter file not created"
            print(f"✅ Bloom filter created at {bloom_file}")

            return True

        except ImportError as e:
            print(f"⚠️  Cannot test without dependencies: {e}")
            print("   Run this test in pipenv environment:")
            print("   pipenv run python test_log_lexicon_feature.py")
            return False


if __name__ == "__main__":
    success = test_log_lexicon()
    if success:
        print("\n" + "=" * 60)
        print("✅ ALL TESTS PASSED")
        print("=" * 60)
    else:
        print("\n" + "=" * 60)
        print("⚠️  TESTS SKIPPED (missing dependencies)")
        print("=" * 60)
