# Bloom Word Unigram Filter Dictionary Generation

This project aims to create efficient and accurate bloom filter dictionaries for various
languages to support OCR quality assessment by looking at known/unknown words.
The dictionaries are built using word lists and frequency data derived from Wikipedia.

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

## Submodules

This repository uses Git submodules for dependencies and external resources.

### Managing Submodules

After cloning the repository:

```sh
git submodule update --init
```

To update submodules:

```sh
git submodule update --remote
```

To add a new submodule:

```sh
git submodule add <repository-url> <path>
```

To remove a submodule:

1. Remove the entry from `.gitmodules`
2. Remove the submodule directory
3. Run:
   ```sh
   git rm --cached <path>
   rm -rf .git/modules/<path>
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
make all-blooms
```

To run tests:

```sh
make test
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
