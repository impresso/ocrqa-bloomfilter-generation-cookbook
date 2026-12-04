# Contributing to OCR QA Lexicon Generation

Thank you for your interest in contributing to the OCR Quality Assessment Lexicon Generation project! This document provides comprehensive guidelines for contributing to the project.

## Table of Contents

- [Project Overview](#project-overview)
- [Development Setup](#development-setup)
- [Architecture](#architecture)
- [Bloom Filter Creation](#bloom-filter-creation)
- [Testing](#testing)
- [Code Quality](#code-quality)
- [Making Changes](#making-changes)
- [Submitting Changes](#submitting-changes)
- [Versioning](#versioning)
- [Troubleshooting](#troubleshooting)

## Project Overview

This project generates Bloom filter dictionaries for OCR (Optical Character Recognition) quality assessment. The Bloom filters are used to efficiently test whether words appear in language-specific lexicons, enabling rapid quality scoring of OCR-processed text.

### Key Features

- **Multi-language support**: German, French, English, Luxembourgish, and others
- **Adaptive frequency thresholds**: Length-based power-law decay for intelligent filtering
- **Version-aware normalization**: Supports both v1 and v2 text normalization
- **Language-specific handling**: Special support for Luxembourgish apostrophes
- **OCR artifact detection**: v2 normalization isolates artifacts as separate tokens
- **Comprehensive metadata**: Automatic JSON metadata file generation

### Dependencies

The project integrates with:

- **impresso-pipelines**: Uses normalization functions from the `ocrqa` module
- **impresso-cookbook**: Common utilities for S3, logging, and configuration
- **pybloomfilter**: Bloom filter implementation
- **smart_open**: Cloud storage support

## Development Setup

### Prerequisites

- Python 3.11 or 3.12
- pipenv for dependency management
- Git for version control
- Access to lexicon files (Wikipedia dumps, curated word lists)

### Initial Setup

1. **Clone the repository:**

   ```bash
   git clone https://github.com/impresso/ocr-qa-lex-generation.git
   cd ocr-qa-lex-generation
   ```

2. **Install dependencies:**

   ```bash
   pipenv install --dev
   ```

3. **Activate the virtual environment:**

   ```bash
   pipenv shell
   ```

4. **Verify installation:**
   ```bash
   make test
   ```

### Directory Structure

```
ocr-qa-lex-generation/
├── lib/                              # Core library code
│   └── ocrqa_create_bloom_filter.py # Main bloom filter creation script
├── lex/                              # Lexicon files by language
│   ├── de/                          # German lexicons
│   ├── fr/                          # French lexicons
│   ├── en/                          # English lexicons
│   └── lb/                          # Luxembourgish lexicons
├── tests/                           # Test suite
│   ├── test_bloom_filter_creation.py
│   └── README.md
├── configs/                         # Configuration files
│   ├── config-ocrqa-wp_v2.0.0-all.mk    # v2.0.0 configuration
│   ├── config-ocrqa-wp_v1.0.6-all.mk    # v1.0.6 configuration
│   └── README.md
├── cookbook/                        # Shared utilities (git submodule)
├── OCR-quality-assessment-unigram/  # HuggingFace model repository
├── Makefile                         # Build automation
├── Pipfile                          # Python dependencies
└── pytest.ini                       # Test configuration
```

## Architecture

### Bloom Filter Creation Pipeline

The bloom filter creation process follows these steps:

```
Input Files → File Sorting → Processing → Frequency Filtering →
Normalization → Token Extraction → Bloom Filter Creation →
Metadata Generation → Output Files
```

#### 1. Input File Types

**Frequency Files (`.freq.tsv`):**

```
1000    hello
500     world
200     test
```

- Tab-separated: `<count>\t<word>`
- Processed with adaptive frequency thresholds

**Real-Word Files (`.rw.txt`):**

```
## Comment line
important
critical
essential
```

- One word per line
- Lines starting with `##` are comments

**Non-Word Files (`.nw.txt`):**

```
## OCR errors to exclude
iii    # OCR error for 'm'
rn     # OCR error for 'm'
```

- Words to exclude from bloom filter
- Processed before other files

#### 2. Processing Order

Files are sorted to ensure non-word files are processed first:

```python
sorted_files = sorted(
    input_files,
    key=lambda f: 0 if f.endswith(".nw.txt") else 1
)
```

#### 3. Normalization Versions

**v1 Normalization (`--version 1`, filters 1.0.x):**

- All punctuation and special characters → spaces
- Example: `"hello~world"` → `['hello', 'world']`
- No language-specific handling

**v2 Normalization (2.0.0):**

- OCR artifacts isolated as separate tokens
- Example: `"hello~world"` → `['hello', '~', 'world']`
- Lowercased; word-internal apostrophes kept for all languages: `"ge'nt"` → `["ge'nt"]`

#### 4. Frequency Thresholds

**Adaptive Mode (Recommended):**

```python
threshold = max(min_frequency, adaptive_base_freq / word_length**adaptive_exponent)
```

Example with `base_freq=2500`, `exponent=2.0`, `min_freq=2`:
| Length | Threshold | Rationale |
|--------|-----------|-----------|
| 1 | 2500 | Very aggressive (short words need high freq) |
| 2 | 625 | Aggressive |
| 3 | 277 | Moderate |
| 5 | 100 | Gentle |
| 10 | 25 | Very gentle |
| 20+ | 2 | Floor (reaches min_frequency) |

**Legacy Mode:**

```python
threshold = single_char_min_frequency if word_length == 1 else min_frequency
```

#### 5. Language-Specific Calibration

| Language      | Corpus Size    | Base Freq | Exponent | Strategy        |
| ------------- | -------------- | --------- | -------- | --------------- |
| English       | ~6.8M articles | 3000      | 2.0      | Most aggressive |
| German        | ~2.8M articles | 2500      | 2.0      | Aggressive      |
| French        | ~2.5M articles | 2500      | 2.0      | Aggressive      |
| Luxembourgish | ~6K articles   | 100       | 1.5      | Gentle          |

### Integration with impresso-pipelines

The project depends on `impresso-pipelines` for normalization functions:

```python
from impresso_pipelines.ocrqa.ocrqa_pipeline import subtokens, normalize_text
```

**Key Functions Used:**

- `subtokens(text, version, language)`: Tokenize text with version-specific normalization
- `normalize_text(text, version, language)`: Normalize text without tokenization

**Why This Design?**

- **Single source of truth**: Normalization logic maintained in one place
- **Consistency**: Same normalization for filter creation and OCR QA pipeline
- **Version support**: Can create both v1 and v2 filters
- **Maintainability**: Bug fixes in one location

## Bloom Filter Creation

### Using Configuration Files

Configuration files provide pre-configured settings for different versions:

```bash
# Build with v2 normalization for German
make CONFIG_LOCAL_MAKE=configs/config-ocrqa-wp_v2.0.0-all.mk de-bloom

# Build all languages with v2.0.0
make CONFIG_LOCAL_MAKE=configs/config-ocrqa-wp_v2.0.0-all.mk all-blooms

# Build with v1.0.6 (legacy)
make CONFIG_LOCAL_MAKE=configs/config-ocrqa-wp_v1.0.6-all.mk de-bloom
```

### Manual Build

```bash
# Build German bloom filter with custom parameters
python3 lib/ocrqa_create_bloom_filter.py \
    --version 2 \
    --language de \
    -p 0.00001 \
    --frequency-threshold-mode adaptive \
    --adaptive-base-freq 2500.0 \
    --adaptive-exponent 2.0 \
    --min-frequency 2 \
    -o output.bloom \
    --log-file output.log \
    --log-lexicon output.lexicon.txt \
    --diagnose-bloom \
    lex/de/dewiki.unigram.freq.tsv.bz2 \
    lex/de/modern_spelling.rw.txt \
    lex/de/ocr_errors.nw.txt
```

### Command-Line Parameters

| Parameter                     | Description                                  | Default  |
| ----------------------------- | -------------------------------------------- | -------- |
| `--version`                   | Normalization version (1 or 2)               | 2        |
| `--language`                  | Language code (e.g., 'lb' for Luxembourgish) | None     |
| `-p, --probability`           | False positive probability                   | 0.001    |
| `--frequency-threshold-mode`  | 'adaptive' or 'legacy'                       | adaptive |
| `--adaptive-base-freq`        | Base frequency for power-law                 | 500.0    |
| `--adaptive-exponent`         | Decay exponent                               | 2.0      |
| `--min-frequency`             | Floor threshold for long words               | 2        |
| `--single-char-min-frequency` | Legacy mode single-char threshold            | 500      |
| `--diagnose-bloom`            | Test bloom filter after creation             | False    |
| `--log-lexicon FILE`          | Write all accepted words to file             | None     |
| `--git-version VERSION`       | Git version for metadata                     | None     |
| `--log-file FILE`             | Write log to file                            | None     |
| `--log-level LEVEL`           | DEBUG, INFO, WARNING or ERROR                | INFO     |
| `--config FILE`               | JSON configuration file                      | None     |

### Output Files

For output path `output.bloom`, the following files are created:

1. **`output.bloom`** - The bloom filter binary
2. **`output.bloom.json`** - Metadata file with configuration
3. **`output.bloom.log`** - Processing log
4. **`output.bloom.lexicon.txt`** - All accepted words (if `--log-lexicon` specified)

### Metadata File Example

```json
{
  "bloom_filter": {
    "path": "/path/to/output.bloom",
    "fp_probability": 0.00001,
    "word_count": 1234567
  },
  "normalization": {
    "version": "2.0.0",
    "language": "lb"
  },
  "frequency_threshold": {
    "mode": "adaptive",
    "min_frequency": 2,
    "adaptive_base_freq": 100.0,
    "adaptive_exponent": 1.5
  },
  "input_files": [
    "lex/lb/lbwiki.unigram.freq.tsv.bz2",
    "lex/lb/modern_spelling.rw.txt"
  ],
  "statistics": {
    "freq_words_read": 500000,
    "words_accepted": 450000,
    "subwords_accepted": 450000,
    "low_freq_excluded": 50000
  },
  "git_version": "v2.0.0-abc123",
  "created_at": "2025-11-03T16:45:13Z"
}
```

## Testing

### Running Tests

```bash
# Run all tests
make test

# Run with coverage report
make test-cov

# Run specific test class
pipenv run pytest tests/test_bloom_filter_creation.py::TestBloomFilterProcessor -v

# Run specific test
pipenv run pytest tests/test_bloom_filter_creation.py::TestBloomFilterProcessor::test_v2_normalization -v
```

### Test Coverage

The test suite includes 20 comprehensive tests:

**Core Functionality (16 tests):**

- Bloom filter creation and loading
- Adaptive vs legacy threshold calculation
- Non-word exclusion processing
- Real-word file processing
- v1 vs v2 normalization
- Luxembourgish apostrophe handling
- Metadata file generation
- Statistics tracking
- Low-frequency filtering
- Compressed file handling (.bz2)
- Multiple input files
- Diagnosis functionality

**Performance (1 test):**

- Threshold caching

**Edge Cases (3 tests):**

- Empty input handling
- Invalid format handling
- Comment line handling

### Writing New Tests

When adding new functionality:

1. Add test methods to the appropriate class in `tests/test_bloom_filter_creation.py`
2. Use descriptive names: `test_<functionality>_<expected_behavior>`
3. Add fixtures for test data if needed
4. Run tests locally before committing:
   ```bash
   make test
   ```

Example test structure:

```python
def test_new_feature(self, temp_dir, sample_freq_file):
    """Test that new feature works correctly."""
    bloom_path = str(temp_dir / "test.bloom")

    processor = BloomFilterProcessor(
        input_files=[sample_freq_file],
        bloom_path=bloom_path,
        version="2",
        # ... new parameters
    )
    processor.run()

    # Assertions
    assert expected_behavior
```

## Code Quality

### Running Quality Checks

```bash
# Run all quality checks (tests + lint + type-check)
make qa

# Run individual checks
make test        # Tests
make lint        # Linting with flake8
make type-check  # Type checking with mypy
```

### Coding Standards

**Style Guide:**

- Follow PEP 8
- Maximum line length: 88 characters
- Use type hints for function signatures
- Document all public functions with docstrings

**Example:**

```python
def process_file(
    self,
    path: str,
    version: str,
    language: Optional[str] = None
) -> None:
    """
    Process an input file and update word sets.

    Args:
        path: Path to the input file
        version: Normalization version ("1" or "2")
        language: Optional language code for special handling

    Raises:
        FileNotFoundError: If the input file doesn't exist
    """
    # Implementation
```

### Type Checking

The project uses type hints. Run mypy to check:

```bash
make type-check
```

Common patterns:

```python
from typing import Dict, List, Optional, Set, Any

def example(
    words: Set[str],
    config: Dict[str, Any],
    language: Optional[str] = None
) -> List[str]:
    ...
```

## Making Changes

### Branch Strategy

1. Create a feature branch:

   ```bash
   git checkout -b feature/your-feature-name
   ```

2. Make your changes with descriptive commits:

   ```bash
   git add .
   git commit -m "Add support for new normalization feature"
   ```

3. Keep commits atomic and focused

### Adding a New Language

To add support for a new language:

1. **Create language directory:**

   ```bash
   mkdir -p lex/XX  # XX = language code
   ```

2. **Add lexicon files:**

   ```bash
   # Frequency file from Wikipedia
   lex/XX/XXwiki.unigram.freq.tsv.bz2

   # Curated word lists
   lex/XX/modern_spelling.rw.txt
   lex/XX/old_spelling.rw.txt

   # OCR errors to exclude
   lex/XX/ocr_errors.nw.txt
   lex/XX/realword_ocr_errors.nw.txt
   ```

3. **Add to Makefile:**

   ```makefile
   # Add to LANGUAGE_LIST
   LANGUAGE_LIST ?= de fr en lb XX

   # Add language-specific configuration
   XX_LEX_FILES += lex/XX/XXwiki.unigram.freq.tsv.bz2
   XX_LEX_FILES += lex/XX/modern_spelling.rw.txt
   XX_MIN_FREQUENCY ?= 2
   XX_ADAPTIVE_BASE_FREQ ?= 2500.0  # Adjust based on corpus size
   XX_ADAPTIVE_EXPONENT ?= 2.0
     $(call log.info, XX_LEX_FILES)
   ```

4. **Update configuration file:**

   ```makefile
   # In configs/config-ocrqa-wp_v2.0.0-all.mk
   LANGUAGE_LIST := de fr en lb XX

   # Add language-specific overrides
   XX_MIN_FREQUENCY := 2
   XX_ADAPTIVE_BASE_FREQ := 2500.0
   XX_ADAPTIVE_EXPONENT := 2.0
   ```

5. **Build and test:**
   ```bash
   make CONFIG_LOCAL_MAKE=configs/config-ocrqa-wp_v2.0.0-all.mk XX-bloom
   ```

### Adding Language-Specific Normalization

If your language needs special handling (like Luxembourgish apostrophes):

1. **Update impresso-pipelines** (upstream repository):

   - Add language-specific logic to `normalize_text()` function
   - Add tests for the new behavior

2. **Update configuration:**

   ```makefile
   XX_LANGUAGE_CODE := XX  # Enables language-specific handling
   ```

3. **Test thoroughly:**
   ```bash
   # Test with language parameter
   pipenv run python -c "
   from impresso_pipelines.ocrqa.ocrqa_pipeline import subtokens
   print(subtokens('test-word', version='2', language='XX'))
   "
   ```

## Submitting Changes

### Pull Request Process

1. **Ensure all tests pass:**

   ```bash
   make qa
   ```

2. **Update documentation** if needed:

   - Update README.md for user-facing changes
   - Update CONTRIBUTING.md for development changes
   - Add comments for complex logic

3. **Create pull request:**

   - Provide clear description of changes
   - Reference any related issues
   - Include test results
   - Explain rationale for design decisions

4. **PR Checklist:**
   - [ ] Tests pass
   - [ ] Code follows style guidelines
   - [ ] Documentation updated
   - [ ] Commits are clean and descriptive
   - [ ] No merge conflicts

### Commit Message Guidelines

Format:

```
<type>: <short summary> (max 50 chars)

<detailed description if needed>

<footer with issue references>
```

Types:

- `feat`: New feature
- `fix`: Bug fix
- `docs`: Documentation changes
- `test`: Test additions or changes
- `refactor`: Code refactoring
- `perf`: Performance improvements
- `chore`: Maintenance tasks

Example:

```
feat: Add support for Italian language lexicon

- Add Italian frequency files from itwiki
- Configure adaptive thresholds for Italian corpus size
- Add Italian-specific curated word lists

Closes #123
```

## Versioning

### Version Numbering

The project uses semantic versioning: `MAJOR.MINOR.PATCH`

- **MAJOR**: Breaking changes (e.g., 1.x.x → 2.0.0)
- **MINOR**: New features, backward compatible (e.g., 2.0.0 → 2.1.0)
- **PATCH**: Bug fixes (e.g., 2.1.0 → 2.1.1)

### Normalization Versions

The normalization version is separate from the filter version: `1` (legacy,
all punctuation → spaces; filters 1.0.x) or `2` (OCR artifacts isolated;
filters 2.0.x). Set it with `--version 1|2` or `NORMALIZATION_VERSION`.

Filter versions and releases: see [RELEASE_PROCESS.md](RELEASE_PROCESS.md).

## Troubleshooting

### Common Issues

**Issue: Tests fail with import errors**

```bash
# Solution: Ensure dev dependencies are installed
pipenv install --dev
```

**Issue: Bloom filter creation fails with memory error**

```bash
# Solution: Reduce vocabulary size or increase system memory
# Or process in batches with smaller lexicon files
```

**Issue: Wrong normalization applied**

```bash
# Solution: Verify version parameter
python3 lib/ocrqa_create_bloom_filter.py --version 2 ...
```

**Issue: Apostrophe words (e.g. `ge'nt`) are split**

```bash
# Solution: Use normalization v2, which keeps word-internal apostrophes
python3 lib/ocrqa_create_bloom_filter.py --version 2 --language lb ...
```

**Issue: impresso-pipelines dependency not found**

```bash
# Solution: Check the pinned tag in the Pipfile
impresso-pipelines = {git = "https://github.com/impresso/impresso-pipelines.git", ref = "v0.6.0.0", extras = ["ocrqa"]}

# Then install exactly the locked versions (do not run `pipenv lock`)
pipenv sync --dev
```

### Getting Help

- **Issues**: Open a GitHub issue with details
- **Questions**: Use GitHub Discussions
- **Documentation**: Check README.md and config READMEs
- **Tests**: Look at test examples in `tests/test_bloom_filter_creation.py`

## Resources

### Related Documentation

- [Main README](README.md) - Project overview and usage
- [Configs README](configs/README.md) - Configuration file details
- [Tests README](tests/README.md) - Test suite documentation
- [impresso-pipelines](https://github.com/impresso/impresso-pipelines) - Normalization functions

### Key Files

- `lib/ocrqa_create_bloom_filter.py` - Main bloom filter creation script
- `Makefile` - Build automation and targets
- `configs/config-ocrqa-wp_v2.0.0-all.mk` - v2.0.0 configuration
- `tests/test_bloom_filter_creation.py` - Comprehensive test suite

## License

This project is part of the Impresso project and follows the same licensing terms.

---

Thank you for contributing to OCR QA Lexicon Generation! Your contributions help improve OCR quality assessment for historical newspaper collections.
