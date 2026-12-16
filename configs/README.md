# Config Files

Each file records the parameters of one filter build, so builds can be
repeated. Use one with `CONFIG_LOCAL_MAKE`:

```bash
CFG=configs/config-ocrqa-wp_v2.0.1-fr.mk
make CONFIG_LOCAL_MAKE=$CFG fr-bloom                         # build
make CONFIG_LOCAL_MAKE=$CFG deploy-fr-bloom                  # publish (new versions only)
```

## Files

| File                            | Content                                                    |
| ------------------------------- | ---------------------------------------------------------- |
| `config-ocrqa-wp_v2.0.1-de.mk`  | German: build settings                                     |
| `config-ocrqa-wp_v2.0.1-fr.mk`  | French: same                                               |
| `config-ocrqa-wp_v2.0.1-en.mk`  | English: same                                              |
| `config-ocrqa-wp_v2.0.1-nl.mk`  | Dutch: same                                                |
| `config-ocrqa-wp_v2.0.0-de.mk`  | German: build settings and OCR QA pipeline settings        |
| `config-ocrqa-wp_v2.0.0-fr.mk`  | French: same                                               |
| `config-ocrqa-wp_v2.0.0-en.mk`  | English: same (not published)                              |
| `config-ocrqa-wp_v2.0.0-lb.mk`  | Luxembourgish: same                                        |
| `config-ocrqa-wp_v2.0.0-nl.mk`  | Dutch: same                                                |
| `config-ocrqa-wp_v2.0.0-all.mk` | Build settings for all five languages (`all-blooms`)       |
| `config-ocrqa-wp_v1.0.6-all.mk` | Legacy: normalization 1, legacy thresholds, de/fr/en       |

Threshold values per language are listed in
[docs/MAKEFILE_GUIDE.md](../docs/MAKEFILE_GUIDE.md); the published versions in
[CHANGELOG.md](../CHANGELOG.md).

## Rules

- Set thresholds with the per-language names, in configs as
  `$(LANGUAGE)_ADAPTIVE_BASE_FREQ`, `$(LANGUAGE)_ADAPTIVE_EXPONENT` and
  `$(LANGUAGE)_MIN_FREQUENCY`. Unprefixed `ADAPTIVE_*` values are ignored.
- `VERSION` (file name) and `NORMALIZATION_VERSION` (1 or 2) are independent.
- A new version gets new config files; published configs are not changed (see
  [RELEASE_PROCESS.md](../RELEASE_PROCESS.md)).
- Configs only hold build settings. Applying the filters to the corpus is done by
  the language identification pipeline (`impresso-language-identification-cookbook`).
  All values use `?=` and can be overridden on the command line:

  ```bash
  make CONFIG_LOCAL_MAKE=configs/config-ocrqa-wp_v2.0.0-all.mk LANGUAGE_LIST="de fr" all-blooms
  ```

## History

Before December 2026, the de, fr and lb configs set unprefixed threshold values
(fr 4500, lb exponent 1.5) that had no effect, and the `-all` config used other
values (de 3500, fr 4500, en 5000, lb exponent 1.5). The published 2.0.0 filters
were built with the Makefile defaults, which the configs now state explicitly.
