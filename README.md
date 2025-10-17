# Bloom Word Unigram Filter Dictionary Generation

This project aims to create efficient and accurate bloom filter dictionaries for various
languages to support OCR quality assessment by looking at known/unknown words.
The dictionaries are built using word lists and frequency data derived from Wikipedia.

This repository also contains functionality to manually curate word lists from processed
data in a simple keyboard terminal interface.

## New Feature: Adaptive Frequency Thresholds (v1.2 - Aggressive)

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

**Documentation:**

- [SUMMARY_v1.2.md](SUMMARY_v1.2.md) - Quick overview
- [AGGRESSIVE_THRESHOLDS_UPDATE.md](AGGRESSIVE_THRESHOLDS_UPDATE.md) - Full rationale
- [ADAPTIVE_FREQUENCY_THRESHOLD.md](ADAPTIVE_FREQUENCY_THRESHOLD.md) - Complete guide

## Metadata and Structure

The dictionaries include the following metadata:

- **Version:** The current version is `1.0.5`.
- **Language:** Supported languages include English (`en`), French (`fr`), and German (`de`).
- **Model Name:** `ocr-qa` is the model identifier.
- **False Positive Probability:** The target probability is set to `0.01`.

A concrete file path example for a bloom filter dictionary is
`build.d/fp_prob_0.01/ocrqa-wp_v1.0.5-en.bloom`.
The log file of the bloom filer generation process contains more details and can be found at
`build.d/fp_prob_0.01/ocrqa-wp_v1.0.5-en.log`.

The dictionaries are initially built in the `build.d/` directory via make and then copied
into a submodule that serves as a HuggingFace model repository.

## File Types

- All lexicon files are stored under `lex/<language>/`.
- All files are in UTF-8 format with NFKC normalization in lowercase.

Types of files used to generate the bloom filters:

- `*.rw.txt`: Words to include in the bloom filter (one per line).
- `*.nw.txt`: Words to exclude from the bloom filter (one per line).
- `*.freq.tsv`: Tab-separated frequency data (frequency, word).
- `unclear_words.txt`: Words needing manual curation.
- `*.bloom`: Generated bloom filter binary files.

## Directory Structure

```
ocr-qa-lex-generation/
├── build.d/                  # Directory for bloom filters build artifacts (not tracked)
├── lib/                      # CLI scripts and Python modules
├── lex/                      # Lexicon files
│   ├── en/                   # English language
│   ├── fr/                   # French language
│   └── de/                   # German language
├── cookbook/                 # Submodule with make build recipes
├── cookbook-repo-addons/     # Project-specific make recipes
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

## Usage

### Building Bloom Filters

```sh
pipenv shell
make en-bloom # create a bloom filter for English
make all-blooms # create bloom filters for all languages as defined in the Makefile
```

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
