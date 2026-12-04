# Bloom Word Unigram Filter Dictionary Generation

This project aims to create efficient and accurate bloom filter dictionaries for various
languages to support OCR quality assessment by looking at known/unknown words.
The dictionaries are built using word lists and frequency data derived from Wikipedia.

This repository also contains functionality to manually curate word lists from processed
data in a simple keyboard terminal interface.

## Quick Start with Unified Configs

The easiest way to work with this project is using the unified language-specific configuration files:

```bash
# Complete French workflow (build → test → production)
CFG=configs/config-ocrqa-wp_v2.0.0-fr.mk

# 1. Build bloom filter
make CONFIG_LOCAL_MAKE=$CFG fr-bloom

# 2. Test with locally built filter
make CONFIG_LOCAL_MAKE=$CFG USE_LOCAL_BLOOM=true extract-fr

# 3. Deploy to HuggingFace Bloom filter repository
make CONFIG_LOCAL_MAKE=$CFG deploy-fr-bloom

# 4. Use in production
make CONFIG_LOCAL_MAKE=$CFG extract-fr triage-fr
```

**Available unified configs:** `config-ocrqa-wp_v2.0.0-{fr,de,en,lb}.mk`

See [configs/README.md](configs/README.md) for complete documentation.

## Adaptive Frequency Thresholds

The bloom filter generation now supports **adaptive frequency thresholds** that adjust based on word length, following linguistic principles from Zipf's law. The defaults are optimized for **Wikipedia-scale corpora** based on empirical analysis of real German Wikipedia frequencies.

**Key features:**

- 🎯 **Quadratic decay** (exponent=2.0): aggressive filtering for short words
- 📊 **Data-driven defaults**: validated against German Wikipedia top 37 words (all pass)
- 🔧 **Smooth transition**: 2-char needs 125 occurrences, 15+ char needs only 2
- ✅ **Optimized for OCR QA**: filters 60-80% more short-word OCR noise vs previous versions

**Quick start:**

```bash
# Default adaptive mode (Wikipedia-scale, aggressive filtering)
python lib/ocrqa_create_bloom_filter.py -o lexicon.bloom input.freq.tsv words.rw.txt

# For smaller corpora (10-50M tokens)
python lib/ocrqa_create_bloom_filter.py -o lexicon.bloom \
    --adaptive-base-freq 200 --adaptive-exponent 1.5 input.freq.tsv words.rw.txt

# Legacy mode (backward compatible)
python lib/ocrqa_create_bloom_filter.py -o lexicon.bloom \
    --frequency-threshold-mode legacy input.freq.tsv words.rw.txt
```

Write all words of the filter to a sorted text file with `--log-lexicon FILE`
(the Makefile does this by default: `*.bloom.lexicon.txt`).

**Documentation:** [docs/ADAPTIVE_FREQUENCY_THRESHOLD.md](docs/ADAPTIVE_FREQUENCY_THRESHOLD.md)
(method), [docs/MAKEFILE_GUIDE.md](docs/MAKEFILE_GUIDE.md) (variables and
per-language values).

## Metadata and Structure

The dictionaries include the following metadata:

- **Version:** Current versions are `2.0.0` (v2 normalization) and `1.0.6` (v1 legacy).
- **Normalization Version:** Integer indicating algorithm: `1` (punctuation→spaces) or `2` (OCR artifacts isolated).
- **Language:** Supported languages include English (`en`), French (`fr`), German (`de`), and Luxembourgish (`lb`).
- **Model Name:** `ocrqa-wp` is the model identifier (OCR QA - Word Probability).
- **False Positive Probability:** Configurable, typically `0.00001` (1 in 100,000) or `0.00005`.
- **Adaptive Base Frequency:** Language-specific threshold calibration (e.g., 2500.0 for French, 500.0 for Luxembourgish).

File path examples:

```
build.d/fp_prob_0.00005_base_2500.0/ocrqa-wp_v2.0.0-fr.bloom      # v2 French bloom filter
build.d/fp_prob_0.00005_base_2500.0/ocrqa-wp_v2.0.0-fr.bloom.log  # Build log
build.d/fp_prob_0.00005_base_2500.0/ocrqa-wp_v2.0.0-fr.bloom.json # Metadata file
```

The build directory structure includes both `FP_PROB` and `ADAPTIVE_BASE_FREQ` to ensure different threshold configurations can coexist without conflicts. The bloom filters include comprehensive metadata JSON files documenting all build parameters for reproducibility.

## File Types

- All lexicon files are stored under `lex/<language>/`.
- All files are in UTF-8 format with NFKC normalization in lowercase.

Types of files used to generate the bloom filters:

- `*.rw.txt`: Real words to include in the bloom filter (one per line, normalized but NOT tokenized).
- `*.nw.txt`: Non-words to exclude from the bloom filter (one per line, normalized but NOT tokenized).
- `*.freq.tsv`: Tab-separated frequency data (frequency, word, tokenized).
- `unclear_words.txt`: Words needing manual curation.
- `*.bloom`: Generated bloom filter binary files.

**Processing differences:**

- **`.rw.txt` and `.nw.txt` files**: Each line is normalized (apostrophe/hyphen variants → ASCII, digits → 0) but treated as a single word. This gives curators control: to include/exclude `it's` as one entry, put it on one line; to include/exclude `it` and `'s` separately, put them on separate lines.
- **`.freq.tsv` files**: Words are normalized AND tokenized (split on spaces, handle elisions, separate punctuation).

## Directory Structure

```
ocr-qa-lex-generation/
├── build.d/                  # Directory for bloom filters build artifacts (not tracked)
├── configs/                  # Configuration files for reproducible builds
│   ├── config-ocrqa-wp_v2.0.0-fr.mk   # French unified config (build + pipeline)
│   ├── config-ocrqa-wp_v2.0.0-de.mk   # German unified config (build + pipeline)
│   ├── config-ocrqa-wp_v2.0.0-en.mk   # English unified config (build + pipeline)
│   ├── config-ocrqa-wp_v2.0.0-lb.mk   # Luxembourgish unified config (build + pipeline)
│   ├── config-ocrqa-wp_v2.0.0-all.mk  # v2 multi-language build config (recommended)
│   ├── config-ocrqa-wp_v1.0.6-all.mk  # v1 multi-language build config (legacy)
│   └── README.md             # Configuration documentation and workflow guide
├── lib/                      # CLI scripts and Python modules
├── lex/                      # Lexicon files
│   ├── en/                   # English language
│   ├── fr/                   # French language
│   └── de/                   # German language
├── tests/                    # Test suite
├── cookbook/                 # Submodule with make build recipes
├── cookbook-repo-addons/     # Project-specific make recipes (see MIGRATION.md)
├── Makefile                  # Project build file
├── Pipfile                   # Python dependency management
├── Pipfile.lock              # Exact dependency versions
├── README.md                 # This file
├── requirements.txt          # Python requirements
└── unclear_words.txt         # Words needing curation
```

## Installation

1. Install system requirements:

   ```sh
   sudo apt install git git-lfs make
   git lfs install
   ```

2. Clone the repository:

   ```sh
   git clone --recursive https://github.com/impresso/ocr-qa-lex-generation.git
   cd ocr-qa-lex-generation
   git submodule update --init
   git lfs pull
   ```

3. Install Python packages:
   ```sh
   PIPENV_VENV_IN_PROJECT=enabled make setup
   ```

## Lexicon Development and Curation

This repository supports two complementary workflows for developing and curating lexicons:

1. **Analyze OCR QA Results**: Extract unknown words from production OCR processing results (typically stored on S3) to improve bloom filters based on real-world feedback.

2. **Check Frequency Dictionaries**: Proactively test bloom filter coverage against Wikipedia frequency dictionaries to identify systematic gaps before deployment.

Both workflows use the same interactive curation tools to classify words into different lexicon categories (real words, OCR errors, old spellings, etc.).

**📖 See [docs/LEXICON_CURATION_WORKFLOWS.md](docs/LEXICON_CURATION_WORKFLOWS.md) for detailed documentation** of both approaches, including:

- Complete workflow descriptions
- Command examples for each approach
- Best practices and tips
- Combined workflow recommendations

## Usage

### Building Bloom Filters

#### Basic Usage

```sh
pipenv shell
make en-bloom # create a bloom filter for English
make all-blooms # create bloom filters for all languages as defined in the Makefile
```

#### Using Configuration Files (Recommended)

Configuration files provide complete, pre-configured settings for reproducible builds and testing.

##### Language-Specific Unified Configs (BEST for single-language workflows)

Use these for complete control over a single language, from building to testing to production:

```sh
# Build French bloom filter
make CONFIG_LOCAL_MAKE=configs/config-ocrqa-wp_v2.0.0-fr.mk fr-bloom

# Test with locally built filter
make CONFIG_LOCAL_MAKE=configs/config-ocrqa-wp_v2.0.0-fr.mk USE_LOCAL_BLOOM=true extract-fr

# Use production HuggingFace filter (default)
make CONFIG_LOCAL_MAKE=configs/config-ocrqa-wp_v2.0.0-fr.mk extract-fr triage-fr
```

**Available language-specific configs:**

- **`configs/config-ocrqa-wp_v2.0.0-fr.mk`**: Complete French configuration

  - Build settings: VERSION=2.0.0, adaptive thresholds (base=2500, exp=2.0)
  - Pipeline settings: FedGazFr newspaper, French bloom filter selection
  - Toggle: `USE_LOCAL_BLOOM=true` for testing, `false` for production (default)

- **`configs/config-ocrqa-wp_v2.0.0-de.mk`**: Complete German configuration

  - Build settings: VERSION=2.0.0, adaptive thresholds (base=2500, exp=2.0)
  - Pipeline settings: FedGazDe newspaper, German bloom filter selection
  - Toggle: `USE_LOCAL_BLOOM=true` for testing

- **`configs/config-ocrqa-wp_v2.0.0-en.mk`**: Complete English configuration

  - Build settings: VERSION=2.0.0, adaptive thresholds (base=4000, exp=2.72)
  - Most aggressive filtering (largest Wikipedia corpus)

- **`configs/config-ocrqa-wp_v2.0.0-lb.mk`**: Complete Luxembourgish configuration
  - Build settings: VERSION=2.0.0, adaptive thresholds (base=500, exp=2.0)
  - Gentlest filtering (smallest Wikipedia corpus)
  - Luxembourgish-specific apostrophe handling

##### Multi-Language Build Configs (BEST for batch builds)

Use these for building multiple bloom filters at once:

```sh
# Build all v2.0.0 bloom filters
make CONFIG_LOCAL_MAKE=configs/config-ocrqa-wp_v2.0.0-all.mk all-blooms

# Build specific language with multi-language config
make CONFIG_LOCAL_MAKE=configs/config-ocrqa-wp_v2.0.0-all.mk de-bloom

# Build with v1 normalization (legacy compatibility)
make CONFIG_LOCAL_MAKE=configs/config-ocrqa-wp_v1.0.6-all.mk de-bloom
```

**Available multi-language configs:**

- **`configs/config-ocrqa-wp_v2.0.0-all.mk`**: Modern v2 normalization (build settings only)

  - Languages: German, French, English, Luxembourgish
  - Adaptive thresholds optimized for Wikipedia-scale corpora
  - Recommended for new projects

- **`configs/config-ocrqa-wp_v1.0.6-all.mk`**: Legacy v1 normalization (build settings only)
  - Languages: German, French, English
  - Simple punctuation-to-spaces normalization
  - For backward compatibility

See [configs/README.md](configs/README.md) for detailed configuration documentation and workflow guide.

#### Custom Configuration

You can create your own `config.local.mk` file for personal settings:

```sh
cp config.local.mk.example config.local.mk
# Edit config.local.mk with your settings
make de-bloom  # Uses config.local.mk automatically
```

**Note:** `config.local.mk` is ignored by git for personal/sensitive settings.

#### Command-Line Overrides

Override specific variables on the command line:

```sh
# Use different normalization version
make NORMALIZATION_VERSION=1 de-bloom

# Adjust filtering aggressiveness
make de_ADAPTIVE_BASE_FREQ=200 de_ADAPTIVE_EXPONENT=1.5 de-bloom

# Build with specific output version
make VERSION=2.0.1 all-blooms
```

For complete details, see [CONTRIBUTING.md](CONTRIBUTING.md).

## Documentation

| Document                                                                 | Content                                          |
| ------------------------------------------------------------------------ | ------------------------------------------------ |
| [docs/MAKEFILE_GUIDE.md](docs/MAKEFILE_GUIDE.md)                         | Build targets and variables                      |
| [docs/ADAPTIVE_FREQUENCY_THRESHOLD.md](docs/ADAPTIVE_FREQUENCY_THRESHOLD.md) | Length-based frequency thresholds            |
| [docs/LEXICON_CURATION_WORKFLOWS.md](docs/LEXICON_CURATION_WORKFLOWS.md) | Finding and curating unknown words               |
| [docs/CHECK_WORDS_BLOOM.md](docs/CHECK_WORDS_BLOOM.md)                   | Checking words and texts against a filter        |
| [docs/EXTRACT_CANONICAL_TEXT.md](docs/EXTRACT_CANONICAL_TEXT.md)         | Extracting text from canonical page data         |
| [docs/REPOSITORY_OVERVIEW.md](docs/REPOSITORY_OVERVIEW.md)               | The four related repositories                    |
| [docs/DETAILED_APPROACH.md](docs/DETAILED_APPROACH.md)                   | The overall approach (talk material)             |
| [configs/README.md](configs/README.md)                                   | Config files                                     |
| [docs/history/](docs/history/)                                           | Development notes; may not match the current state |

## Releases

Filter versions and their changes are listed in [CHANGELOG.md](CHANGELOG.md).
To publish a new version, follow [RELEASE_PROCESS.md](RELEASE_PROCESS.md).

## Contributing

1. Fork the repository on GitHub.
2. Clone your fork:
   ```sh
   git clone https://github.com/your-username/ocr-qa-lex-generation.git
   cd ocr-qa-lex-generation
   ```
3. Create a feature branch:
   ```sh
   git checkout -b feature-or-bugfix-name
   ```
4. Make and commit changes:
   ```sh
   git commit -am "Description of the feature or fix"
   ```
5. Push to your fork:
   ```sh
   git push origin feature-or-bugfix-name
   ```
6. Open a pull request and describe your changes.

Thank you for your contributions!
