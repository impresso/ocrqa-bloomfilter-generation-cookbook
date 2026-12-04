# Release Process

How to version, build, verify and publish the OCR QA Bloom filters produced by
this repository.

A release has two parts:

1. **Filter files** (`ocrqa-wp_v{VERSION}-{lang}.bloom` with `.bloom.json` and
   `.bloom.log`), published in the HuggingFace repo
   `impresso-project/OCR-quality-assessment-unigram` (git submodule
   `OCR-quality-assessment-unigram/`).
2. **A git tag in this repository** that marks the snapshot of code, lexicons
   and configs that produced those files.

Both must refer to the same `VERSION`.

## Version Scheme

The filter version is semantic, `MAJOR.MINOR.PATCH`. It is set by `VERSION` in
`configs/config-ocrqa-wp_v{VERSION}-{lang}.mk` and becomes part of the filter
file name, so consumers select it explicitly
(`hf://impresso-project/OCR-quality-assessment-unigram/ocrqa-wp_v2.0.0-fr.bloom`).

| Bump  | When                                                                                       | Examples                                                                    |
| ----- | ------------------------------------------------------------------------------------------ | --------------------------------------------------------------------------- |
| Major | Filter lookups are no longer compatible with the consumers' tokenization or normalization | `NORMALIZATION_VERSION` 1 → 2; new tokenization in `impresso-pipelines`      |
| Minor | Same normalization, but noticeably different coverage                                    | New Wikipedia dump; threshold mode or `ADAPTIVE_BASE_FREQ` change; new language |
| Patch | Lexicon curation only                                                                     | Words added to `*.rw.txt` / `*.nw.txt` after triage                         |

Rules:

- Never overwrite a published filter file. Any change to a published
  `.bloom` needs a new `VERSION`.
- Languages may be released separately (e.g. only `de` at 2.0.1). The release
  notes must state which languages a version covers.
- A major bump must be coordinated with `impresso-pipelines` and
  `impresso-ocr-qa-unigram`, because they choose the normalization that the
  filter expects.

Git tags in this repository are `v{VERSION}` (e.g. `v2.0.1`). If several
languages are released at different times under one version, tag when the
last one is published.

## Preparing a Release

### 1. Create the configs

Copy the previous configs and set the new version:

```bash
cp configs/config-ocrqa-wp_v2.0.0-de.mk configs/config-ocrqa-wp_v2.0.1-de.mk
# edit VERSION := 2.0.1, and any changed parameters
```

Keep the old configs: they are needed to rebuild earlier versions.

### 2. Check the inputs

- Lexicon files are UTF-8, NFKC normalized and lowercase.
- No word appears in both a `*.rw.txt` and a `*.nw.txt` file of the same
  language.
- `lex/{lang}/unclear_words.txt` has been triaged, or deliberately left open.
- `Pipfile.lock` pins the `impresso-pipelines` version whose normalization
  matches `NORMALIZATION_VERSION`.

### 3. Run the tests

```bash
make qa
```

### 4. Build

```bash
CFG=configs/config-ocrqa-wp_v2.0.1-de.mk
make CONFIG_LOCAL_MAKE=$CFG de-bloom
```

Output:
`build.d/fp_prob_{FP_PROB}_base_{ADAPTIVE_BASE_FREQ}/ocrqa-wp_v{VERSION}-{lang}.bloom`
together with `.bloom.json` and `.bloom.log`.

### 5. Verify

- **Metadata:** `.bloom.json` shows the intended `VERSION`, normalization
  version, `FP_PROB`, threshold mode, base frequency, exponent and input files.
  Compare them with the config: the build reads only
  `{lang}_ADAPTIVE_BASE_FREQ` and `{lang}_ADAPTIVE_EXPONENT`, so unprefixed
  values in a config are silently ignored.
- **Size:** compare the number of entries in the `.bloom.log` with the previous
  version. Explain any large change in the release notes.
- **Coverage:** curated real words must be found and curated non-words must
  not be found. Run `lib/check_words_bloom.py` in text mode on the lexicon
  files, and on the same text sample with the old and the new filter:

  ```bash
  BLOOM=build.d/fp_prob_0.00005_base_2500.0/ocrqa-wp_v2.0.1-de.bloom
  python lib/check_words_bloom.py --mode text lex/de/realwords.rw.txt $BLOOM --pretty
  python lib/check_words_bloom.py --mode text lex/de/ocr_errors.nw.txt $BLOOM --pretty
  python lib/check_words_bloom.py --mode text sample.txt \
    hf://impresso-project/OCR-quality-assessment-unigram/ocrqa-wp_v2.0.0-de.bloom > before.json
  python lib/check_words_bloom.py --mode text sample.txt $BLOOM > after.json
  ```

  Take the build directory name from the actual `FP_PROB` and
  `ADAPTIVE_BASE_FREQ` of the config.
- **Local extraction run:** compare unknown-word rates with the previous version
  on the same sample:

  ```bash
  make CONFIG_LOCAL_MAKE=$CFG USE_LOCAL_BLOOM=true extract-de
  ```

### 6. Write the release notes

Add an entry to `CHANGELOG.md` (create it if missing) before tagging:

```markdown
## 2.0.1 — YYYY-MM-DD

Languages: de

- Lexicon: +N real words, +M non-words (triage of <source>)
- Parameters: unchanged (FP_PROB=0.00005, adaptive thresholds)
- Normalization: v2 (impresso-pipelines X.Y.Z)
- Effect: unknown-word rate on <sample> changed from A % to B %
```

### 7. Update the documentation

Change the current version in every place that names it:

- `README.md` ("Current versions are ..." and the Quick Start config names),
- `configs/README.md` (list of available configs),
- `AGENTS.md` (examples and the normalization version table, if it changed),
- `OCR-quality-assessment-unigram/README.md` (available files, recommended
  version, usage examples).

For a major release, also update `NORMALIZATION_MIGRATION.md`
and summarize the migration in the changelog entry.

## Publishing

1. Commit the configs, lexicon changes and changelog on a branch. Open a pull
   request into `main` and merge it.
2. Rebuild from the merged `main` if anything changed since the verified build.
3. Publish the filter files to HuggingFace:

   ```bash
   make CONFIG_LOCAL_MAKE=$CFG deploy-de-bloom
   # or: make CONFIG_LOCAL_MAKE=configs/config-ocrqa-wp_v2.0.1-all.mk deploy-all-blooms
   ```

   This copies `.bloom`, `.bloom.log` and `.bloom.json` into
   `OCR-quality-assessment-unigram/`, then commits and pushes them.
4. Commit the updated submodule pointer in this repository.
5. Tag and push:

   ```bash
   git tag -a v2.0.1 -m "OCR QA Bloom filters v2.0.1 (de)"
   git push origin v2.0.1
   ```

6. Optionally, create a GitHub release from the tag, with the changelog entry as
   the text.

## Pinning a Version

Consumers should pin the file name, which contains the version. For full
reproducibility they can also pin the HuggingFace commit:

```text
hf://impresso-project/OCR-quality-assessment-unigram@<commit>/ocrqa-wp_v2.0.1-de.bloom
```

Record the HuggingFace commit of the deployment in the changelog entry.

## Correcting a Release

A published filter is never replaced in place, because consumers may already
have produced results with it.

- **Wrong or broken filter:** fix the cause, release the next patch version and
  mark the faulty version as withdrawn in `CHANGELOG.md` and in the HuggingFace
  README. Do not delete the file unless it is unusable (corrupt, wrong
  language).
- **Wrong metadata or log only:** the `.bloom.json` and `.bloom.log` may be
  corrected in place. Note the correction in the changelog.
- **Unreleased version:** while a version has not been announced or tagged, it
  may still be rebuilt and pushed again.

## After Publishing

- Load the filter from the Hub (`hf://...`) in a fresh environment and check a
  few words.
- Run a small production extraction (`make CONFIG_LOCAL_MAKE=$CFG extract-de`)
  without `USE_LOCAL_BLOOM`.
- Tell the maintainers of `impresso-pipelines` and `impresso-ocr-qa-unigram`
  about the new version, so they can update their default filter version.

## Checklist

- [ ] New `configs/*_v{VERSION}-*.mk` with the bumped `VERSION`
- [ ] Bump level matches the version scheme
- [ ] `make qa` passes
- [ ] Filters built; `.bloom.json` metadata checked
- [ ] Coverage and unknown-rate checks done against the previous version
- [ ] Documentation updated to the new version
- [ ] `CHANGELOG.md` entry committed
- [ ] Pull request merged into `main`
- [ ] Filters pushed to HuggingFace; submodule pointer committed
- [ ] Tag `v{VERSION}` pushed
- [ ] Downstream maintainers informed
