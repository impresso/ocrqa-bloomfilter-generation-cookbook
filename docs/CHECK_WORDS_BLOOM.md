# check_words_bloom.py - Word Verification Tool

## Quick Reference

```bash
# JSONL mode (default) - pre-computed frequencies
python lib/check_words_bloom.py articles.jsonl.bz2 lexicon.bloom > results.json

# Text mode - raw text with auto-tokenization
python lib/check_words_bloom.py --mode text raw_text.txt lexicon.bloom > results.json

# Text mode with custom encoding
python lib/check_words_bloom.py --mode text --encoding latin-1 \
    legacy.txt lexicon.bloom > results.json

# Show help
python lib/check_words_bloom.py --help
```

## Overview

A CLI tool that processes either:

1. **JSONL mode** (default): BZ2-compressed JSONL files containing word frequencies
2. **Text mode**: Raw text files with line-by-line word tokenization

The tool checks each word against a bloom filter and outputs known/unknown words sorted by frequency.

## Features

- ✅ **Two processing modes**: JSONL frequency files or raw text files
- ✅ **Subtokenization**: Applies the same normalization as bloom filter creation
- ✅ **Intelligent caching**: In text mode, updates counters for already-seen words
- ✅ **Bloom filter checking**: Only queries bloom filter for new words
- ✅ Reads local or S3 files
- ✅ Aggregates frequencies across all input
- ✅ Outputs JSON with known/unknown words
- ✅ Sorts by inverse frequency (most frequent first)
- ✅ Progress reporting to stderr
- ✅ Summary statistics

## Usage

### JSONL Mode (Default)

Process BZ2-compressed JSONL files with pre-computed word frequencies:

```bash
# Local file
python lib/check_words_bloom.py articles.jsonl.bz2 lexicon.bloom > results.json

# S3 file
python lib/check_words_bloom.py s3://bucket/file.jsonl.bz2 lexicon.bloom > results.json

# Pretty-printed output
python lib/check_words_bloom.py input.jsonl.bz2 lexicon.bloom --pretty > results.json
```

### Text Mode (New!)

Process raw text files line by line with automatic word tokenization and subtokenization:

```bash
# Basic text mode
python lib/check_words_bloom.py --mode text ocr_words.txt lexicon.bloom > results.json

# With custom encoding
python lib/check_words_bloom.py --mode text --encoding latin-1 \
    input.txt lexicon.bloom > results.json

# Process large text file
python lib/check_words_bloom.py --mode text \
    /path/to/large_corpus.txt lexicon.bloom > results.json

# S3 text file
python lib/check_words_bloom.py --mode text \
    s3://bucket/text_file.txt lexicon.bloom > results.json
```

### With jq for analysis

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

### Text Format (New!)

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
  bloom_filter         Path to bloom filter file

optional arguments:
  -h, --help           show this help message and exit
  --mode {jsonl,text}  Input file mode: 'jsonl' for JSONL frequency files
                       (default), 'text' for raw text files
  --encoding ENCODING  Text file encoding (only for --mode text, default: utf-8)
  --pretty             Pretty-print JSON output
```

## Processing Modes

### JSONL Mode (Default)

- **Input**: BZ2-compressed JSONL with pre-computed word frequencies
- **Processing**: Reads article-level frequency data
- **Performance**: Fast (~1000 articles/second)
- **Use case**: Processing structured OCR QA pipeline output

### Text Mode

- **Input**: Plain text file (any encoding)
- **Processing**: Line-by-line tokenization with word splitting by whitespace
- **Optimization**: Caches known/unknown words to minimize bloom filter queries
- **Subtokenization**: Applies the same normalization as bloom filter creation
- **Performance**: Processes ~10,000 lines/second (depends on text complexity)
- **Use case**:
  - Processing raw OCR output
  - Analyzing text corpora
  - Quick vocabulary checks
  - Converting unstructured text to frequency data

**Text Mode Algorithm**:

1. Read line from text file
2. Split line by whitespace to get words
3. For each word, apply subtokenization
4. For each token:
   - If token is in `known_words` dict → increment counter
   - If token is in `unknown_words` dict → increment counter
   - If token is new → query bloom filter and add to appropriate dict
5. Aggregate frequencies across entire file

This optimization ensures the bloom filter is only queried once per unique token.

## Use Cases

### 1. OCR Quality Assessment (JSONL mode)

Identify unknown words (potential OCR errors):

```bash
python lib/check_words_bloom.py ocr_output.jsonl.bz2 lexicon.bloom | \
    jq '.unknowns[:50]' > top_errors.json
```

### 2. Raw Text Analysis (Text mode)

Process raw OCR output or text corpora:

```bash
# Analyze OCR output
python lib/check_words_bloom.py --mode text ocr_words.txt lexicon.bloom > results.json

# Check vocabulary coverage
python lib/check_words_bloom.py --mode text corpus.txt lexicon.bloom | \
    jq '{known: (.knowns | length), unknown: (.unknowns | length)}'
```

### 3. Vocabulary Coverage Analysis

Compare known vs unknown word counts:

```bash
python lib/check_words_bloom.py corpus.jsonl.bz2 lexicon.bloom | \
    jq '{known_count: (.knowns | length), unknown_count: (.unknowns | length)}'
```

### 4. High-Frequency Unknown Words

Find systematic OCR errors or missing vocabulary:

```bash
python lib/check_words_bloom.py --mode text input.txt lexicon.bloom | \
    jq '.unknowns | map(select(.f > 50))' > frequent_unknowns.json
```

### 5. Generate Candidate Words for Lexicon

Export unknown words for manual review:

```bash
python lib/check_words_bloom.py --mode text input.txt lexicon.bloom | \
    jq -r '.unknowns[].w' > unknown_words.txt
```

### 6. Multi-Encoding Support

Process files with different encodings:

```bash
# Latin-1 encoded file
python lib/check_words_bloom.py --mode text --encoding latin-1 \
    old_ocr.txt lexicon.bloom > results.json

# Windows-1252 encoded file
python lib/check_words_bloom.py --mode text --encoding cp1252 \
    legacy.txt lexicon.bloom > results.json
```

## Performance

### JSONL Mode

- **Speed**: ~1,000 articles/second (typical)
- **Memory**: Minimal (streaming JSONL, aggregating frequencies)
- **S3**: Supports direct S3 reading via smart_open

### Text Mode

- **Speed**: ~10,000 lines/second (varies by line length and tokenization)
- **Memory**: Minimal (streaming lines, caching only unique tokens)
- **Optimization**: Bloom filter queried only once per unique token
- **S3**: Supports direct S3 reading via smart_open

## Requirements

- Python 3.11 or 3.12 (see `Pipfile`)
- pybloomfilter
- smart_open
- impresso_cookbook (for S3 support)
- impresso_pipelines (for subtokens function)

Install with:

```bash
pipenv install
```

## Notes

- All words are normalized via subtokens() before checking
- Text mode: words are split by whitespace (spaces, tabs, newlines)
- Frequencies are aggregated across all input
- Output is sorted by frequency (highest first)
- Progress messages go to stderr, JSON goes to stdout
- BZ2 decompression is automatic (JSONL mode)
- Works with local files and S3 paths
- Bloom filter version is auto-detected from filename (v1 or v2)

## Text Mode Details

### Word Tokenization

In text mode, the tool:

1. Reads file line by line
2. Strips whitespace from each line
3. Splits line by whitespace to extract words
4. Applies subtokenization to each word (same as bloom filter creation)
5. Tracks each token's frequency

### Performance Optimization

The text mode implementation uses an intelligent caching strategy:

- Maintains separate dictionaries for known and unknown words
- For already-seen words, simply increments the counter
- Only queries the bloom filter for new, unseen tokens
- This dramatically reduces bloom filter lookups for large files

Example: Processing a 1GB text file with 100M words but only 500K unique tokens will result in just 500K bloom filter queries instead of 100M.

## Command-Line Options

```
positional arguments:
  input_file      Path to BZ2-compressed JSONL file (can be S3 path)
  bloom_filter    Path to bloom filter file

optional arguments:
  -h, --help      show this help message and exit
  --pretty        Pretty-print JSON output
```

## Error Handling

- Invalid JSON lines are skipped with warnings (JSONL mode)
- Empty lines are skipped (both modes)
- Missing "freqs" field is handled gracefully (JSONL mode)
- S3 connection errors are reported
- Bloom filter loading errors exit with code 1
- Encoding errors are reported (Text mode)
- Unsupported bloom filter version raises error

## Tips

1. **Redirect stderr** to separate progress from output:

   ```bash
   python lib/check_words_bloom.py input.jsonl.bz2 filter.bloom \
       2> log.txt > output.json
   ```

2. **Process large text files** efficiently (text mode uses streaming):

   ```bash
   python lib/check_words_bloom.py --mode text huge_file.txt lexicon.bloom \
       > results.json
   ```

3. **Combine with other tools**:

   ```bash
   # Extract and process OCR words
   cat ocr_output.txt | python lib/check_words_bloom.py --mode text \
       /dev/stdin lexicon.bloom | jq '.unknowns | map(.w)'
   ```

4. **Monitor progress** in real-time:

   ```bash
   python lib/check_words_bloom.py --mode text input.txt lexicon.bloom \
       > out.json &
   tail -f /dev/stderr
   ```

5. **Compare different lexicons**:

   ```bash
   # Test against v1 lexicon
   python lib/check_words_bloom.py --mode text input.txt lexicon_v1.bloom \
       > results_v1.json

   # Test against v2 lexicon
   python lib/check_words_bloom.py --mode text input.txt lexicon_v2.bloom \
       > results_v2.json

   # Compare results
   jq -s '{"v1_unknowns": .[0].unknowns | length, "v2_unknowns": .[1].unknowns | length}' \
       results_v1.json results_v2.json
   ```

## Example Workflows

### Workflow 1: OCR Quality Check

```bash
# Step 1: Process OCR output
python lib/check_words_bloom.py --mode text raw_ocr.txt lexicon.bloom \
    > ocr_check.json

# Step 2: Extract high-frequency errors
jq '.unknowns | map(select(.f > 10))' ocr_check.json > errors.json

# Step 3: Review top errors
jq '.[:20]' errors.json
```

### Workflow 2: Vocabulary Expansion

```bash
# Step 1: Identify unknown words
python lib/check_words_bloom.py --mode text new_corpus.txt lexicon.bloom \
    > vocab_check.json

# Step 2: Extract candidates (frequency > 5)
jq '.unknowns | map(select(.f > 5)) | .[].w' vocab_check.json \
    > candidates.txt

# Step 3: Manual review and lexicon update
# (review candidates.txt and add valid words to lexicon)
```

### Workflow 3: Multi-File Processing

```bash
# Process multiple files and combine results
for file in texts/*.txt; do
    echo "Processing $file..."
    python lib/check_words_bloom.py --mode text "$file" lexicon.bloom \
        > "results/$(basename "$file" .txt).json"
done

# Aggregate unknown words across all files
jq -s '[.[] | .unknowns] | add | group_by(.w) |
    map({w: .[0].w, f: (map(.f) | add)}) |
    sort_by(.f) | reverse' results/*.json > combined_unknowns.json
```
