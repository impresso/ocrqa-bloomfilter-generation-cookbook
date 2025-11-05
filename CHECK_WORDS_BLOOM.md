# check_words_bloom.py - Word Verification Tool

## Overview

A CLI tool that processes BZ2-compressed JSONL files containing word frequencies, checks each word against a bloom filter, and outputs known/unknown words sorted by frequency.

## Features

- ✅ Reads BZ2-compressed JSONL files (local or S3)
- ✅ Checks words against bloom filter
- ✅ Aggregates frequencies across all articles
- ✅ Outputs JSON with known/unknown words
- ✅ Sorts by inverse frequency (most frequent first)
- ✅ Progress reporting to stderr
- ✅ Summary statistics

## Usage

### Basic Usage

```bash
# Local file
python lib/check_words_bloom.py articles.jsonl.bz2 lexicon.bloom > results.json

# S3 file
python lib/check_words_bloom.py s3://bucket/file.jsonl.bz2 lexicon.bloom > results.json

# Pretty-printed output
python lib/check_words_bloom.py input.jsonl.bz2 lexicon.bloom --pretty > results.json
```

### With jq for analysis

```bash
# Pretty print
python lib/check_words_bloom.py input.jsonl.bz2 lexicon.bloom | jq . > results.json

# Top 10 unknown words
python lib/check_words_bloom.py input.jsonl.bz2 lexicon.bloom | jq '.unknowns[:10]'

# Count unknowns
python lib/check_words_bloom.py input.jsonl.bz2 lexicon.bloom | jq '.unknowns | length'

# Filter high-frequency unknowns (freq > 100)
python lib/check_words_bloom.py input.jsonl.bz2 lexicon.bloom | \
    jq '.unknowns | map(select(.f > 100))'
```

## Input Format

JSONL file (one JSON object per line):

```json
{"id": "article-1", "freqs": {"word1": 10, "word2": 5, ...}}
{"id": "article-2", "freqs": {"word3": 3, "word1": 2, ...}}
```

Example from actual data:

```json
{"id": "DTT-1935-11-20-a-i0015", "freqs": {"der": 49, "die": 48, "und": 25, ".": 45, ...}}
```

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
  input_file      Path to BZ2-compressed JSONL file (can be S3 path)
  bloom_filter    Path to bloom filter file

optional arguments:
  -h, --help      show this help message and exit
  --pretty        Pretty-print JSON output
```

## Use Cases

### 1. OCR Quality Assessment

Identify unknown words (potential OCR errors):

```bash
python lib/check_words_bloom.py ocr_output.jsonl.bz2 lexicon.bloom | \
    jq '.unknowns[:50]' > top_errors.json
```

### 2. Vocabulary Coverage Analysis

Compare known vs unknown word counts:

```bash
python lib/check_words_bloom.py corpus.jsonl.bz2 lexicon.bloom | \
    jq '{known_count: (.knowns | length), unknown_count: (.unknowns | length)}'
```

### 3. High-Frequency Unknown Words

Find systematic OCR errors or missing vocabulary:

```bash
python lib/check_words_bloom.py input.jsonl.bz2 lexicon.bloom | \
    jq '.unknowns | map(select(.f > 50))' > frequent_unknowns.json
```

### 4. Generate Candidate Words for Lexicon

Export unknown words for manual review:

```bash
python lib/check_words_bloom.py input.jsonl.bz2 lexicon.bloom | \
    jq -r '.unknowns[].w' > unknown_words.txt
```

## Performance

- **Speed**: Processes ~1000 articles/second (typical)
- **Memory**: Minimal (streaming JSONL, aggregating frequencies)
- **S3**: Supports direct S3 reading via smart_open

## Requirements

- Python 3.7+
- pybloomfilter
- smart_open
- impresso_cookbook (for S3 support)

Install with:

```bash
pipenv install
```

## Notes

- All words are lowercased before checking
- Frequencies are aggregated across all articles
- Output is sorted by frequency (highest first)
- Progress messages go to stderr, JSON goes to stdout
- BZ2 decompression is automatic
- Works with local files and S3 paths

## Error Handling

- Invalid JSON lines are skipped with warnings
- Missing "freqs" field is handled gracefully
- S3 connection errors are reported
- Bloom filter loading errors exit with code 1

## Tips

1. **Redirect stderr** to separate progress from output:

   ```bash
   python lib/check_words_bloom.py input.jsonl.bz2 filter.bloom 2> log.txt > output.json
   ```

2. **Process large files** in batches if needed (split JSONL first)

3. **Combine with other tools**:

   ```bash
   python lib/check_words_bloom.py input.jsonl.bz2 filter.bloom | \
       jq '.unknowns | map(.w)' | \
       python tokenize_stdin.py
   ```

4. **Monitor progress** in real-time:
   ```bash
   python lib/check_words_bloom.py input.jsonl.bz2 filter.bloom > out.json &
   tail -f /dev/stderr
   ```
