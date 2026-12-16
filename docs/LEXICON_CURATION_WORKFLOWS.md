# Lexicon Development and Curation Workflows

This document describes the two main workflows for developing and curating lexicon files used to build bloom filters for OCR quality assessment.

## Overview

Lexicon curation can work in two complementary ways:

1. **Workflow A: Analyze OCR QA Results** (Production feedback loop)

   - Analyze results from OCR QA application on real newspaper data
   - Typically stored on S3 from production pipelines
   - Identifies words that real OCR texts contain but aren't in the bloom filter

2. **Workflow B: Check Frequency Dictionaries** (Proactive testing)
   - Run OCR QA directly on Wikipedia frequency dictionaries
   - Tests bloom filter against reference corpus before production
   - Identifies gaps in coverage compared to expected vocabulary

Both workflows feed into the same curation process, where unknown words are classified and added to the appropriate lexicon files.

---

## Workflow A: Analyze OCR QA Results (Production Feedback)

> **Note:** The `triage-<lang>` make targets (`cookbook-repo-addons/triage.mk`) were removed. Corpus OCR-QA processing now runs in `impresso-language-identification-cookbook` (`langidentocrqa` configs); the old `ocrqalexicon` S3 results no longer exist. Steps below remain as background; run the Python tools directly on extracted unknown words.

### Purpose

Extract and curate unknown words from actual OCR processing results stored on S3.

### When to Use

- After running OCR QA on newspaper data
- To improve bloom filter based on real production data
- Continuous improvement: identify missed legitimate words

### Process

#### 1. Extract Unknown Words from S3

Extract unknown words from existing OCR QA results (verbose output of the
`impresso-ocr-qa-unigram` pipeline). The target only reads them: the unknown
words are those of the filter used in that run. Select the run with
`OCRQA_RESULTS_S3_PREFIX` (default: the results of the 1.0.5 filters):

```bash
# Extract French unknowns from newspaper processing results
make CONFIG_LOCAL_MAKE=configs/config-ocrqa-wp_v2.0.0-fr.mk \
     NEWSPAPER=FedGazFr \
     extract-fr
```

This runs:

```bash
python lib/extract_unknown_words.py \
    --s3-prefix $OCRQA_RESULTS_S3_PREFIX/FedGazFr \
    -e build.d/triage-fr/FedGazFr.txt \
    -t build.d/triage-fr/FedGazFr.tsv \
    -l fr
```

**Output:**

- `build.d/triage-fr/FedGazFr.txt`: List of unknown words (one per line)
- `build.d/triage-fr/FedGazFr.tsv`: Unknown words with frequencies (TSV format)

#### 2. Curate Words Interactively

Review and classify unknown words:

```bash
make CONFIG_LOCAL_MAKE=configs/config-ocrqa-wp_v2.0.0-fr.mk \
     NEWSPAPER=FedGazFr \
     MAX_ANNOTATIONS=50 \
     triage-fr
```

This presents words one-by-one for classification:

- **e** = OCR error (add to `ocr_errors.nw.txt`)
- **w** = Real word (add to `modern_spelling.rw.txt`)
- **r** = Real-word OCR error (add to `realword_ocr_errors.nw.txt`)
- **o** = Old spelling (add to `old_spelling.rw.txt`)
- **u** = Unclear (add to `unclear_words.txt` for later review)
- **s** = Skip

#### 3. Results

Curated words are merged into lexicon files:

```
lex/fr/
├── ocr_errors.nw.txt           # OCR artifacts to exclude
├── realword_ocr_errors.nw.txt  # Valid words that are likely OCR errors in context
├── modern_spelling.rw.txt      # Contemporary words to include
├── old_spelling.rw.txt         # Historical spellings to include
└── unclear_words.txt           # Words needing further review
```

#### 4. Rebuild Bloom Filter

After curation, rebuild the bloom filter with updated lexicons:

```bash
make CONFIG_LOCAL_MAKE=configs/config-ocrqa-wp_v2.0.0-fr.mk fr-bloom
```

---

## Workflow B: Check Frequency Dictionaries (Proactive Testing)

### Purpose

Test bloom filter coverage against Wikipedia frequency dictionaries to proactively identify gaps.

### When to Use

- Before deploying a new bloom filter version
- To assess coverage of Wikipedia vocabulary
- To identify systematic gaps (e.g., technical terms, proper nouns)
- Quality assurance after lexicon updates

### Process

#### 1. Check Words Against Bloom Filter

`check_words_bloom.py` reads JSONL or plain text, not the `.freq.tsv` files.
Extract the word column and check it in text mode:

```bash
bzcat lex/fr/frwiki.unigram.freq.tsv.bz2 | cut -f2 > frwiki-words.txt
python lib/check_words_bloom.py --mode text \
    frwiki-words.txt \
    build.d/fp_prob_0.00005_base_2500.0/ocrqa-wp_v2.0.0-fr.bloom \
    > fr-wiki-coverage.json
```

**Input formats:**

- **JSONL** (compressed, default mode): `{"id": "article-id", "freqs": {"word": count, ...}}`
- **Text** (`--mode text`): any text, tokenized as in the OCR QA pipeline

In text mode each word is counted once (`"f": 1`). To rank unknown words by
their Wikipedia frequency, look them up in the `.freq.tsv.bz2` file.

**Output** (JSON):

```json
{
  "knowns": [
    { "w": "bonjour", "f": 12345 },
    { "w": "monde", "f": 9876 }
  ],
  "unknowns": [
    { "w": "cryptocurrency", "f": 234 },
    { "w": "blockchain", "f": 156 }
  ]
}
```

#### 2. Analyze Results

Extract high-frequency unknowns for review:

```bash
# Top 100 unknown words with Wikipedia frequency >= 10
python -c "
import bz2, json
unknowns = {e['w'] for e in json.load(open('fr-wiki-coverage.json'))['unknowns']}
freqs = {}
with bz2.open('lex/fr/frwiki.unigram.freq.tsv.bz2', 'rt', encoding='utf-8') as f:
    for line in f:
        parts = line.rstrip('\\n').split('\\t')
        if len(parts) >= 2 and parts[1] in unknowns:
            freqs[parts[1]] = freqs.get(parts[1], 0) + int(parts[0])
for w, n in sorted(freqs.items(), key=lambda x: -x[1])[:100]:
    if n >= 10:
        print(f'{n}\\t{w}')
" > fr-high-freq-unknowns.tsv
```

#### 3. Manual Curation

Review high-frequency unknowns:

```bash
# Create a file for triage
cat fr-high-freq-unknowns.tsv | cut -f2 > build.d/triage-fr/wiki-unknowns.txt

# Curate interactively
python lib/triage_script.py \
    --max-annotation 100 \
    --unclear_file lex/fr/unclear_words.txt \
    --ocr_error_file lex/fr/ocr_errors.nw.txt \
    --realword_ocr_error_file lex/fr/realword_ocr_errors.nw.txt \
    --old_spelling_file lex/fr/old_spelling.rw.txt \
    --modern_spelling_file lex/fr/modern_spelling.rw.txt \
    build.d/triage-fr/wiki-unknowns.txt

# Merge results
python lib/merge_triage_results.py \
    lex/fr/unclear_words.txt \
    lex/fr/ocr_errors.nw.txt \
    lex/fr/realword_ocr_errors.nw.txt \
    lex/fr/old_spelling.rw.txt \
    lex/fr/modern_spelling.rw.txt
```

#### 4. Coverage Statistics

Assess bloom filter quality:

```python
import json
data = json.load(open('fr-wiki-coverage.json'))

total_known = sum(w['f'] for w in data['knowns'])
total_unknown = sum(w['f'] for w in data['unknowns'])
total = total_known + total_unknown

print(f"Coverage by frequency:")
print(f"  Known: {total_known:,} ({100*total_known/total:.2f}%)")
print(f"  Unknown: {total_unknown:,} ({100*total_unknown/total:.2f}%)")
print(f"\nCoverage by unique words:")
print(f"  Known: {len(data['knowns']):,} words")
print(f"  Unknown: {len(data['unknowns']):,} words")
```

#### 5. Rebuild and Retest

After adding words to lexicons:

```bash
# Rebuild bloom filter
make CONFIG_LOCAL_MAKE=configs/config-ocrqa-wp_v2.0.0-fr.mk fr-bloom

# Retest coverage
python lib/check_words_bloom.py --mode text \
    frwiki-words.txt \
    build.d/fp_prob_0.00005_base_2500.0/ocrqa-wp_v2.0.0-fr.bloom \
    > fr-wiki-coverage-v2.json

# Compare improvements
diff <(jq '.unknowns | length' fr-wiki-coverage.json) \
     <(jq '.unknowns | length' fr-wiki-coverage-v2.json)
```

---

## Comparison: Workflow A vs Workflow B

| Aspect            | Workflow A: OCR QA Results           | Workflow B: Frequency Dictionaries |
| ----------------- | ------------------------------------ | ---------------------------------- |
| **Data Source**   | Real newspaper OCR results (S3)      | Wikipedia frequency dictionaries   |
| **Purpose**       | Improve based on production feedback | Proactive quality assurance        |
| **Coverage**      | Domain-specific (newspapers)         | General language coverage          |
| **Frequency**     | After production runs                | Before deployment / on demand      |
| **Unknown Types** | Real OCR errors + missed words       | Missed legitimate words            |
| **Automation**    | Requires S3 access, pipeline run     | Can run locally anytime            |
| **Value**         | Identifies real-world issues         | Identifies systematic gaps         |

---

## Combined Workflow: Best Practice

For optimal lexicon quality, use both workflows:

### 1. Development Phase

**Workflow B**: Check frequency dictionaries

- Build initial bloom filter
- Test against Wikipedia frequencies
- Add high-frequency missing words
- Iterate until good coverage (e.g., >95% by frequency)

### 2. Deployment Phase

**Workflow A**: Deploy to production

- Run OCR QA on newspaper data
- Monitor for new unknown words

### 3. Continuous Improvement

**Workflow A**: Regular curation cycles

- Monthly/quarterly: extract unknowns from S3
- Curate high-frequency unknowns
- Update lexicons and rebuild filters

**Workflow B**: Validation

- After major lexicon updates: recheck Wikipedia coverage
- Ensure changes don't reduce coverage

---

## Tools Reference

### Extraction

- `lib/extract_unknown_words.py` - Extract unknowns from S3 OCR QA results
- `lib/check_words_bloom.py` - Check words against bloom filter

### Curation

- `lib/triage_script.py` - Interactive word classification
- `lib/merge_triage_results.py` - Merge curated words into lexicons

### Building

- `lib/ocrqa_create_bloom_filter.py` - Build bloom filters from lexicons
- `Makefile` - Automated build targets (fr-bloom, de-bloom, etc.)

### Makefile Targets

```bash
# Workflow A targets
make extract-fr          # Extract unknowns from S3
make fr-bloom            # Rebuild bloom filter

# Workflow B (manual)
python lib/check_words_bloom.py <freq_file> <bloom_filter> > coverage.json
# Then manually curate and rebuild
```

---

## Example: Complete Cycle

### Scenario: Improving French Bloom Filter

```bash
# 1. Test current coverage (Workflow B)
bzcat lex/fr/frwiki.unigram.freq.tsv.bz2 | cut -f2 > frwiki-words.txt
python lib/check_words_bloom.py --mode text \
    frwiki-words.txt \
    build.d/fp_prob_0.00005_base_2500.0/ocrqa-wp_v2.0.0-fr.bloom \
    > coverage-before.json

# 2. Extract production unknowns (Workflow A)
make CONFIG_LOCAL_MAKE=configs/config-ocrqa-wp_v2.0.0-fr.mk \
     NEWSPAPER=FedGazFr extract-fr

# 3. Curate both sources
make CONFIG_LOCAL_MAKE=configs/config-ocrqa-wp_v2.0.0-fr.mk \
     MAX_ANNOTATIONS=100 triage-fr

# 4. Rebuild bloom filter
make CONFIG_LOCAL_MAKE=configs/config-ocrqa-wp_v2.0.0-fr.mk fr-bloom

# 5. Validate improvement (Workflow B)
python lib/check_words_bloom.py --mode text \
    frwiki-words.txt \
    build.d/fp_prob_0.00005_base_2500.0/ocrqa-wp_v2.0.0-fr.bloom \
    > coverage-after.json

# 6. Compare
echo "Before: $(jq '.unknowns | length' coverage-before.json) unknowns"
echo "After:  $(jq '.unknowns | length' coverage-after.json) unknowns"

# 7. Deploy to production
make CONFIG_LOCAL_MAKE=configs/config-ocrqa-wp_v2.0.0-fr.mk \
     deploy-fr-bloom
```

---

## Tips and Best Practices

### For Workflow A (OCR QA Results)

- ✅ Extract from multiple newspapers for broader coverage
- ✅ Process high-frequency unknowns first (most impact)
- ✅ Be conservative: when in doubt, mark as "unclear"
- ✅ Review `realword_ocr_errors.nw.txt` periodically (may be legitimate in some contexts)

### For Workflow B (Frequency Dictionaries)

- ✅ Use recent Wikipedia dumps (language evolves)
- ✅ Focus on high-frequency words (low-frequency may be noise)
- ✅ Check multiple frequency files if available (different domains)
- ✅ Aim for >95% coverage by cumulative frequency
- ✅ Accept that 100% coverage is neither possible nor desirable (includes errors)

### General

- 📝 Document decisions in commit messages
- 🔄 Version control all lexicon changes
- 📊 Keep coverage statistics over time
- 🧪 Test bloom filters before production deployment
- 🚀 Test a local filter with `check_words_bloom.py` before deploying

---

## See Also

- [history/TRIAGE_SIMPLIFICATION_COMPLETE.md](history/TRIAGE_SIMPLIFICATION_COMPLETE.md) - Documentation of triage improvements
- [configs/README.md](../configs/README.md) - Configuration file documentation
- [README.md](../README.md) - Main project documentation
