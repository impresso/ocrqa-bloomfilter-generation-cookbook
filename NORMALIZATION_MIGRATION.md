# Migration Guide: Using impresso-pipelines Normalization in Bloom Filter Creation

> **Status:** completed. `lib/ocrqa_normalization.py` has been removed; the
> builder and the tests use `impresso_pipelines.ocrqa.ocrqa_pipeline`.

## Summary

The local `lib/ocrqa_normalization.py` implements **v2 normalization** implicitly. To support both v1 and v2 Bloom filter creation using the canonical normalization functions from `impresso-pipelines`, we need to:

1. Replace the import from local `ocrqa_normalization` with `impresso_pipelines.ocrqa.ocrqa_pipeline`
2. Add a `--version` parameter to specify which normalization to use (v1 or v2)
3. Add a `--language` parameter for Luxembourgish-specific handling (v2 only)
4. Pass these parameters to the `subtokens()` function calls

## Comparison: Local vs Pipeline Normalization

### Local `ocrqa_normalization.py` (implicitly v2)

```python
def subtokens(w: str, language: str = None,
              unicode_normalize: Optional[str] = "NFKC",
              min_length: int = 1, lowercase: bool = True) -> List[str]
```

**Key features (v2):**

- OCR artifacts (`~`, `|`, `§`, `£`, `-`, etc.) become separate tokens
- Luxembourgish apostrophe handling (e.g., `ge'nt` stays together if language="lb")
- Apostrophes, quotes, and punctuation → spaces
- Digits → `0`

### Pipeline `ocrqa_pipeline.py` (supports v1 and v2)

```python
def subtokens(text: str, version: str, language: Optional[str] = None,
              unicode_normalize: Optional[str] = "NFKC",
              min_length: int = 1, lowercase: bool = True) -> List[str]
```

**Key difference:**

- **Requires `version` parameter** (e.g., "1.0.5" or "2.0.0")
- Automatically applies v1 or v2 normalization based on version

**v1 normalization:**

- All punctuation and special chars → spaces (including `~`, `|`, `§`, etc.)
- No OCR artifact isolation
- No Luxembourgish special handling
- Digits → `0`

**v2 normalization:**

- Same as local implementation
- OCR artifacts isolated as separate tokens
- Luxembourgish apostrophe support

## Required Changes to `ocrqa_create_bloom_filter.py`

### 1. Update Import Statement

**Current:**

```python
from ocrqa_normalization import subtokens
```

**New:**

```python
from impresso_pipelines.ocrqa.ocrqa_pipeline import subtokens
```

### 2. Add Version and Language Parameters to `BloomFilterProcessor.__init__()`

**Add these parameters:**

```python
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
    version: str = "2.0.0",  # NEW: Default to v2
    language: Optional[str] = None,  # NEW: For Luxembourgish handling
) -> None:
    # ... existing code ...
    self.version = version  # NEW
    self.language = language  # NEW

    log.info(f"Using normalization version: {self.version}")
    if self.language:
        log.info(f"Language-specific handling: {self.language}")
```

### 3. Update All `subtokens()` Calls

There are 4 calls to `subtokens()` in the code. Each needs to be updated:

**Current calls (lines 246, 259, 285, 309):**

```python
tokens = subtokens(word)
tokens = subtokens(line_clean)
```

**New calls:**

```python
tokens = subtokens(word, version=self.version, language=self.language)
tokens = subtokens(line_clean, version=self.version, language=self.language)
```

### 4. Add Command-Line Arguments

**Add to `parse_arguments()` function:**

```python
parser.add_argument(
    "--version",
    type=str,
    default="2.0.0",
    help=(
        "Bloom filter normalization version (e.g., '1.0.5' or '2.0.0'). "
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
```

### 5. Pass Parameters to Processor

**Update in `main()` function:**

```python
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
    version=options.version,  # NEW
    language=options.language,  # NEW
)
```

## Usage Examples

### Create v2 Bloom Filter (default, current behavior)

```bash
python lib/ocrqa_create_bloom_filter.py \
  -o output.bloom \
  input.freq.tsv
```

### Create v2 Bloom Filter with Luxembourgish handling

```bash
python lib/ocrqa_create_bloom_filter.py \
  -o output-lb.bloom \
  --version 2.0.0 \
  --language lb \
  input.freq.tsv
```

### Create v1 Bloom Filter (legacy behavior)

```bash
python lib/ocrqa_create_bloom_filter.py \
  -o output-v1.bloom \
  --version 1.0.5 \
  input.freq.tsv
```

## Benefits

1. **Single source of truth**: Normalization logic is maintained in one place (`impresso-pipelines`)
2. **Version compatibility**: Can create both v1 and v2 Bloom filters as needed
3. **Consistency**: OCR QA pipeline and Bloom filter creation use identical normalization
4. **Maintainability**: Bug fixes and improvements only need to be made in one location
5. **Backward compatibility**: Default behavior (v2) matches current implementation

## Verification

After making changes, verify:

1. **v2 filter matches current behavior:**

   ```bash
   python lib/ocrqa_create_bloom_filter.py --version 2.0.0 -o test-v2.bloom data.freq.tsv
   ```

2. **v1 filter uses old normalization:**

   ```bash
   python lib/ocrqa_create_bloom_filter.py --version 1.0.5 -o test-v1.bloom data.freq.tsv
   ```

3. **Test with OCR artifacts:**

   - v1: `hello~world` → tokens: `['hello', 'world']` (~ becomes space)
   - v2: `hello~world` → tokens: `['hello', '~', 'world']` (~ isolated)

4. **Test Luxembourgish (v2 only):**
   - Without language: `ge'nt` → tokens: `['ge', 'nt']`
   - With language=lb: `ge'nt` → tokens: `["ge'nt"]`
