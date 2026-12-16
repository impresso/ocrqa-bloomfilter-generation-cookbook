# Contributing to ocrqa-bloomfilter-generation-cookbook

How to set up, change, test and submit code in this repository. What the
project does: [README.md](README.md); building filters:
[docs/MAKEFILE_GUIDE.md](docs/MAKEFILE_GUIDE.md); releasing:
[RELEASE_PROCESS.md](RELEASE_PROCESS.md).

## Table of Contents

- [Development Setup](#development-setup)
- [How the Builder Works](#how-the-builder-works)
- [Running the Builder Directly](#running-the-builder-directly)
- [Testing](#testing)
- [Code Quality](#code-quality)
- [Making Changes](#making-changes)
- [Submitting Changes](#submitting-changes)
- [Troubleshooting](#troubleshooting)

## Development Setup

### Prerequisites

- Python 3.12
- [uv](https://docs.astral.sh/uv/) for dependency management
- Git for version control
- Access to lexicon files (Wikipedia dumps, curated word lists)

### Initial Setup

1. **Clone the repository:**

   ```bash
   git clone https://github.com/impresso/ocrqa-bloomfilter-generation-cookbook.git
   cd ocrqa-bloomfilter-generation-cookbook
   ```

2. **Install the locked dependencies** (`uv sync` installs exactly what `uv.lock` pins;
   do not run `uv lock --upgrade` without a reason):

   ```bash
   git submodule update --init
   uv sync --dev
   ```

3. **Activate the virtual environment:**

   ```bash
   source .venv/bin/activate   # or prefix commands with `uv run`
   ```

4. **Verify installation:**
   ```bash
   make test
   ```

### Directory Structure

| Path                              | Content                                         |
| --------------------------------- | ----------------------------------------------- |
| `lib/`                            | Scripts; `ocrqa_create_bloom_filter.py` builds the filters |
| `lex/{de,fr,en,lb}/`              | Lexicon files                                   |
| `configs/`                        | Config files per version (see [configs/README.md](configs/README.md)) |
| `tests/`                          | pytest suite (see [tests/README.md](tests/README.md)) |
| `cookbook/`                       | Shared make recipes (submodule)                 |
| `OCR-quality-assessment-unigram/` | HuggingFace repository of published filters (submodule) |
| `build.d/`                        | Build output (not tracked)                      |

## How the Builder Works

`lib/ocrqa_create_bloom_filter.py` reads three kinds of input:

| Files                          | Format                              | Effect                                          |
| ------------------------------ | ----------------------------------- | ----------------------------------------------- |
| `*.freq.tsv` / `*.freq.tsv.bz2` | `<count>\t<word>[\t<tokenized>]`   | Word added if its count reaches the threshold for its length |
| `*.rw.txt`                     | one entry per line, `##` = comment  | Always added                                    |
| `*.nw.txt`                     | one entry per line, `##` = comment  | Never added; read first                         |

Normalization and tokenization come from `impresso-pipelines`
(`impresso_pipelines.ocrqa.ocrqa_pipeline.subtokens`), so filters and the OCR
QA pipeline treat text the same way. Normalization `1` turns all punctuation
into spaces (filters 1.0.x); `2` lowercases, keeps OCR artifacts and
punctuation as separate tokens and keeps word-internal apostrophes (filters
2.0.x). The normalization version is independent of the filter version.

Thresholds: [docs/ADAPTIVE_FREQUENCY_THRESHOLD.md](docs/ADAPTIVE_FREQUENCY_THRESHOLD.md).

## Running the Builder Directly

Normally `make` runs the builder (see [docs/MAKEFILE_GUIDE.md](docs/MAKEFILE_GUIDE.md)).
To run it directly:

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

The `.bloom.json` file records the parameters and statistics of the build;
see any `build.d/*/*.bloom.json` for an example.

## Testing

### Running Tests

```bash
# Run all tests
make test

# Run with coverage report
make test-cov

# Run specific test class
uv run pytest tests/test_bloom_filter_creation.py::TestBloomFilterProcessor -v

# Run specific test
uv run pytest tests/test_bloom_filter_creation.py::TestBloomFilterProcessor::test_v2_normalization -v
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
   XX_LANGUAGE_CODE := XX            # passes --language XX to the builder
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

2. **Pin the new `impresso-pipelines` tag** in `pyproject.toml` and set
   `XX_LANGUAGE_CODE := XX` in the Makefile.

3. **Test thoroughly:**
   ```bash
   # Test with language parameter
   uv run python -c "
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

## Troubleshooting

### Common Issues

**Issue: Tests fail with import errors**

```bash
# Solution: Ensure dev dependencies are installed
uv sync --dev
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
# Solution: Check the pinned tag in pyproject.toml ([tool.uv.sources])
impresso-pipelines = { git = "https://github.com/impresso/impresso-pipelines.git", tag = "v0.6.0.0" }

# Then install exactly the locked versions 
uv sync --dev
```

### Getting Help

Open a GitHub issue. Test examples: `tests/test_bloom_filter_creation.py`.

## License

This project is part of the Impresso project and follows the same licensing terms.
