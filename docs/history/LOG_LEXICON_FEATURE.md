# Feature: --log-lexicon Option

## Summary

Added `--log-lexicon` option to `ocrqa_create_bloom_filter.py` that writes all accepted words to a text file, one word per line, in sorted order.

## Usage

```bash
python lib/ocrqa_create_bloom_filter.py \
    -o output.bloom \
    --log-lexicon lexicon-words.txt \
    input.freq.tsv words.rw.txt
```

## Command-Line Option

```
--log-lexicon FILE    Write all accepted words to this file (one per line)
```

## Example

```bash
# Generate German bloom filter with lexicon export
pipenv run python lib/ocrqa_create_bloom_filter.py \
    -o build.d/fp_prob_0.01/ocrqa-wp_v1.0.5-de.bloom \
    --log-lexicon build.d/fp_prob_0.01/ocrqa-wp_v1.0.5-de-lexicon.txt \
    lex/de/wortschatz-de.freq.tsv \
    lex/de/ocr_words.rw.txt \
    lex/de/ocr_words.nw.txt
```

## Output Format

The lexicon file contains:

- One word per line
- UTF-8 encoding
- Sorted alphabetically
- No duplicates (set deduplication)

Example output:

```
a
aachen
aal
ab
aber
...
zur
zusammen
zwei
zwischen
```

## What Gets Included

The lexicon file contains all words that are added to the bloom filter:

1. **From frequency files (`.freq.tsv`):**

   - Words meeting the frequency threshold
   - After tokenization via `subtokens()`
   - Excluding words in `.nw.txt` files

2. **From real-word files (`.rw.txt`):**

   - All words after tokenization
   - Excluding words in `.nw.txt` files

3. **OCR artifact tokens:**
   - Special characters preserved as separate tokens
   - e.g., `~`, `|`, `§`, `-`, etc.

## What Gets Excluded

Words NOT in the lexicon file:

1. **Low-frequency words:**

   - Below adaptive threshold based on word length
   - Below `--min-frequency` floor

2. **Nonwords (`.nw.txt` files):**

   - Explicitly excluded words
   - Their subtokens

3. **Low-frequency subtokens:**
   - Unless they also appear in high-frequency words

## Implementation Details

### Code Changes

1. **New parameter in `BloomFilterProcessor.__init__`:**

   ```python
   log_lexicon: Optional[str] = None
   ```

2. **New method `write_lexicon_file()`:**

   ```python
   def write_lexicon_file(self) -> None:
       """Write all accepted words to a text file, one word per line."""
       if not self.log_lexicon:
           return
       try:
           log.info(f"Writing lexicon to {self.log_lexicon}...")
           with open(self.log_lexicon, "w", encoding="utf-8") as f:
               for word in sorted(self.words_set):
                   f.write(f"{word}\n")
           log.info(
               f"Lexicon written to {self.log_lexicon}"
               f" ({len(self.words_set)} words)"
           )
       except Exception as e:
           log.error(
               f"Error writing lexicon file {self.log_lexicon}: {e}",
               exc_info=True,
           )
           raise
   ```

3. **New command-line argument:**

   ```python
   parser.add_argument(
       "--log-lexicon",
       type=str,
       help="Write all accepted words to this file (one per line)",
       metavar="FILE",
   )
   ```

4. **Execution order:**
   - Process all input files
   - Remove low-frequency subtokens from high-frequency words
   - Create bloom filter
   - **Write lexicon file (if requested)**
   - Run diagnostics (if requested)

### Log Output

When `--log-lexicon` is used, you'll see:

```
INFO - Writing lexicon to build.d/fp_prob_0.01/lexicon.txt...
INFO - Lexicon written to build.d/fp_prob_0.01/lexicon.txt (45678 words)
```

## Use Cases

### 1. Debugging & Validation

Inspect exactly which words were accepted:

```bash
# Check if specific words made it into the bloom filter
grep "problematic" build.d/fp_prob_0.01/lexicon.txt

# Count total words
wc -l build.d/fp_prob_0.01/lexicon.txt
```

### 2. Documentation & Reproducibility

Archive the exact vocabulary for a bloom filter version:

```bash
# Keep lexicon alongside bloom filter
ls -lh build.d/fp_prob_0.01/
# ocrqa-wp_v1.0.5-de.bloom
# ocrqa-wp_v1.0.5-de-lexicon.txt
# ocrqa-wp_v1.0.5-de.log
```

### 3. Analysis & Comparison

Compare lexicons across versions:

```bash
# See what changed between versions
diff build.d/fp_prob_0.01/v1.0.5-lexicon.txt \
     build.d/fp_prob_0.01/v1.0.6-lexicon.txt

# Count OCR artifacts
grep -E '^[~|§^-]$' lexicon.txt | wc -l
```

### 4. Quality Assurance

Verify expected words are present:

```bash
# Check that common words are included
for word in der die das; do
    grep "^${word}$" lexicon.txt && echo "✓ $word" || echo "✗ $word missing"
done
```

## Testing

Run the test suite:

```bash
# Requires pipenv environment
pipenv run python test_log_lexicon_feature.py
```

## Benefits

✅ **Transparency**: See exactly what's in your bloom filter  
✅ **Debugging**: Quickly identify why words are included/excluded  
✅ **Validation**: Cross-check against expected vocabularies  
✅ **Documentation**: Human-readable record of lexicon contents  
✅ **Analysis**: Study vocabulary composition and coverage  
✅ **Reproducibility**: Archive exact word lists for each bloom filter version  
✅ **Quality Control**: Verify OCR artifacts are properly handled

## Notes

- File is optional (only created if `--log-lexicon` is specified)
- Words are from `self.words_set` (final set after all processing)
- Sorting makes the file easier to inspect and diff
- UTF-8 encoding supports all Unicode characters
- File size is typically much smaller than bloom filter (text vs binary)
