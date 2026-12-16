# Copilot Agent Instructions — ocrqa-bloomfilter-generation-cookbook

## Project Purpose

This repo builds **Bloom filter dictionaries** for OCR quality assessment in the [impresso project](https://impresso-project.ch/). Filters classify scanned newspaper words as "known" or "unknown" to detect OCR errors. Languages: German (`de`), French (`fr`), English (`en`), Luxembourgish (`lb`), Dutch (`nl`).

## Architecture Overview

Four-repo ecosystem:

1. **This repo** — generates Bloom filters from Wikipedia frequency data + curated word lists
2. **HuggingFace Hub** (`OCR-quality-assessment-unigram`) — distributes production filters
3. **impresso-pipelines** — provides normalization/tokenization (Python package dependency)
4. **impresso-ocr-qa-unigram** — consumes filters for mass document processing via S3

## Key Files & Directories

| Path                               | Purpose                                                        |
| ---------------------------------- | -------------------------------------------------------------- |
| `lib/ocrqa_create_bloom_filter.py` | Core bloom filter builder (adaptive thresholds, metadata)      |
| `lib/triage_script.py`             | Interactive TUI for manual word curation                       |
| `lib/extract_unknown_words.py`     | Pulls unknown words from S3 for curation                       |
| `lib/merge_triage_results.py`      | Merges curated results back into lexicon files                 |
| `lib/check_words_bloom.py`         | Validates bloom filter coverage                                |
| `lib/wiki/`                        | Wikipedia dump tokenization, normalization, and unigram counts |
| `cookbook-repo-addons/wiki.mk`     | Make targets (`wiki-unigram-{lang}`) to build `*.unigram.freq.tsv.bz2` |
| `charfreq/`                        | Rust tool for high-performance Unicode char frequency analysis |
| `lex/{lang}/`                      | Lexicon source files per language                              |
| `configs/`                         | Language-specific Make config files                            |
| `build.d/`                         | Generated output (`.bloom`, `.bloom.json`, `.bloom.log`)       |
| `tests/`                           | pytest test suite                                              |
| `Makefile`                         | Orchestrates all workflows                                     |
| `docs/`                            | Reference docs; `docs/history/` holds development notes        |
| `RELEASE_PROCESS.md`               | Versioning, verification and publishing of filters             |
| `CHANGELOG.md`                     | Published filter versions                                      |

## Lexicon File Conventions

All files are **UTF-8, NFKC normalized, lowercase**:

- `*.rw.txt` — Real words to **include** in the filter (one per line, not tokenized)
- `*.nw.txt` — Non-words to **exclude** from the filter
- `*.freq.tsv` / `*.freq.tsv.bz2` — Tab-separated frequency data (`freq<TAB>word<TAB>tokenized`)
- `unclear_words.txt` — Words awaiting manual triage

## Build System

Uses **GNU Make** with modular includes. The recommended workflow uses unified config files:

```bash
CFG=configs/config-ocrqa-wp_v2.0.0-fr.mk

make CONFIG_LOCAL_MAKE=$CFG fr-bloom          # Build bloom filter
make CONFIG_LOCAL_MAKE=$CFG deploy-fr-bloom                  # Deploy to HuggingFace
make CONFIG_LOCAL_MAKE=$CFG extract-fr triage-fr             # Curate unknowns from OCR QA results on S3 (OCRQA_RESULTS_S3_PREFIX)
```

**Key Make variables:**

| Variable              | Example               | Meaning                                            |
| --------------------- | --------------------- | -------------------------------------------------- |
| `VERSION`             | `2.0.0`               | Release version                                    |
| `FREQ_THRESHOLD_MODE` | `adaptive` / `legacy` | Threshold algorithm                                |
| `{lang}_ADAPTIVE_BASE_FREQ` | `2500.0`        | Per-language power-law base (DE/FR/NL: 2500, LB: 500, EN: 4000) |
| `FP_PROB`             | `0.00005`             | Bloom filter false positive probability            |
| `LANGUAGE`            | `fr`                  | Target language                                    |

**Build output path pattern:**

```
build.d/fp_prob_{FP_PROB}_base_{ADAPTIVE_BASE_FREQ}/ocrqa-wp_v{VERSION}-{lang}.bloom
```

## Normalization Versions

| Version     | Behavior                                  | Status           |
| ----------- | ----------------------------------------- | ---------------- |
| v1 (norm=1) | All punctuation → spaces                  | Legacy (v1.0.6)  |
| v2 (norm=2) | OCR artifacts isolated as separate tokens | Current (v2.0.0) |

## Adaptive Frequency Thresholds

`threshold = max(min_freq, int(base_freq / word_length^exponent))`. Set it per
language as `{lang}_ADAPTIVE_BASE_FREQ` / `{lang}_ADAPTIVE_EXPONENT` /
`{lang}_MIN_FREQUENCY` (in configs: `$(LANGUAGE)_ADAPTIVE_*`); unprefixed
`ADAPTIVE_*` values are ignored. Check `.bloom.json` for the values actually
used. Details: `docs/ADAPTIVE_FREQUENCY_THRESHOLD.md`, `docs/MAKEFILE_GUIDE.md`.

## Tech Stack

| Layer          | Technology                                     |
| -------------- | ---------------------------------------------- |
| Language       | Python 3.11+ (managed via pipenv)              |
| Build          | GNU Make                                       |
| Bloom filters  | `pybloomfilter` (mmap3)                        |
| Cloud I/O      | `smart_open`, `boto3` (S3)                     |
| Tokenization   | `impresso-pipelines`                           |
| Distribution   | `huggingface_hub`                              |
| Char frequency | Rust (`charfreq/`) via `cargo build --release` |
| Testing        | `pytest`, `flake8`, `mypy`                     |

## Testing & Quality

```bash
make test        # Run pytest suite
make test-cov    # With coverage report
make qa          # Full check: test + lint + type-check
```

Tests cover: bloom filter creation, adaptive/legacy threshold calculations, normalization v1/v2, Luxembourgish apostrophe handling, non-word exclusion, metadata generation, and edge cases.

## Data Flow

```
Wikipedia Unigrams + Curated Word Lists
    ↓ extract_unknown_words.py  (pulls from S3)
    ↓ triage_script.py          (manual TUI classification)
    ↓ merge_triage_results.py   (updates .rw.txt / .nw.txt)
    ↓ ocrqa_create_bloom_filter.py  (builds filter)
    → .bloom + .bloom.json + .bloom.log
    → HuggingFace Hub
    → impresso-pipelines / impresso-ocr-qa-unigram
```

## Coding Conventions

- Language-specific Make variables use `{LANG}_{PARAM}` naming (e.g., `de_ADAPTIVE_BASE_FREQ`)
- Makefile uses `define...endef` function templating for DRY rules
- Every `.bloom` output must have a companion `.bloom.json` with all build parameters for reproducibility
- Large data files are compressed as `.bz2` and decompressed on demand during builds
- Config overrides: use `CONFIG_LOCAL_MAKE=path` or edit `config.local.mk`
- Build directories are isolated per `FP_PROB` + `ADAPTIVE_BASE_FREQ` pair so configurations coexist safely

## External Dependencies

- **S3 bucket**: `140-processed-data-sandbox` (requires AWS credentials)
- **HuggingFace Hub**: `OCR-quality-assessment-unigram` model repo (requires HF token)
- **impresso-pipelines**: Must be installed for normalization (see `Pipfile`)
