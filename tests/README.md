# Test Suite for ocrqa-bloomfilter-generation-cookbook

This directory contains comprehensive tests for the bloom filter creation functionality.

## Test Files

### `test_bloom_filter_creation.py`

Comprehensive test suite covering all aspects of bloom filter creation (20 tests).

#### **TestBloomFilterProcessor** (16 tests)

- ✅ Basic bloom filter creation
- ✅ Adaptive threshold calculation (power-law decay)
- ✅ Legacy threshold calculation (binary mode)
- ✅ Non-word exclusion (.nw.txt files)
- ✅ Real-word processing (.rw.txt files)
- ✅ v1 normalization (all punctuation → spaces)
- ✅ v2 normalization (OCR artifacts isolated)
- ✅ Luxembourgish apostrophe handling
- ✅ Luxembourgish without language parameter
- ✅ Metadata file generation and content
- ✅ Statistics tracking
- ✅ Low-frequency word filtering
- ✅ Compressed file handling (.bz2)
- ✅ Lexicon file output
- ✅ Multiple input files
- ✅ Bloom filter diagnosis

#### **TestThresholdCaching** (1 test)

- ✅ Threshold cache performance

#### **TestEdgeCases** (3 tests)

- ✅ Empty input files
- ✅ Invalid frequency file format
- ✅ Comment lines ignored

### `test_adaptive_threshold.py`

Tests for adaptive frequency threshold calculations using power-law decay.

### `test_log_lexicon_feature.py`

Tests for lexicon file output functionality (`--log-lexicon` feature).

### `test_new_aggressive_thresholds.py`

Tests for updated aggressive threshold configurations.

### `test_ocr_artifact_detection.py`

Tests for OCR artifact detection and normalization (2 tests):

- ✅ Artifact preservation in v2 normalization
- ✅ Normal punctuation removal behavior

## Running Tests

### Run All Tests

```bash
make test
```

### Run with Coverage Report

```bash
make test-cov
```

### Run Specific Test Class

```bash
pipenv run pytest tests/test_bloom_filter_creation.py::TestBloomFilterProcessor -v
```

### Run Specific Test

```bash
pipenv run pytest tests/test_bloom_filter_creation.py::TestBloomFilterProcessor::test_v2_normalization -v
```

### Run with Verbose Output

```bash
pipenv run pytest tests/ -v --tb=short
```

## Test Organization

Tests are organized into three main classes:

1. **TestBloomFilterProcessor**: Core functionality tests
2. **TestThresholdCaching**: Performance and caching tests
3. **TestEdgeCases**: Error handling and edge case tests

Each test uses pytest fixtures to create temporary directories and test files.

## Test Fixtures

### `temp_dir`

Creates a temporary directory for test files that is automatically cleaned up after each test.

### `sample_freq_file`

Creates a sample frequency file (`.freq.tsv`) with various word frequencies.

### `sample_realword_file`

Creates a sample real-word file (`.rw.txt`) with curated vocabulary.

### `sample_nonword_file`

Creates a sample non-word file (`.nw.txt`) with OCR errors to exclude.

## Key Test Scenarios

### Normalization Testing

**v1 vs v2 Comparison:**

```python
# v1: "hello~world" → ['hello', 'world']
def test_v1_normalization()

# v2: "hello~world" → ['hello', '~', 'world']
def test_v2_normalization()
```

### Language-Specific Testing

**Luxembourgish Apostrophe:**

```python
# With language="lb": "ge'nt" → ["ge'nt"]
def test_luxembourgish_apostrophe()

# Without language: "ge'nt" → ['ge', 'nt']
def test_luxembourgish_without_language_param()
```

### Threshold Testing

**Adaptive Mode:**

```python
# base_freq=500, exponent=2.0
# 1-char: 500, 2-char: 125, 3-char: 55
def test_adaptive_threshold_calculation()
```

**Legacy Mode:**

```python
# Single-char: 500, Multi-char: 2
def test_legacy_threshold_calculation()
```

## Code Coverage

Run coverage report:

```bash
make test-cov
```

This generates:

- Terminal coverage report
- HTML coverage report in `htmlcov/index.html`

## Continuous Integration

Tests are designed to be run in CI/CD pipelines:

```bash
# Run all quality checks
make qa
```

This runs:

1. All tests
2. Linting (flake8)
3. Type checking (mypy)

## Adding New Tests

When adding new functionality:

1. Create test methods in the appropriate class
2. Use descriptive test names: `test_<functionality>_<expected_behavior>`
3. Add fixtures if needed for test data
4. Run tests locally before committing:
   ```bash
   make test
   ```

## Test Data

Tests use temporary files created on-the-fly with realistic data:

- Frequency files with various frequency counts
- Real-word files with curated vocabulary
- Non-word files with OCR errors
- Compressed files (.bz2)

All test data is automatically cleaned up after tests complete.

## Debugging Failed Tests

### View full traceback

```bash
pipenv run pytest tests/ -v --tb=long
```

### Stop at first failure

```bash
pipenv run pytest tests/ -x
```

### Run only failed tests from last run

```bash
pipenv run pytest tests/ --lf
```

### Print output during test

```bash
pipenv run pytest tests/ -v -s
```

## Performance

Tests are designed to be fast:

- All 20 tests complete in < 1 second
- Uses temporary in-memory operations where possible
- No external dependencies required

## Dependencies

Test dependencies (in `Pipfile` dev-packages):

- `pytest~=7.2` - Testing framework
- `pytest-cov~=4.0` - Coverage reporting
- `flake8~=6.0` - Linting
- `mypy~=1.2` - Type checking
