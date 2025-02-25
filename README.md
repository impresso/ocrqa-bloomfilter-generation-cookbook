# Bloom Word Unigram Filter Dictionary Generation

This project builds bloom filter dictionaries that include the following metadata:

- **Version:** A specific version identifier.
- **Language:** The language the dictionary is built for.
- **Model Name:** A short identifier (e.g., "wp" for Wikipedia).
- **False Positive Probability:** The target probability for false positive bloom filter hits.

The dictionaries are initially built in the `BUILD_DIR`. After building, they are copied
into a submodule that serves as a HuggingFace model repository. This setup ensures a
modular workflow that separates the build artifacts from the versioned model repository.

The repository also contains files that come from manual curation of word lists. In
order to prevent repeated manual curation of the same words, they are stored, even if
nothing is decided on them.

## File Types in the Repository

- All lexicon files are stored under `lex/<language>/`.
- All `*.txt` files are in UTF-8 format in NFKC normalization in lowercase.
- All `*.freq.tsv` files are two columns (first frequency, second word) separated by a tab.

There are three types of files that are used to generate the bloom filters:

- `*.rw.txt`: Text files with one word per line. These files are used to generate the
  bloom filters. The words are expected to be in lowercase.
- `*.nw.txt`: Text files with one word per line. These files contain words that should
  **never** be added to the bloom filter, even if they appear in other `*.rw.txt` files.
  The words are expected to be in lowercase.
- `*.freq.tsv`: Tab-separated files with two columns. The first column is the frequency
  of the word, and the second column is the word itself. These files are used to generate
  the bloom filters. The words will be converted to lowercase and normalized further
  during bloom filter creation.
- `unclear_words.txt`: Text files with one word per line. These files contain words that
  are unclear and need manual curation. The words are expected to be in lowercase. They
  are used to prevent repeated manual curation of the same words.

- `*.bloom`: Binary files that store the generated bloom filters.

## Prerequisites

- Python 3.x
- Make
- Git

## Installation

0. Install the required system packages:

   ```sh
   sudo apt install git git-lfs make
   ```

1. Clone the repository:

   ```sh
   git clone --recursive https://github.com/impresso/ocr-qa-lex-generation.git
   cd ocr-qa-lex-generation
   ```

2. Install the required Python packages:

   ```sh
   PIPENV_VENV_IN_PROJECT=enabled make setup
   ```

## Usage

### Building Bloom Filters

To build the bloom filters, run:

```sh
make all-blooms
```
