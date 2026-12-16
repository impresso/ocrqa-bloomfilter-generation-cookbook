# Changelog

Versions of the OCR QA Bloom filters (`ocrqa-wp_v{VERSION}-{lang}.bloom`),
published in the HuggingFace repo
[`impresso-project/OCR-quality-assessment-unigram`](https://huggingface.co/impresso-project/OCR-quality-assessment-unigram).
See [RELEASE_PROCESS.md](RELEASE_PROCESS.md) for the version scheme.

Dates are those of the HuggingFace commits. Versions before 2.0.1 were
published before this release process existed: their files were updated in
place after first publication, and they have no git tag in this repository.

## 2.0.1 — 2026-12-16

Languages: de, en, fr, nl

- Published `ocrqa-wp_v2.0.1-{de,en,fr,nl}.bloom` (with `.bloom.json` and
  `.bloom.log`) to HuggingFace, `FP_PROB=0.00005`, `min_frequency=2`:
  - `de`: base 2500.0 / exponent 2.0 (**898,812** entries) — added curated
    modern Swiss-German words and ~4,000 verified 19th-century historical
    spellings (`lex/de/modern_spelling.rw.txt`, `lex/de/old_spelling.rw.txt`).
  - `fr`: base 2500.0 / exponent 2.0 (**868,155** entries) — added curated
    hyphenated compounds, Swiss-French terms/places/surnames, and 19th-century
    old spellings (`lex/fr/modern_spelling.rw.txt`, `lex/fr/old_spelling.rw.txt`).
  - `en`: base 4000.0 / exponent 2.72 (**1,388,185** entries) — first v2
    English release; added curated historical English words from Overproof GT
    (`lex/en/modern_spelling.rw.txt`, `lex/en/old_spelling.rw.txt`).
- Dutch (`nl`): added Dutch language support, `configs/config-ocrqa-wp_v2.0.0-nl.mk`,
  `lex/nl/` (including `nlwiki.unigram.freq.tsv.bz2`), and published
  `ocrqa-wp_v2.0.0-nl.bloom` (base 2500.0 / exponent 2.0, 257,699 entries) on
  2026-12-15.
- Wikipedia unigram pipeline: integrated `cookbook-repo-addons/wiki.mk` and
  `lib/wiki/` (`make wiki-unigram-{lang}`) to generate `lex/{lang}/{lang}wiki.unigram.freq.tsv.bz2`
  directly in this repository.

- Configs: threshold variables are now set per language
  (`$(LANGUAGE)_ADAPTIVE_*`), so the configs build the published 2.0.0
  parameters and the local test path matches the build path. Previously the
  unprefixed values in the de/fr/lb configs were ignored, and the `-all` config
  used different values. No change to the filter parameters.
- Normalization: v2, `impresso-pipelines` pinned to `v0.6.0.0` in `Pipfile`
  (previously installed from its `main` branch).
- Lexicon: curated German real words (`lex/de/realwords.rw.txt`) and OCR
  error non-words (`lex/de/ocr_errors.nw.txt`).

## 2.0.0 — 2025-12-06

Languages: de, fr, lb; nl added on 2026-12-15

- Dutch (`nl`) was published as `ocrqa-wp_v2.0.0-nl.bloom` on 2026-12-15
  (base 2500.0 / exponent 2.0, 257,699 entries), a year after the other 2.0.0
  files. Under the version scheme in [RELEASE_PROCESS.md](RELEASE_PROCESS.md)
  a new language is a minor bump; this predates that rule and is kept as an
  exception. 2.0.1 publishes nl again with the other languages.

- Normalization v2: OCR artifacts are isolated as separate tokens (see
  [docs/history/NORMALIZATION_MIGRATION.md](docs/history/NORMALIZATION_MIGRATION.md)).
- Adaptive frequency thresholds, `FP_PROB=0.00005`, `min_frequency=2`.
  Values from the `.bloom.json` files: de base 2500.0 / exponent 2.0
  (890,956 entries), fr 2500.0 / 2.0 (866,860), lb 500.0 / 2.0 (251,359).
- No English 2.0.0 filter was published.
- First version with `.bloom.json` build metadata.

## 1.0.6 — 2025-02-14

Languages: de, fr

- Normalization v1 (all punctuation becomes spaces). Legacy version.

## 1.0.5 — 2025-03-01

Languages: de, en, fr, lb

- Normalization v1. Luxembourgish added 2025-02-27, including apostrophe
  handling for old spelling; English added 2025-03-01.
