# Makefile Guide

How to build the Bloom filters with `make`, and which variables control the
build. For releases, see [RELEASE_PROCESS.md](../RELEASE_PROCESS.md). For the
threshold method, see
[ADAPTIVE_FREQUENCY_THRESHOLD.md](ADAPTIVE_FREQUENCY_THRESHOLD.md).

## Quick Start

Use a config file, so that the parameters of a build are recorded:

```bash
CFG=configs/config-ocrqa-wp_v2.0.0-de.mk

make CONFIG_LOCAL_MAKE=$CFG de-bloom                         # build
make CONFIG_LOCAL_MAKE=$CFG deploy-de-bloom                  # publish to HuggingFace
```

Without `CONFIG_LOCAL_MAKE`, the Makefile defaults apply (see below), and
`config.local.mk` is read if present (see `config.local.mk.example`).

## Targets

```bash
make de-bloom fr-bloom en-bloom lb-bloom nl-bloom  # one language
make all-blooms                            # all languages in LANGUAGE_LIST
make deploy-de-bloom                       # copy .bloom/.log/.json to the HF repo, commit, push
make deploy-all-blooms
make install-local-de-bloom                # copy .bloom/.json/.log to LOCAL_BLOOM_DIR (no upload)
make install-local-all-blooms
make wiki-unigram-nl                       # download/extract/tokenize Wikipedia dump -> lex/nl/nlwiki.unigram.freq.tsv.bz2
make compress-lexicons                     # .freq.tsv -> .freq.tsv.bz2
make decompress-lexicons
make sort-lexicons                         # sort and deduplicate lexicon files
make test | test-cov | qa                  # tests, coverage, tests + lint + type check
make help
```

## Variables

### Global

| Variable                    | Makefile default | Meaning                                                   |
| --------------------------- | ---------------- | --------------------------------------------------------- |
| `VERSION`                   | `2.0.0`          | Filter version, part of the file name                     |
| `NORMALIZATION_VERSION`     | `2`              | Normalization of `impresso-pipelines` (1 = legacy)        |
| `FP_PROB`                   | `0.00001`        | False positive probability (the v2.0.0 configs: `0.00005`) |
| `FREQ_THRESHOLD_MODE`       | `adaptive`       | `adaptive` (length-based) or `legacy`                     |
| `SINGLE_CHAR_MIN_FREQUENCY` | `500`            | Threshold for single characters in legacy mode            |
| `LANGUAGE_LIST`             | `de fr en lb nl` | Languages built by `all-blooms`                           |

### Per Language

The adaptive thresholds are set **per language**. The build reads only these
variables; an unprefixed `ADAPTIVE_BASE_FREQ` or `ADAPTIVE_EXPONENT` has no
effect.

| Variable                     | de     | fr     | en     | lb    | nl     |
| ---------------------------- | ------ | ------ | ------ | ----- | ------ |
| `{lang}_ADAPTIVE_BASE_FREQ`  | 2500.0 | 2500.0 | 4000.0 | 500.0 | 2500.0 |
| `{lang}_ADAPTIVE_EXPONENT`   | 2.0    | 2.0    | 2.72   | 2.0   | 2.0    |
| `{lang}_MIN_FREQUENCY`       | 2      | 2      | 2      | 2     | 2      |

The values are those of the v2.0.0 configs. The Makefile defaults are the same,
except for en (2500.0 / 2.0).

The threshold for a word of length *n* is
`max(MIN_FREQUENCY, BASE_FREQ / n^EXPONENT)`. With base 2500 and exponent 2.0:

| Word length | 1    | 2   | 3   | 5   | 10 | 15 | 30 |
| ----------- | ---- | --- | --- | --- | -- | -- | -- |
| Threshold   | 2500 | 625 | 277 | 100 | 25 | 11 | 2  |

### Overriding

On the command line, or in a config file in the form `$(LANGUAGE)_...`:

```bash
make de_ADAPTIVE_BASE_FREQ=1500 de_ADAPTIVE_EXPONENT=1.8 de-bloom
make FREQ_THRESHOLD_MODE=legacy de-bloom
```

Larger base frequency or smaller exponent: fewer rare words in the filter, so
more OCR errors are detected but more rare real words are reported as unknown.
A larger exponent lowers the threshold for every word longer than one
character and so admits more rare words.

## Output

```
build.d/fp_prob_{FP_PROB}_base_{lang_ADAPTIVE_BASE_FREQ}/
├── ocrqa-wp_v{VERSION}-{lang}.bloom               # filter
├── ocrqa-wp_v{VERSION}-{lang}.bloom.json          # build parameters and statistics
├── ocrqa-wp_v{VERSION}-{lang}.bloom.log           # build log
└── ocrqa-wp_v{VERSION}-{lang}.bloom.lexicon.txt   # all words in the filter
```

Each `FP_PROB`/base frequency pair has its own directory, so builds with
different settings do not overwrite each other.

The `.bloom.json` file records the values actually used. Check it after
changing parameters. Its `statistics` section gives the number of words read,
filtered and accepted.

## Local Filters for Other Projects

To try changed lexicons in another project (for example the OCR QA scores that
choose between re-OCR hypotheses in `impresso-reocr-cookbook`) without
publishing to HuggingFace, install the built filters into one local directory:

```bash
make CONFIG_LOCAL_MAKE=$CFG VERSION=2.0.1 install-local-de-bloom
```

`LOCAL_BLOOM_DIR` (default `local-blooms/` in this repository, not tracked)
then holds `ocrqa-wp_v2.0.1-de.bloom` with its `.json` and `.log`. Installing
the same version again overwrites it, so you can rebuild and reinstall while
you curate. The version in the file name also selects the normalization
(major version 2 = normalization 2).

In `impresso-reocr-cookbook`, set in `.env`:

```bash
OCRQA_BLOOM_DIR=/path/to/ocrqa-bloomfilter-generation-cookbook/local-blooms
OCRQA_BLOOM_VERSION=2.0.1   # optional; default: latest version in the directory
```

With `OCRQA_BLOOM_DIR` set, only the local filters are used; without it, the
published filters on HuggingFace.
