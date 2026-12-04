# check_words_bloom.py — Check Words Against a Filter

## Quick Reference

```bash
# JSONL mode (default) - pre-computed frequencies
python lib/check_words_bloom.py articles.jsonl.bz2 lexicon.bloom > results.json

# S3 input, pretty-printed
python lib/check_words_bloom.py --pretty s3://bucket/file.jsonl.bz2 lexicon.bloom > results.json

# Text mode - raw text with auto-tokenization
python lib/check_words_bloom.py --mode text raw_text.txt lexicon.bloom > results.json

# Text mode with custom encoding
python lib/check_words_bloom.py --mode text --encoding latin-1 \
    legacy.txt lexicon.bloom > results.json

# Show help
python lib/check_words_bloom.py --help
```

## Overview

Checks every word of an input file against a Bloom filter and writes the known
and unknown words, sorted by frequency, as JSON to stdout (progress to stderr).

- **JSONL mode** (default): BZ2-compressed JSONL with word frequencies per
  article, as written by the OCR QA pipeline.
- **Text mode**: plain text, split at whitespace.

In both modes, words are normalized with `subtokens()` from `impresso-pipelines`,
as in filter creation; the normalization version is taken from the filter
name (v1 or v2). Each distinct token is looked up once. Input and filter may be
local files or S3 paths; the filter may also be a HuggingFace URL.

## Input Formats

### JSONL Format

JSONL file (one JSON object per line):

```json
{"id": "article-1", "freqs": {"word1": 10, "word2": 5, ...}}
{"id": "article-2", "freqs": {"word3": 3, "word1": 2, ...}}
```

Example from actual data:

```json
{"id": "DTT-1935-11-20-a-i0015", "freqs": {"der": 49, "die": 48, "und": 25, ".": 45, ...}}
```

### Text Format

Plain text with words separated by whitespace (spaces, tabs, newlines):

```
hello world test
another line of words
more words here
```

Each line is tokenized by whitespace, and each word is:

1. Checked if already in known/unknown dictionaries (counter updated)
2. If new, subtokenized and checked against bloom filter
3. Frequencies are aggregated across the entire file

## Output Format

JSON with two arrays sorted by frequency (descending):

```json
{
  "knowns": [
    { "w": "der", "f": 12543 },
    { "w": "die", "f": 10234 },
    { "w": "und", "f": 8765 }
  ],
  "unknowns": [
    { "w": "xyz", "f": 123 },
    { "w": "abc", "f": 45 }
  ]
}
```

Where:

- `w`: word form (lowercase)
- `f`: total frequency across all articles

## Example

### Input file (articles.jsonl.bz2):

```json
{"id": "art-1", "freqs": {"hello": 5, "world": 3, "xyz": 1}}
{"id": "art-2", "freqs": {"hello": 2, "test": 4, "xyz": 2}}
```

### Command:

```bash
python lib/check_words_bloom.py articles.jsonl.bz2 lexicon.bloom --pretty
```

### Output (stdout):

```json
{
  "knowns": [
    { "w": "hello", "f": 7 },
    { "w": "test", "f": 4 },
    { "w": "world", "f": 3 }
  ],
  "unknowns": [{ "w": "xyz", "f": 3 }]
}
```

### Progress (stderr):

```
Processing articles.jsonl.bz2...
Processed 1000 articles...
Processed 2000 articles...
Completed processing 2000 articles
Found 1234 known words, 56 unknown words

======================================================================
SUMMARY
======================================================================
Known words:   1,234
Unknown words: 56
Most frequent known:   'der' (12,543)
Most frequent unknown: 'xyz' (123)
======================================================================
```

## Command-Line Options

```
positional arguments:
  input_file           Path to input file: JSONL (BZ2-compressed) or raw text
                       (can be S3 path)
  bloom_filter         Path to bloom filter file: local path, HuggingFace URL,
                       or hf://org/repo@revision/file.bloom

options:
  -h, --help           show this help message and exit
  --mode {jsonl,text}  Input file mode: 'jsonl' for JSONL frequency files
                       (default), 'text' for raw text files
  --encoding ENCODING  Text file encoding (only for --mode text, default: utf-8)
  --pretty             Pretty-print JSON output
```

## Analysis with jq

```bash
# Pretty print
python lib/check_words_bloom.py input.jsonl.bz2 lexicon.bloom | jq . > results.json

# Top 10 unknown words
python lib/check_words_bloom.py --mode text input.txt lexicon.bloom | \
    jq '.unknowns[:10]'

# Count unknowns
python lib/check_words_bloom.py input.jsonl.bz2 lexicon.bloom | \
    jq '.unknowns | length'

# Filter high-frequency unknowns (freq > 100)
python lib/check_words_bloom.py input.jsonl.bz2 lexicon.bloom | \
    jq '.unknowns | map(select(.f > 100))'
```

## Error Handling

- Invalid JSON lines are skipped with warnings (JSONL mode)
- Empty lines are skipped (both modes)
- Missing "freqs" field is handled gracefully (JSONL mode)
- S3 connection errors are reported
- Bloom filter loading errors exit with code 1
- Encoding errors are reported (Text mode)
- Unsupported bloom filter version raises error
