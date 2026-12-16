"""Test the --log-lexicon option of ocrqa_create_bloom_filter."""

from lib.ocrqa_create_bloom_filter import main


def test_log_lexicon(tmp_path):
    """--log-lexicon writes every word of the filter to a text file."""
    freq_file = tmp_path / "test.freq.tsv"
    freq_file.write_text("10\thello\n20\tworld\n5\ttest\n1\trare\n", encoding="utf-8")

    rw_file = tmp_path / "test.rw.txt"
    rw_file.write_text("extra\nwords\n", encoding="utf-8")

    bloom_file = tmp_path / "test.bloom"
    lexicon_file = tmp_path / "lexicon.txt"

    main(
        [
            str(freq_file),
            str(rw_file),
            "-o",
            str(bloom_file),
            "--log-lexicon",
            str(lexicon_file),
            "--min-frequency",
            "2",
            # legacy mode: one fixed frequency threshold, independent of word length
            "--frequency-threshold-mode",
            "legacy",
        ]
    )

    assert bloom_file.exists()
    assert lexicon_file.exists()

    words = lexicon_file.read_text(encoding="utf-8").split()
    assert {"hello", "world", "test", "extra", "words"} <= set(words)
    assert "rare" not in words  # frequency 1 is below --min-frequency 2
    assert words == sorted(words)
