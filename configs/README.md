# Configuration Files for Bloom Filter Generation

This directory contains pre-configured settings for generating and using Bloom filters with different versions and parameters.

## Configuration Organization

There are two types of configuration files:

### 1. **Language-Specific Unified Configs** (RECOMMENDED)

Complete configuration for a single language including both build and pipeline settings:

- `config-ocrqa-wp_v2.0.0-fr.mk` - French v2.0.0
- `config-ocrqa-wp_v2.0.0-de.mk` - German v2.0.0
- `config-ocrqa-wp_v2.0.0-en.mk` - English v2.0.0
- `config-ocrqa-wp_v2.0.0-lb.mk` - Luxembourgish v2.0.0

**Use these when you need a complete configuration for a single language.**

### 2. **Multi-Language Build Configs**

Configuration for building multiple languages at once (build settings only):

- `config-ocrqa-wp_v2.0.0-all.mk` - v2.0.0 for all languages (de, fr, en, lb)
- `config-ocrqa-wp_v1.0.6-all.mk` - v1.0.6 legacy for de, fr, en

**Use these for batch building multiple bloom filters.**

## Available Configurations

### Language-Specific Configs (v2.0.0)

#### `config-ocrqa-wp_v2.0.0-fr.mk` (French)

**Complete French configuration with v2 normalization**

- **Normalization**: v2 (OCR artifacts isolated as separate tokens)
- **Threshold Mode**: Adaptive (base=2500.0, exp=2.0, min=2)
- **Pipeline Settings**: FedGazFr newspaper, French bloom filter selection
- **Key Feature**: Toggle between local testing and production HuggingFace filters

#### `config-ocrqa-wp_v2.0.0-de.mk` (German)

**Complete German configuration with v2 normalization**

- **Normalization**: v2 (OCR artifacts isolated as separate tokens)
- **Threshold Mode**: Adaptive (base=2500.0, exp=2.0, min=2)
- **Pipeline Settings**: FedGazDe newspaper, German bloom filter selection
- **Key Feature**: Toggle between local testing and production HuggingFace filters

#### `config-ocrqa-wp_v2.0.0-en.mk` (English)

**Complete English configuration with v2 normalization**

- **Normalization**: v2 (OCR artifacts isolated as separate tokens)
- **Threshold Mode**: Adaptive (base=4000.0, exp=2.72, min=2)
- **Pipeline Settings**: English bloom filter selection
- **Key Feature**: Most aggressive filtering (largest Wikipedia corpus)

#### `config-ocrqa-wp_v2.0.0-lb.mk` (Luxembourgish)

**Complete Luxembourgish configuration with v2 normalization**

- **Normalization**: v2 with Luxembourgish apostrophe handling
- **Threshold Mode**: Adaptive (base=500.0, exp=2.0, min=2)
- **Pipeline Settings**: Luxembourgish bloom filter selection
- **Key Feature**: Gentlest filtering (smallest Wikipedia corpus)

### Note: Per-Language Threshold Variables

The Makefile passes only the per-language variables `{lang}_MIN_FREQUENCY`,
`{lang}_ADAPTIVE_BASE_FREQ` and `{lang}_ADAPTIVE_EXPONENT` to the filter
builder. Unprefixed `ADAPTIVE_BASE_FREQ` or `ADAPTIVE_EXPONENT` values in a
config are ignored. The single-language configs therefore set
`$(LANGUAGE)_ADAPTIVE_*`, and the local filter path for `USE_LOCAL_BLOOM=true`
uses `$($(LANGUAGE)_ADAPTIVE_BASE_FREQ)`, so it always matches the build path.

Before December 2026, the de, fr and lb configs set unprefixed values (fr 4500,
lb exponent 1.5) that had no effect, and the `-all` config used other values
(de 3500, fr 4500, en 5000, lb exponent 1.5). The published 2.0.0 filters were
built with the Makefile defaults, which the configs now state explicitly:
de/fr 2500.0 / 2.0, lb 500.0 / 2.0.

### Multi-Language Configs

#### `config-ocrqa-wp_v2.0.0-all.mk`

**Version 2.0.0 with v2 normalization (RECOMMENDED)**

- **Normalization**: v2 (OCR artifacts isolated as separate tokens)
- **Threshold Mode**: Adaptive (power-law decay based on word length)
- **Languages**: German, French, English, Luxembourgish
- **Key Features**:
  - OCR artifacts like `~`, `|`, `§` become separate tokens for better error detection
  - Luxembourgish apostrophe handling (e.g., `ge'nt` stays together)
  - Language-specific aggressive filtering calibrated to Wikipedia corpus sizes

#### `config-ocrqa-wp_v1.0.6-all.mk`

**Version 1.0.6 with v1 normalization (LEGACY)**

- **Normalization**: v1 (all punctuation becomes spaces)
- **Threshold Mode**: Legacy (binary: single-char vs multi-char)
- **Languages**: German, French, English
- **Key Features**:
  - Simple normalization (all special chars → spaces)
  - Binary threshold (500 for single-char, 2 for multi-char)
  - Compatible with older Bloom filters

## Usage

### Unified Language-Specific Workflow (RECOMMENDED)

The language-specific configs support the complete workflow from building to testing to production:

```bash
# 1. Build French bloom filter
make CONFIG_LOCAL_MAKE=configs/config-ocrqa-wp_v2.0.0-fr.mk fr-bloom

# 2. Test with the locally built filter
make CONFIG_LOCAL_MAKE=configs/config-ocrqa-wp_v2.0.0-fr.mk USE_LOCAL_BLOOM=true extract-fr triage-fr

# 3. Deploy to HuggingFace when ready
make CONFIG_LOCAL_MAKE=configs/config-ocrqa-wp_v2.0.0-fr.mk deploy-fr-bloom

# 4. Use production HuggingFace filter (default)
make CONFIG_LOCAL_MAKE=configs/config-ocrqa-wp_v2.0.0-fr.mk extract-fr triage-fr
```

#### Key Feature: Local vs Production Toggle

All language-specific configs include a `USE_LOCAL_BLOOM` switch:

```bash
# Use local bloom filter (for testing after building)
make CONFIG_LOCAL_MAKE=configs/config-ocrqa-wp_v2.0.0-de.mk USE_LOCAL_BLOOM=true triage-de-gertwol

# Use production HuggingFace bloom filter (default)
make CONFIG_LOCAL_MAKE=configs/config-ocrqa-wp_v2.0.0-de.mk triage-de-gertwol
```

### Multi-Language Batch Building

Use multi-language configs to build multiple bloom filters at once:

```bash
# Build all v2.0.0 bloom filters
make CONFIG_LOCAL_MAKE=configs/config-ocrqa-wp_v2.0.0-all.mk all-blooms

# Build specific languages only
make CONFIG_LOCAL_MAKE=configs/config-ocrqa-wp_v2.0.0-all.mk de-bloom
make CONFIG_LOCAL_MAKE=configs/config-ocrqa-wp_v2.0.0-all.mk fr-bloom

# Build using v1.0.6 legacy configuration
make CONFIG_LOCAL_MAKE=configs/config-ocrqa-wp_v1.0.6-all.mk de-bloom
```

### Build with Custom Overrides

You can override individual variables on the command line:

```bash
# Use language config but change false positive probability
make CONFIG_LOCAL_MAKE=configs/config-ocrqa-wp_v2.0.0-fr.mk FP_PROB=0.0001 fr-bloom

# Use language config but change adaptive base frequency for gentler filtering
make CONFIG_LOCAL_MAKE=configs/config-ocrqa-wp_v2.0.0-de.mk ADAPTIVE_BASE_FREQ=2000 de-bloom

# Use multi-language config but build only specific languages
make CONFIG_LOCAL_MAKE=configs/config-ocrqa-wp_v2.0.0-all.mk LANGUAGE_LIST="de fr" all-blooms

# Override newspaper for pipeline testing
make CONFIG_LOCAL_MAKE=configs/config-ocrqa-wp_v2.0.0-fr.mk NEWSPAPER=EXP extract-fr
```

### Deploy to HuggingFace

```bash
# Deploy using language-specific config
make CONFIG_LOCAL_MAKE=configs/config-ocrqa-wp_v2.0.0-fr.mk deploy-fr-bloom

# Deploy all filters with multi-language config
make CONFIG_LOCAL_MAKE=configs/config-ocrqa-wp_v2.0.0-all.mk deploy-all-blooms
```

## Configuration Variables Reference

### Version Settings

- `VERSION`: Output filename version (semantic version like "2.0.0", "2.0.1")
- `NORMALIZATION_VERSION`: Normalization algorithm version (integer: 1 or 2)
- `LANGUAGE`: Language code (de, fr, en, lb)
- `LANGUAGE_LIST`: Space-separated list of languages (multi-language configs only)

### Build Settings

- `FP_PROB`: False positive probability (default: 0.00005 = 1 in 20,000)
- `TASK`: Task identifier (default: "ocrqa")
- `MODEL_SHORT_NAME`: Model short name (default: "wp" for word probability)
- `LOGGING_LEVEL`: Build process logging level (DEBUG, INFO, WARNING, ERROR)

### Threshold Settings

- `FREQ_THRESHOLD_MODE`: Threshold mode ("adaptive" or "legacy")
- `MIN_FREQUENCY`: Minimum frequency floor (default: 2)
- `ADAPTIVE_BASE_FREQ`: Base frequency for adaptive mode (language-specific)
- `ADAPTIVE_EXPONENT`: Exponent for power-law decay (language-specific)
- `SINGLE_CHAR_MIN_FREQUENCY`: Single-char threshold for legacy mode (v1 only)

### Pipeline Settings (Language-Specific Configs Only)

- `NEWSPAPER`: Default newspaper for extract operations (e.g., FedGazFr, FedGazDe)
- `EXTRACT_LANGUAGE`: Language for extraction (default: same as LANGUAGE)
- `S3_BUCKET_OCRQA`: S3 bucket for OCR QA processing
- `PROCESS_LABEL_OCRQA`: Process label for S3 paths
- `OCRQA_LANGUAGES_OPTION`: Languages option for OCR QA pipeline
- `OCRQA_BLOOMFILTERS_OPTION`: Bloom filter path or URL
- `OCRQA_VERBOSE_OUTPUT_OPTION`: Verbose output flag for pipeline
- `USE_LOCAL_BLOOM`: Toggle between local and HuggingFace filters (true/false)

### Deployment Settings

- `HF_MODEL_DIR`: HuggingFace model directory name

## Workflow Guide

### When to Use Language-Specific Configs

**Use `config-ocrqa-wp_v2.0.0-{lang}.mk` when:**

✅ You're working with a single language  
✅ You want to build, test, and deploy with one config file  
✅ You need pipeline settings (newspaper, S3, bloom filter selection)  
✅ You want to toggle between local testing and production easily

**Example workflow:**

```bash
# Complete workflow for French
CONFIG=configs/config-ocrqa-wp_v2.0.0-fr.mk

# 1. Build
make CONFIG_LOCAL_MAKE=$CONFIG fr-bloom

# 2. Test locally
make CONFIG_LOCAL_MAKE=$CONFIG USE_LOCAL_BLOOM=true extract-fr

# 3. Deploy
make CONFIG_LOCAL_MAKE=$CONFIG deploy-fr-bloom

# 4. Use in production
make CONFIG_LOCAL_MAKE=$CONFIG extract-fr triage-fr
```

### When to Use Multi-Language Configs

**Use `config-ocrqa-wp_v2.0.0-all.mk` when:**

✅ You need to build multiple bloom filters at once  
✅ You only care about build settings (not pipeline)  
✅ You want consistent settings across all languages

**Example workflow:**

```bash
# Build all bloom filters
make CONFIG_LOCAL_MAKE=configs/config-ocrqa-wp_v2.0.0-all.mk all-blooms

# Deploy all
make CONFIG_LOCAL_MAKE=configs/config-ocrqa-wp_v2.0.0-all.mk deploy-all-blooms
```

### Migration from cookbook-repo-addons

The old `cookbook-repo-addons/config-{lang}-unknowns.mk` files are now replaced by the unified language-specific configs:

| Old Config                                   | New Config                             | Benefits                     |
| -------------------------------------------- | -------------------------------------- | ---------------------------- |
| `cookbook-repo-addons/config-fr-unknowns.mk` | `configs/config-ocrqa-wp_v2.0.0-fr.mk` | All settings in one file     |
| `cookbook-repo-addons/config-de-unknowns.mk` | `configs/config-ocrqa-wp_v2.0.0-de.mk` | Easy local/production toggle |
| `cookbook-repo-addons/config-lb-unknowns.mk` | `configs/config-ocrqa-wp_v2.0.0-lb.mk` | Build + pipeline combined    |

**Old way:**

```bash
# Build settings in one file, pipeline in another
make CONFIG_LOCAL_MAKE=configs/config-ocrqa-wp_v2.0.0-all.mk fr-bloom
make CONFIG_LOCAL_MAKE=cookbook-repo-addons/config-fr-unknowns.mk extract-fr
```

**New way (unified):**

```bash
# Everything in one config
make CONFIG_LOCAL_MAKE=configs/config-ocrqa-wp_v2.0.0-fr.mk fr-bloom
make CONFIG_LOCAL_MAKE=configs/config-ocrqa-wp_v2.0.0-fr.mk USE_LOCAL_BLOOM=true extract-fr
```

## Advanced Topics

### Language-Specific Threshold Calibration

### Language-Specific Settings

Per-language overrides use the pattern `{lang}_VARIABLE_NAME`:

- `de_MIN_FREQUENCY`: German-specific floor threshold
- `de_ADAPTIVE_BASE_FREQ`: German-specific base frequency
- `de_ADAPTIVE_EXPONENT`: German-specific exponent
- `lb_LANGUAGE_CODE`: Language code for normalization (Luxembourgish only)

## Creating Custom Configurations

To create a custom configuration file:

1. Copy an existing config file:

   ```bash
   cp configs/config-ocrqa-wp_v2.0.0-all.mk configs/config-custom.mk
   ```

2. Edit the variables to suit your needs

3. Use it with make:
   ```bash
   make CONFIG_LOCAL_MAKE=configs/config-custom.mk all-blooms
   ```

## Normalization Differences

### v1 Normalization (NORMALIZATION_VERSION=1, filters 1.0.x)

```
Input:  "hello~world Price: £100"
Tokens: ['hello', 'world', 'price', '000']
```

All punctuation and special characters become spaces.

### v2 Normalization (v2.0.0)

```
Input:  "hello~world Price: £100"
Tokens: ['hello', '~', 'world', 'price', '£', '000']
```

OCR artifacts are isolated as separate tokens for better error detection.

### v2 with Luxembourgish

```
Input:  "ge'nt doheem" (Luxembourgish)
Tokens: ["ge'nt", 'doheem']  # apostrophe preserved in "ge'nt"
```

Special handling preserves word-internal apostrophes in Luxembourgish.

## Threshold Calculation Examples

### Adaptive Mode (v2.0.0 config with base_freq=2500, exponent=2.0)

| Word Length | Threshold | Example Words |
| ----------- | --------- | ------------- |
| 1 char      | 2500      | a, b, c       |
| 2 chars     | 625       | ab, in, to    |
| 3 chars     | 277       | the, and, for |
| 5 chars     | 100       | words, there  |
| 10 chars    | 25        | everything    |
| 20+ chars   | 2         | (floor)       |

### Legacy Mode (v1.0.6 config)

| Word Type   | Threshold |
| ----------- | --------- |
| Single char | 500       |
| Multi-char  | 2         |

## Troubleshooting

### Config file not found

```bash
make: configs/config-ocrqa-wp_v2.0.0-all.mk: No such file or directory
```

**Solution**: Use the full path or ensure you're in the project root directory.

### Variables not being applied

```bash
# Check what variables are being used
make CONFIG_LOCAL_MAKE=configs/config-ocrqa-wp_v2.0.0-all.mk help
```

The help output will show the active variable values.

### Incompatible normalization version

If you get unexpected tokenization results, verify that:

- `VERSION` matches your intended output version
- `NORMALIZATION_VERSION` matches your normalization algorithm choice
- They can be different (e.g., VERSION=2.0.0, NORMALIZATION_VERSION=1)

## Best Practices

1. **Use v2 normalization for new filters**: Better OCR artifact detection
2. **Use adaptive mode for Wikipedia-scale corpora**: More sophisticated filtering
3. **Test with small language first**: Verify settings before building all languages
4. **Document custom configurations**: Add comments explaining parameter choices
5. **Version your filters consistently**: Keep VERSION and NORMALIZATION_VERSION aligned unless you have a specific reason not to
