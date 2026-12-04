# V2 OCR-QA Pipeline Simplification

## Overview

This document describes the major simplification and improvement of the v2.x.x OCR Quality Assessment pipeline tokenization and normalization logic, implemented in November 2025.

## Motivation

The original v2 implementation required maintaining explicit lists of OCR artifact characters and had language-specific logic (primarily for Luxembourgish). The new approach is simpler, more maintainable, and language-agnostic while providing better linguistic accuracy.

## Key Changes

### 1. Removed Explicit OCR Artifact Lists

**Before (v2 original):**

- Maintained explicit character lists: `_V2_OCR_ARTIFACTS`, `_V2_BRACKETS_SPECIAL`, `_V2_UNICODE_PUNCT`, `_V2_DASH_CARET`, `_V2_SPECIAL_SYMBOLS`, etc.
- Required regex to isolate each artifact character with spaces
- Needed manual updates when encountering new artifact types

**After (v2 simplified):**

- No explicit artifact lists
- Regex-based tokenization automatically separates word tokens from punctuation/symbols
- BloomFilter itself determines what's "normal" (in lexicon) vs "artifact" (not in lexicon)

### 2. Unified Apostrophe Handling (All Languages)

**Before (v2 original):**

- Language-specific logic: `if language == "lb"` for Luxembourgish
- Only preserved apostrophes after specific letters `[oe]`
- Limited apostrophe variant support

**After (v2 simplified):**

- **Language-agnostic**: Works for all languages (English, French, German, Luxembourgish, etc.)
- **Single-letter elisions split**: Single letter + apostrophe at word boundary becomes separate token
  - French: `d'un` → `["d'", "un"]`, `l'auto` → `["l'", "auto"]`
  - Irish: `o'brien` → `["o'", "brien"]`
- **Multi-letter apostrophes preserved**: 2+ letters before apostrophe stay together as one word
  - English: `it's` → `["it's"]`, `don't` → `["don't"]`
  - French: `qu'il` → `["qu'il"]`
- **Internal apostrophes preserved**: Apostrophes not at word boundary stay in word
  - French: `aujourd'hui` → `["aujourd'hui"]`
- **Single-stroke apostrophes only** (no double quotes):
  - `'` U+0027 (ASCII apostrophe)
  - `'` U+2019 (Right single quotation mark - typographic)
  - `` ` `` U+0060 (Grave accent)
  - `ʻ` U+02BB (Modifier letter turned comma - Polynesian)
  - `′` U+2032 (Prime symbol)
- All variants normalized to ASCII `'`
- Leading/trailing apostrophes become separate tokens

**Examples:**

```python
# French elisions (single letter at word boundary - split)
"d'un" → ["d'", "un"]
"l'auto" → ["l'", "auto"]
"c'est" → ["c'", "est"]
"j'aime" → ["j'", "aime"]

# Multi-letter contractions (kept together)
"don't" → ["don't"]
"can't" → ["can't"]
"it's" → ["it's"]
"we'll" → ["we'll"]
"qu'il" → ["qu'il"]

# Internal apostrophes (kept together)
"aujourd'hui" → ["aujourd'hui"]

# Names (single letter at boundary - split)
"o'brien" → ["o'", "brien"]

# Edge cases
"'hello'" → ["'", "hello", "'"]  # Leading/trailing separate
"l'après-midi" → ["l'", "après-midi"]  # Elision + hyphen compound
```

### 3. Added Hyphen Preservation (All Languages)

**Before (v2 original):**

- Hyphens were OCR artifacts, isolated with spaces
- Compound words split: `"well-known"` → `['well', '-', 'known']`

**After (v2 simplified):**

- **Word-internal hyphens preserved** for compound words
- **Hyphen variants supported**:
  - `-` U+002D (ASCII hyphen-minus)
  - `‐` U+2010 (Hyphen - typographic)
  - `‑` U+2011 (Non-breaking hyphen)
  - `–` U+2013 (En-dash)
- **Em-dash excluded**: `—` U+2014 remains separate (used for clause separation)
- All variants normalized to ASCII `-`
- Leading/trailing hyphens become separate tokens

**Examples:**

```python
# English compounds
"well-known" → ["well-known"]
"twenty-one" → ["twenty-one"]
"mother-in-law" → ["mother-in-law"]

# French compounds
"peut-être" → ["peut-être"]
"rendez-vous" → ["rendez-vous"]

# Combined with elisions (French)
"l'après-midi" → ["l'", "après-midi"]  # Single-letter elision splits

# Edge cases
"-word-" → ["-", "word", "-"]  # Leading/trailing separate
"word—another" → ["word", "—", "another"]  # Em-dash separate
```

### 4. Regex-Based Tokenization (v2)

**Before (v2 original):**

- Whitespace-based tokenization after normalization
- Required pre-processing to isolate artifacts with spaces

**After (v2 simplified):**

- **Regex pattern**: `\b[^\W_]'(?=[^\W_])|[^\W_]+(?:['-][^\W_]+)*|_+|([^\w\s])\1*`
  - `\b[^\W_]'(?=[^\W_])` - Single letter + apostrophe at word boundary (elisions like `d'`, `l'`)
  - `[^\W_]+` - Word characters (letters, digits) excluding underscore
  - `(?:['-][^\W_]+)*` - Optional internal apostrophes/hyphens with word chars (for contractions/compounds)
  - `_+` - One or more underscores as a sequence
  - `([^\w\s])\1*` - Non-word char followed by zero or more of the **same** char (backreference)
- Automatically separates word tokens from punctuation/symbols
- **Single-letter elisions split**: `d'un` → `["d'", "un"]`
- **Multi-letter contractions preserved**: `don't` → `["don't"]`
- **Groups identical consecutive symbols together** (crucial for OCR error counting)
- Unicode-aware (supports accented characters via Python 3's `\w`)

**Examples:**

```python
# Punctuation as separate tokens
"Hello, world!" → ["hello", ",", "world", "!"]

# Single-letter elisions split
"d'un texte" → ["d'", "un", "texte"]
"l'après-midi" → ["l'", "après-midi"]

# Multi-letter contractions/compounds preserved
"don't know" → ["don't", "know"]
"it's great" → ["it's", "great"]
"well-known" → ["well-known"]

# OCR artifacts grouped by identical sequences
"text###error~~~here" → ["text", "###", "error", "~~~", "here"]
"□□□▪▪▪►►►" → ["□□□", "▪▪▪", "►►►"]

# Single artifacts still separate
"text~error#here" → ["text", "~", "error", "#", "here"]

# Underscore sequences
"___test___" → ["___", "test", "___"]
"snake_case" → ["snake", "_", "case"]

# Unicode support
"café Müller" → ["café", "müller"]

# Digit normalization preserved
"year1984" → ["year0000"]
"1990's" → ["0000's"]
```

**Why grouping matters for OCR quality:**

- `'□□□□□'` as **1 token** → counts as 1 unknown artifact
- Without grouping: 5 separate tokens → inflates error count by 5x
- Repeated OCR artifacts (bullets, boxes, tildes) are common in poor-quality scans
- BloomFilter correctly identifies the group as "unknown" since it won't be in Wikipedia text

### 5. Simplified Normalization Constants

**Before (v2 original):**

```python
_V2_PRIVATE_CHAR = "\ue000"
_V2_APOSTROPHES = "''`′""ʻ"  # Included double quotes
_V2_QUOTES_PUNCT = '„•<>!"%&'
_V2_ASCII_PUNCT = "()*,./:;?"
_V2_CHARS_TO_SPACE = _V2_APOSTROPHES + _V2_QUOTES_PUNCT + _V2_ASCII_PUNCT
_V2_BRACKETS_SPECIAL = "[]\\~_{}"
_V2_UNICODE_PUNCT = "\xa1\xab\xb7\xbb\xbf"
_V2_DASH_CARET = "—^"
_V2_SPECIAL_SYMBOLS = "¦§£=|#•■+"
_V2_HYPHEN = "-"
_V2_OCR_ARTIFACTS = ...  # Long concatenation
_V2_DIGITS = "0123456789"
_V2_NORMALIZATION_TABLE = ...  # Complex table
```

**After (v2 simplified):**

```python
_V2_PRIVATE_CHAR_APOSTROPHE = "\ue000"
_V2_PRIVATE_CHAR_HYPHEN = "\ue001"
_V2_APOSTROPHES = "''`ʻ′"  # Single-stroke only, no double quotes
_V2_HYPHENS = "-‐‑–"  # Excludes em-dash
_V2_DIGITS = "0123456789"

# Pre-computed dictionary for O(1) character classification during preservation
_V2_CHAR_TO_PRIVATE = {char: _V2_PRIVATE_CHAR_APOSTROPHE for char in _V2_APOSTROPHES} | {char: _V2_PRIVATE_CHAR_HYPHEN for char in _V2_HYPHENS}

# Unified translation table: normalizes variants + digits + restores protected chars
_V2_NORMALIZATION_TABLE = str.maketrans(
    {char: "'" for char in _V2_APOSTROPHES}
    | {char: "-" for char in _V2_HYPHENS}
    | {char: "0" for char in _V2_DIGITS}
    | {_V2_PRIVATE_CHAR_APOSTROPHE: "'", _V2_PRIVATE_CHAR_HYPHEN: "-"}
)
```

## Algorithm Changes

### normalize_text() - V2

**Before:**

1. Unicode normalize (NFKC)
2. IF language == "lb": preserve `[oe]'` patterns
3. FOR each OCR artifact char: isolate with spaces via regex
4. Apply normalization table (chars to spaces + digits to '0')
5. IF language == "lb": restore apostrophes

**After:**

1. Unicode normalize (NFKC)
2. **Preserve word-internal apostrophes/hyphens** (single regex with dictionary lookup)
   - Pattern: `(?<=[^\W_])(['`ʻ′‐‑–-])(?=[^\W_])` (combined apostrophe + hyphen variants)
   - Lambda callback: `lambda m: _V2_CHAR_TO_PRIVATE[m.group(1)]` (O(1) dictionary lookup)
   - Temporarily maps variants to private Unicode characters for protection
3. **Apply unified translation table** (single `str.translate()` call)
   - Normalizes all apostrophe variants → ASCII `'`
   - Normalizes all hyphen variants → ASCII `-`
   - Maps all digits → `'0'`
   - Restores protected apostrophes/hyphens from private characters

**Key optimizations:**

- Single `re.sub()` call (not separate calls for apostrophes and hyphens)
- O(1) dictionary lookup for character classification (not O(n) string membership)
- Unified translation table performs all character mappings in one pass (C-level optimized)

### subtokens() - V2

**Before:**

1. Lowercase (optional)
2. Normalize text (includes artifact isolation)
3. Split on whitespace
4. Filter by min_length

**After:**

1. Lowercase (optional)
2. Normalize text (no artifact isolation)
3. **Regex tokenization**: separate words from punctuation
   - Groups identical consecutive non-word characters together
   - Example: `'###'` stays as one token, not split into 3
4. Filter by min_length

## Benefits

### OCR Error Counting Accuracy

**Critical improvement**: Grouping identical consecutive symbols prevents error count inflation.

**Problem with ungrouped symbols:**

- Poor OCR scan produces: `"text□□□□□more"`
- Without grouping: `['text', '□', '□', '□', '□', '□', 'more']` = **5 unknown tokens**
- Quality score unfairly penalized by counting the same artifact 5 times

**Solution with grouped symbols:**

- Same scan: `"text□□□□□more"`
- With grouping: `['text', '□□□□□', 'more']` = **1 unknown token**
- Quality score accurately reflects **one** OCR artifact occurrence

**Real-world impact:**

- Repeated bullets (`•••••`), boxes (`□□□`), tildes (`~~~`), hashes (`###`) are common in poor scans
- These often appear in runs/sequences when OCR fails on graphical elements
- Counting each occurrence separately inflates error metrics
- Grouping provides a more accurate measure of distinct error types

### Maintainability

- **Simpler code**: No explicit artifact character lists to maintain
- **Fewer constants**: Reduced from ~10 character class constants to 6 (with optimized lookup table)
- **No language conditionals**: Removes `if language == "lb"` checks
- **Centralized mappings**: All character transformations in single translation table

### Performance

- **O(1) character classification**: Dictionary lookup instead of string membership tests
- **Single regex pass**: Combined pattern for apostrophe/hyphen preservation
- **Optimized translation**: `str.translate()` performs all mappings in one C-level operation
- **Memory efficient**: Pre-computed constants, no runtime allocations

### Robustness

- **Handles unknown characters**: Any punctuation/symbol automatically becomes separate token
- **Groups identical artifacts**: Repeated symbols (e.g., `'□□□'`, `'###'`) counted as one error, not multiple
- **Future-proof**: Works with new/unexpected characters without code changes
- **BloomFilter-driven**: The lexicon itself determines valid vs invalid tokens

### Linguistic Accuracy

- **Language-agnostic**: Single implementation for all languages
- **Preserves compounds**: `"well-known"`, `"peut-être"`, `"mother-in-law"`
- **Preserves contractions**: `"don't"`, `"c'est"`, `"O'Brien"`
- **Unicode-aware**: Supports accented characters automatically

### Clarity

- **Clear intent**: Regex pattern explicitly shows what's kept together vs separated
- **Predictable behavior**: Consistent rules across all languages
- **Better documentation**: Logic easier to explain and understand

## Backward Compatibility

### V1 Behavior

- **Unchanged**: V1.x.x logic remains exactly as before
- Version detection via `_extract_major_version()`
- V1 uses original whitespace-based tokenization

### V2 Breaking Changes

- **Token count may change**: Punctuation now separate tokens instead of removed
- **Single-letter elisions split**: `d'un` → `["d'", "un"]`, `l'auto` → `["l'", "auto"]`, `o'brien` → `["o'", "brien"]`
- **Multi-letter contractions preserved**: `don't` → `["don't"]`, `it's` → `["it's"]`, `qu'il` → `["qu'il"]`
- **Identical symbols grouped**: Consecutive identical non-word chars become single token (e.g., `'###'` not `['#', '#', '#']`)
- **Different token lists**: Apostrophes/hyphens now part of words in some cases
- **Requires BloomFilter rebuild**: V2 BloomFilters must be regenerated with new tokenization

## Testing

All test cases pass:

- ✅ **Single-letter elision splitting** (`d'un` → `["d'", "un"]`, `l'auto` → `["l'", "auto"]`, `o'brien` → `["o'", "brien"]`)
- ✅ **Multi-letter contraction preservation** (`don't`, `it's`, `we'll`, `qu'il`)
- ✅ Apostrophe preservation (English, French, Irish)
- ✅ Hyphen preservation (English, French, German)
- ✅ Punctuation as separate tokens
- ✅ OCR artifact detection
- ✅ **Identical symbol grouping** (`'###'`, `'□□□'`, `'~~~'`)
- ✅ Digit normalization
- ✅ Underscore sequence handling (`'___'`)
- ✅ Em-dash separation
- ✅ Leading/trailing apostrophe/hyphen handling
- ✅ Multiple internal hyphens
- ✅ Unicode letter support
- ✅ Mixed apostrophe/hyphen cases
- ✅ Internal apostrophes (`aujourd'hui`)

## Migration Guide

### For BloomFilter Generation

1. Use the new `subtokens()` function with `version="2.0.0"` or higher
2. Regenerate BloomFilters from clean Wikipedia text
3. Common punctuation (`,`, `.`, `!`, etc.) will now be in the BloomFilter
4. **Single-letter elisions** will be in the BloomFilter as separate tokens (e.g., `d'`, `l'`, `c'`)

### For Pipeline Users

- No code changes required
- Scores may differ slightly due to punctuation being counted
- Unknown token counts will change (punctuation now separate)
- **Artifact counting improved**: Repeated symbols count as single errors (e.g., `'□□□□□'` = 1 unknown, not 5)

## Implementation Details

### File Modified

- `impresso_pipelines/ocrqa/ocrqa_pipeline.py`

### Functions Changed

- `normalize_text()` - Simplified v2 logic
- `subtokens()` - Added regex tokenization for v2
- `_get_normalization_table()` - Updated docstring

### Constants Changed

- **Removed**: `_V2_QUOTES_PUNCT`, `_V2_ASCII_PUNCT`, `_V2_CHARS_TO_SPACE`, `_V2_BRACKETS_SPECIAL`, `_V2_UNICODE_PUNCT`, `_V2_DASH_CARET`, `_V2_SPECIAL_SYMBOLS`, `_V2_HYPHEN`, `_V2_OCR_ARTIFACTS`
- **Modified**: `_V2_APOSTROPHES` (removed double quotes), `_V2_NORMALIZATION_TABLE` (now unified translation table)
- **Added**:
  - `_V2_PRIVATE_CHAR_APOSTROPHE`, `_V2_PRIVATE_CHAR_HYPHEN` (for temporary protection)
  - `_V2_HYPHENS` (hyphen variants)
  - `_V2_CHAR_TO_PRIVATE` (O(1) lookup dictionary for character classification)

### Optimization Journey

The implementation went through several optimization passes:

1. **Initial implementation**: Separate `re.sub()` calls for apostrophes and hyphens
2. **Optimization 1**: Combined into single regex with callback function
3. **Optimization 2**: Moved private character restoration into translation table
4. **Optimization 3**: Moved all variant normalization into translation table
5. **Optimization 4 (final)**: Replaced conditional function with O(1) dictionary lookup

**Performance impact:**

- From: 2 regex calls + function with conditionals + multiple character mappings
- To: 1 regex call + dictionary lookup + single translation pass
- Result: Cleaner code, faster execution, better maintainability

### Docstring Updates

- Module docstring
- `normalize_text()` docstring with new examples
- `subtokens()` docstring with new examples
- `_get_normalization_table()` docstring

## Examples

### Complete Workflow Example

```python
from impresso_pipelines.ocrqa.ocrqa_pipeline import subtokens

# English text with contractions and compounds
text1 = "Don't forget: well-known writer's mother-in-law."
tokens1 = subtokens(text1, version="2.0.0")
# Result: ["don't", "forget", ":", "well-known", "writer's", "mother-in-law", "."]

# French text with elisions, apostrophes, and hyphens
text2 = "C'est l'après-midi, peut-être?"
tokens2 = subtokens(text2, version="2.0.0")
# Result: ["c'", "est", "l'", "après-midi", ",", "peut-être", "?"]
# Note: c' and l' split as single-letter elisions

# French text with multi-letter apostrophe
text3 = "Qu'il soit là aujourd'hui"
tokens3 = subtokens(text3, version="2.0.0")
# Result: ["qu'il", "soit", "là", "aujourd'hui"]
# Note: qu'il stays together (2 letters before apostrophe)

# OCR errors with artifacts - identical symbols grouped
text4 = "Good text~~~bad###errors□□□here"
tokens4 = subtokens(text4, version="2.0.0")
# Result: ["good", "text", "~~~", "bad", "###", "errors", "□□□", "here"]
# The '~~~', '###', and '□□□' will each be flagged as ONE unknown token
# This prevents inflating error counts from repeated OCR artifacts

# Mixed single and repeated artifacts
text5 = "text~error###more!problems"
tokens5 = subtokens(text5, version="2.0.0")
# Result: ["text", "~", "error", "###", "more", "!", "problems"]
# Single '~' and '!' are separate tokens, '###' grouped as one

# Names with apostrophes
text6 = "Meet O'Brien and O'Connor"
tokens6 = subtokens(text6, version="2.0.0")
# Result: ["meet", "o'", "brien", "and", "o'", "connor"]
# Single-letter elisions split consistently
```

## Performance

### Optimization Benefits

**Memory:**

- Reduced constant count (from ~10 to 6 well-organized constants)
- Pre-computed lookup dictionary eliminates runtime allocations
- Single unified translation table instead of multiple mapping operations

**Speed:**

- **O(1) dictionary lookups** instead of O(n) string membership tests (`char in string`)
- **Single regex pass** for both apostrophes and hyphens (not 2 separate calls)
- **C-level optimized `str.translate()`** performs all character mappings in one operation
- No conditional branches in hot path (lambda uses direct dictionary access)

**Scalability:**

- No O(n×m) artifact character loops (removed explicit artifact lists)
- Constant-time character classification regardless of input size
- Efficient for large-scale Wikipedia corpus processing

### Optimization Techniques Used

1. **Pre-computed constants**: `_V2_CHAR_TO_PRIVATE` dictionary built at module load time
2. **Dictionary merging**: Python 3.9+ `|` operator for clean dictionary combination
3. **Lambda functions**: Inline callback eliminates function call overhead
4. **Translation tables**: `str.maketrans()` and `str.translate()` leverage C implementation
5. **Regex backreferences**: `([^\w\s])\1*` efficiently groups identical consecutive characters

## Future Considerations

- Could add more apostrophe variants if needed (e.g., `ʼ` U+02BC)
- Could make apostrophe/hyphen preservation pattern configurable
- Could extend to other special characters (e.g., middle dot for Catalan)

## Credits

- Implementation: November 2025
- Discussion and design: User collaboration on regex patterns, Unicode handling, and linguistic requirements
- Testing: Comprehensive test suite covering multiple languages and edge cases

## References

- Unicode apostrophe variants: https://en.wikipedia.org/wiki/Apostrophe#Unicode
- Unicode dash variants: https://en.wikipedia.org/wiki/Dash#Unicode
- Python regex Unicode support: https://docs.python.org/3/library/re.html#re.UNICODE
