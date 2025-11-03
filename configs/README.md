# Configuration Files for Bloom Filter Generation

This directory contains pre-configured settings for generating Bloom filters with different versions and parameters.

## Available Configurations

### `config-ocrqa-wp_v2.0.0-all.mk`

**Version 2.0.0 with v2 normalization (RECOMMENDED)**

- **Normalization**: v2 (OCR artifacts isolated as separate tokens)
- **Threshold Mode**: Adaptive (power-law decay based on word length)
- **Languages**: German, French, English, Luxembourgish
- **Key Features**:
  - OCR artifacts like `~`, `|`, `§` become separate tokens for better error detection
  - Luxembourgish apostrophe handling (e.g., `ge'nt` stays together)
  - Aggressive filtering for Wikipedia-scale corpora (base_freq=2500)

### `config-ocrqa-wp_v1.0.6-all.mk`

**Version 1.0.6 with v1 normalization (LEGACY)**

- **Normalization**: v1 (all punctuation becomes spaces)
- **Threshold Mode**: Legacy (binary: single-char vs multi-char)
- **Languages**: German, French, English
- **Key Features**:
  - Simple normalization (all special chars → spaces)
  - Binary threshold (500 for single-char, 2 for multi-char)
  - Compatible with older Bloom filters

## Usage

### Build with a Configuration File

```bash
# Build using v2.0.0 configuration
make CONFIG_LOCAL_MAKE=configs/config-ocrqa-wp_v2.0.0-all.mk de-bloom

# Build all languages with v2.0.0 configuration
make CONFIG_LOCAL_MAKE=configs/config-ocrqa-wp_v2.0.0-all.mk all-blooms

# Build using v1.0.6 legacy configuration
make CONFIG_LOCAL_MAKE=configs/config-ocrqa-wp_v1.0.6-all.mk de-bloom
```

### Build with Custom Overrides

You can override individual variables on the command line:

```bash
# Use v2 config but change false positive probability
make CONFIG_LOCAL_MAKE=configs/config-ocrqawp_v2-0-0.mk FP_PROB=0.0001 de-bloom

# Use v2 config but change adaptive base frequency for gentler filtering
make CONFIG_LOCAL_MAKE=configs/config-ocrqawp_v2-0-0.mk ADAPTIVE_BASE_FREQ=1000 de-bloom

# Use v2 config but build only specific languages
make CONFIG_LOCAL_MAKE=configs/config-ocrqawp_v2-0-0.mk LANGUAGE_LIST="de fr" all-blooms
```

### Deploy to HuggingFace

```bash
# Deploy German filter with v2.0.0 configuration
make CONFIG_LOCAL_MAKE=configs/config-ocrqawp_v2-0-0.mk deploy-de-bloom

# Deploy all filters with v2.0.0 configuration
make CONFIG_LOCAL_MAKE=configs/config-ocrqawp_v2-0-0.mk deploy-all-blooms
```

## Configuration Variables Reference

### Version Settings

- `VERSION`: Output filename version (e.g., "2.0.0")
- `NORMALIZATION_VERSION`: Normalization algorithm version ("1.0.5" or "2.0.0")

### Build Settings

- `LANGUAGE_LIST`: Space-separated list of languages to build
- `FP_PROB`: False positive probability (default: 0.00001)
- `TASK`: Task identifier (default: "ocrqa")
- `MODEL_SHORT_NAME`: Model type (default: "wp")

### Threshold Settings

- `FREQ_THRESHOLD_MODE`: "adaptive" or "legacy"
- `MIN_FREQUENCY`: Floor threshold for very long words (adaptive mode)
- `ADAPTIVE_BASE_FREQ`: Base frequency for power-law calculation (adaptive mode)
- `ADAPTIVE_EXPONENT`: Decay exponent for power-law (adaptive mode)
- `SINGLE_CHAR_MIN_FREQUENCY`: Single-character threshold (legacy mode)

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
   cp configs/config-ocrqawp_v2-0-0.mk configs/config-custom.mk
   ```

2. Edit the variables to suit your needs

3. Use it with make:
   ```bash
   make CONFIG_LOCAL_MAKE=configs/config-custom.mk all-blooms
   ```

## Normalization Differences

### v1 Normalization (v1.0.5)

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

### Legacy Mode (v1.0.5 config)

| Word Type   | Threshold |
| ----------- | --------- |
| Single char | 500       |
| Multi-char  | 2         |

## Troubleshooting

### Config file not found

```bash
make: configs/config-ocrqawp_v2-0-0.mk: No such file or directory
```

**Solution**: Use the full path or ensure you're in the project root directory.

### Variables not being applied

```bash
# Check what variables are being used
make CONFIG_LOCAL_MAKE=configs/config-ocrqawp_v2-0-0.mk help
```

The help output will show the active variable values.

### Incompatible normalization version

If you get unexpected tokenization results, verify that:

- `VERSION` matches your intended output version
- `NORMALIZATION_VERSION` matches your normalization algorithm choice
- They can be different (e.g., VERSION=2.0.0, NORMALIZATION_VERSION=1.0.5)

## Best Practices

1. **Use v2 normalization for new filters**: Better OCR artifact detection
2. **Use adaptive mode for Wikipedia-scale corpora**: More sophisticated filtering
3. **Test with small language first**: Verify settings before building all languages
4. **Document custom configurations**: Add comments explaining parameter choices
5. **Version your filters consistently**: Keep VERSION and NORMALIZATION_VERSION aligned unless you have a specific reason not to
