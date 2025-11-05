# Makefile Configuration Guide

This document explains how to use the Makefile to build Bloom filters with adaptive frequency thresholds.

## Quick Start

```bash
# Build German Bloom filter with default aggressive settings
make de-bloom

# Build all languages
make all-blooms

# Build with custom settings
make ADAPTIVE_BASE_FREQ=300 de-bloom
```

## Default Configuration (v1.2)

The Makefile now uses **aggressive adaptive thresholds** optimized for Wikipedia-scale corpora:

- `FREQ_THRESHOLD_MODE = adaptive` - Use adaptive length-based thresholds
- `ADAPTIVE_BASE_FREQ = 500.0` - Base frequency for quadratic decay
- `ADAPTIVE_EXPONENT = 2.0` - Quadratic decay (threshold = 500/length²)
- `MIN_FREQUENCY = 2` - Floor threshold for very long words (15+ chars)
- `SINGLE_CHAR_MIN_FREQUENCY = 500` - Legacy mode single-char threshold

### Resulting Thresholds

| Word Length | Threshold | German Examples              |
| ----------- | --------- | ---------------------------- |
| 1 char      | 500       | (single characters)          |
| 2 chars     | 125       | in, im, zu, an, am, es, er   |
| 3 chars     | 55        | die, und, den, des, mit, das |
| 5 chars     | 20        | wurde, einer, durch, einem   |
| 10 chars    | 5         | bezeichnet, entwickelt       |
| 15+ chars   | 2         | (technical/compound words)   |

## Build Targets

### Basic Targets

```bash
# Build single language
make de-bloom          # German
make fr-bloom          # French
make en-bloom          # English

# Build all configured languages
make all-blooms

# Deploy to HuggingFace Hub
make deploy-de-bloom
make deploy-all-blooms
```

### Utility Targets

```bash
# Compress lexicon files
make compress-lexicons

# Decompress lexicon files
make decompress-lexicons

# Sort and deduplicate lexicons
make sort-lexicons
```

## Configuration Variables

### Global Variables

Set these on the command line or in `config.local.mk`:

```bash
# Mode selection
FREQ_THRESHOLD_MODE = adaptive    # or 'legacy'

# Adaptive mode parameters (Wikipedia-scale defaults)
ADAPTIVE_BASE_FREQ = 500.0        # Base frequency
ADAPTIVE_EXPONENT = 2.0           # Decay exponent (quadratic)
MIN_FREQUENCY = 2                 # Floor for long words

# Legacy mode parameter
SINGLE_CHAR_MIN_FREQUENCY = 500   # Single-char threshold

# Other settings
VERSION = 2.0.0                   # Bloom filter version
FP_PROB = 0.00001                 # False positive probability
LANGUAGE_LIST = de fr en          # Languages to build
```

### Per-Language Overrides

Each language can have custom settings:

```makefile
# German-specific settings
de_MIN_FREQUENCY = 2
de_ADAPTIVE_BASE_FREQ = 500.0
de_ADAPTIVE_EXPONENT = 2.0

# French-specific settings
fr_MIN_FREQUENCY = 2
fr_ADAPTIVE_BASE_FREQ = 500.0
fr_ADAPTIVE_EXPONENT = 2.0

# English-specific settings
en_MIN_FREQUENCY = 2
en_ADAPTIVE_BASE_FREQ = 500.0
en_ADAPTIVE_EXPONENT = 2.0
```

## Usage Examples

### Example 1: Default Build (Aggressive, Wikipedia-scale)

```bash
make de-bloom
```

Uses defaults: base=500, exp=2.0, min=2

- Validated against German Wikipedia top 37 words (100% pass)
- Optimal for 100M+ token corpora

### Example 2: Custom Parameters on Command Line

```bash
# Gentler filtering for smaller corpus (10-50M tokens)
make ADAPTIVE_BASE_FREQ=200 ADAPTIVE_EXPONENT=1.5 de-bloom

# More aggressive filtering for noisy OCR
make ADAPTIVE_BASE_FREQ=1000 ADAPTIVE_EXPONENT=2.2 all-blooms

# Legacy mode (old behavior)
make FREQ_THRESHOLD_MODE=legacy de-bloom
```

### Example 3: Using config.local.mk

Create a file `config.local.mk`:

```makefile
# Medium corpus configuration
ADAPTIVE_BASE_FREQ = 200.0
ADAPTIVE_EXPONENT = 1.5
MIN_FREQUENCY = 2

# Per-language overrides
de_ADAPTIVE_BASE_FREQ = 250.0
fr_ADAPTIVE_BASE_FREQ = 180.0
```

Then build:

```bash
make all-blooms
```

### Example 4: Different Settings Per Language

```bash
# German with aggressive filtering
de_ADAPTIVE_BASE_FREQ=700 make de-bloom

# French with gentler filtering
fr_ADAPTIVE_BASE_FREQ=300 make fr-bloom
```

## Configuration Scenarios

### Scenario 1: Wikipedia-scale (100M+ tokens) - DEFAULT

```bash
make all-blooms
```

Settings: base=500, exp=2.0, min=2

### Scenario 2: Very Large or Noisy (1B+ tokens or poor OCR)

```bash
make ADAPTIVE_BASE_FREQ=1000 ADAPTIVE_EXPONENT=2.2 all-blooms
```

Thresholds: 1-char=1000, 2-char=217, 3-char=89

### Scenario 3: Medium Corpus (10-100M tokens)

```bash
make ADAPTIVE_BASE_FREQ=200 ADAPTIVE_EXPONENT=1.5 all-blooms
```

Thresholds: 1-char=200, 2-char=70, 3-char=38

### Scenario 4: Small Corpus (<10M tokens)

```bash
make ADAPTIVE_BASE_FREQ=50 ADAPTIVE_EXPONENT=1.2 all-blooms
```

Thresholds: 1-char=50, 2-char=21, 3-char=13

### Scenario 5: Legacy Mode (Backward Compatible)

```bash
make FREQ_THRESHOLD_MODE=legacy \
     SINGLE_CHAR_MIN_FREQUENCY=500 \
     MIN_FREQUENCY=2 \
     all-blooms
```

Thresholds: 1-char=500, 2+chars=2 (sharp discontinuity)

## Monitoring Build Results

After building, check the log file for statistics:

```bash
# View log file
cat build.d/fp_prob_0.00001/ocrqa-wp_v1.0.5-de.bloom.log

# Key statistics to look for:
# - freq_words_read: Total words in frequency files
# - freq_words_filtered: Words excluded due to low frequency
# - words_accepted: Words included in Bloom filter
# - Estimated word count: Final unique words in filter
```

### Interpreting Results

**Too many words filtered:**

- Decrease `ADAPTIVE_BASE_FREQ` (e.g., 500 → 300)
- Decrease `ADAPTIVE_EXPONENT` (e.g., 2.0 → 1.5)

**Too much noise remains:**

- Increase `ADAPTIVE_BASE_FREQ` (e.g., 500 → 800)
- Increase `ADAPTIVE_EXPONENT` (e.g., 2.0 → 2.3)

## Testing Your Configuration

Before building all languages, test with a single language:

```bash
# 1. Test build
make de-bloom

# 2. Check the log
less build.d/fp_prob_0.00001/ocrqa-wp_v1.0.5-de.bloom.log

# 3. Validate against your corpus (if you have frequency data)
python3 test_new_aggressive_thresholds.py
```

## Advanced: Custom Build Rules

You can create custom build rules in `config.local.mk`:

```makefile
# Custom target for experimental build
experimental-bloom:
	$(MAKE) ADAPTIVE_BASE_FREQ=1500 \
	        ADAPTIVE_EXPONENT=2.5 \
	        VERSION=1.0.6-experimental \
	        all-blooms

# Custom deployment with validation
deploy-validated-bloom:
	@python3 test_new_aggressive_thresholds.py && \
	$(MAKE) deploy-all-blooms || \
	echo "Validation failed, bloom filters not deployed"
```

## Files and Directories

```
.
├── Makefile                      # Main build configuration
├── config.local.mk              # Your local overrides (gitignored)
├── config.local.mk.example      # Example configuration
├── build.d/                     # Build output directory
│   └── fp_prob_0.00001/
│       ├── ocrqa-wp_v1.0.5-de.bloom      # Bloom filter
│       └── ocrqa-wp_v1.0.5-de.bloom.log  # Build log
├── lex/                         # Lexicon source files
│   ├── de/                      # German lexicons
│   ├── fr/                      # French lexicons
│   └── en/                      # English lexicons
└── lib/
    └── ocrqa_create_bloom_filter.py  # Bloom filter generator script
```

## Quick Reference

```bash
# View all available targets and variables
make help

# View current configuration
make -n help | grep "INFO::"

# Dry run (show what would be built)
make -n de-bloom

# Build with verbose output
LOGGING_LEVEL=DEBUG make de-bloom
```

## See Also

- [SUMMARY_v1.2.md](SUMMARY_v1.2.md) - Overview of v1.2 aggressive defaults
- [AGGRESSIVE_THRESHOLDS_UPDATE.md](AGGRESSIVE_THRESHOLDS_UPDATE.md) - Full rationale
- [ADAPTIVE_FREQUENCY_THRESHOLD.md](ADAPTIVE_FREQUENCY_THRESHOLD.md) - Complete guide
- [config.local.mk.example](config.local.mk.example) - Configuration examples
