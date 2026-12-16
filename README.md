# Bloom Word Unigram Filter Dictionary Generation

This project aims to create efficient and accurate bloom filter dictionaries for various
languages to support OCR quality assessment by looking at known/unknown words.
The dictionaries are built using word lists and frequency data derived from Wikipedia.

This repository also contains functionality to manually curate word lists from processed
data in a simple keyboard terminal interface.

## Quick Start with Unified Configs

The easiest way to work with this project is using the unified language-specific configuration files:

```bash
# French workflow with the config of the latest release (build → test)
CFG=configs/config-ocrqa-wp_v2.0.1-fr.mk

# 1. Build bloom filter
make CONFIG_LOCAL_MAKE=$CFG fr-bloom

# 2. Test the local filter on a text sample
python lib/check_words_bloom.py --mode text sample.txt \
    build.d/fp_prob_0.00005_base_2500.0/ocrqa-wp_v2.0.1-fr.bloom --pretty
```

Published filters are never replaced: `deploy-<lang>-bloom` refuses a file name
that already exists in the HuggingFace repository. To publish, create configs
for a new version first (see [RELEASE_PROCESS.md](RELEASE_PROCESS.md)).

Configs exist per language (`config-ocrqa-wp_v{VERSION}-{lang}.mk`) and for
batch builds (`-all.mk`); see [configs/README.md](configs/README.md). Targets
and variables (including `wiki-unigram-{lang}` to generate Wikipedia frequency
dumps): [docs/MAKEFILE_GUIDE.md](docs/MAKEFILE_GUIDE.md).

## How It Works

A word from a Wikipedia frequency list (`lex/{lang}/*.freq.tsv.bz2`) enters the
filter only if its frequency reaches a threshold that falls with word length
(`max(min_freq, base / length^exponent)`), so short OCR noise is kept out while
rare long words stay in. Curated lists add real words (`*.rw.txt`) and remove
non-words (`*.nw.txt`). Each filter comes with a `.bloom.json` file recording
all build parameters.

Lexicon files are UTF-8, NFKC normalized and lowercase. Lines of `*.rw.txt` and
`*.nw.txt` are normalized but not tokenized (one line is one entry);
frequency-list entries are normalized and tokenized.

Details: [docs/DETAILED_APPROACH.md](docs/DETAILED_APPROACH.md),
[docs/ADAPTIVE_FREQUENCY_THRESHOLD.md](docs/ADAPTIVE_FREQUENCY_THRESHOLD.md).

## Installation

1. Install system requirements:

   ```sh
   sudo apt install git git-lfs make
   git lfs install
   ```

2. Clone the repository:

   ```sh
   git clone --recursive https://github.com/impresso/ocrqa-bloomfilter-generation-cookbook.git
   cd ocrqa-bloomfilter-generation-cookbook
   git submodule update --init
   git lfs pull
   ```

3. Install Python packages:
   ```sh
   PIPENV_VENV_IN_PROJECT=enabled make setup
   ```

## Lexicon Curation

Unknown words come from production OCR QA results on S3 or from checking
frequency lists against a filter; both are classified in a terminal UI and
merged into the lexicon files. See
[docs/LEXICON_CURATION_WORKFLOWS.md](docs/LEXICON_CURATION_WORKFLOWS.md).

## Documentation

| Document                                                                 | Content                                          |
| ------------------------------------------------------------------------ | ------------------------------------------------ |
| [docs/MAKEFILE_GUIDE.md](docs/MAKEFILE_GUIDE.md)                         | Build targets and variables                      |
| [docs/ADAPTIVE_FREQUENCY_THRESHOLD.md](docs/ADAPTIVE_FREQUENCY_THRESHOLD.md) | Length-based frequency thresholds            |
| [docs/LEXICON_CURATION_WORKFLOWS.md](docs/LEXICON_CURATION_WORKFLOWS.md) | Finding and curating unknown words               |
| [docs/CHECK_WORDS_BLOOM.md](docs/CHECK_WORDS_BLOOM.md)                   | Checking words and texts against a filter        |
| [docs/EXTRACT_CANONICAL_TEXT.md](docs/EXTRACT_CANONICAL_TEXT.md)         | Extracting text from canonical page data         |
| [docs/REPOSITORY_OVERVIEW.md](docs/REPOSITORY_OVERVIEW.md)               | The four related repositories                    |
| [docs/DETAILED_APPROACH.md](docs/DETAILED_APPROACH.md)                   | The overall approach             |
| [configs/README.md](configs/README.md)                                   | Config files                                     |
| [docs/history/](docs/history/)                                           | Development notes; may not match the current state |

## Releases

Filter versions and their changes are listed in [CHANGELOG.md](CHANGELOG.md).
To publish a new version, follow [RELEASE_PROCESS.md](RELEASE_PROCESS.md).

## Contributing

See [CONTRIBUTING.md](CONTRIBUTING.md) for development setup, tests and pull
requests.
