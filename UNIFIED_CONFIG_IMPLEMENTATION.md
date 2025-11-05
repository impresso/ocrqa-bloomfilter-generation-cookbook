# Unified Configuration System Implementation

## Summary

Implemented a unified configuration system that consolidates build and pipeline settings into single language-specific configuration files, making it easier to manage the complete workflow from building bloom filters to testing and production deployment.

## Changes Made

### 1. New Language-Specific Unified Configs

Created four new unified configuration files in `configs/`:

- **`config-ocrqa-wp_v2.0.0-fr.mk`** - Complete French configuration
- **`config-ocrqa-wp_v2.0.0-de.mk`** - Complete German configuration
- **`config-ocrqa-wp_v2.0.0-en.mk`** - Complete English configuration
- **`config-ocrqa-wp_v2.0.0-lb.mk`** - Complete Luxembourgish configuration

Each file includes:

- **Build configuration**: VERSION, NORMALIZATION_VERSION, thresholds, FP_PROB
- **Pipeline configuration**: NEWSPAPER, S3 settings, OCR QA options
- **Smart toggle**: `USE_LOCAL_BLOOM` switches between local testing and production HuggingFace filters

### 2. Updated Multi-Language Configs

Updated existing configs in `cookbook-repo-addons/`:

- `config-fr-unknowns.mk`
- `config-de-unknowns.mk`
- `config-lb-unknowns.mk`

Changes:

- Updated from v1.0.5 to v2.0.0 bloom filters
- Added documentation for local vs production usage
- Added comments showing local path examples

### 3. Comprehensive Documentation

#### `configs/README.md`

Completely reorganized with:

- Clear distinction between language-specific and multi-language configs
- Detailed "When to Use" guidance
- Complete workflow examples
- Migration guide from old structure
- Full variable reference including new pipeline settings

#### `cookbook-repo-addons/MIGRATION.md`

New migration guide explaining:

- Old vs new structure comparison
- Benefits of unified approach
- Side-by-side migration examples for each language
- Backward compatibility notes

#### `README.md`

Updated main README with:

- Quick Start section featuring unified config workflow
- Updated directory structure showing all new config files
- Enhanced usage examples with `USE_LOCAL_BLOOM` toggle
- References to detailed config documentation

## Key Features

### 1. Unified Configuration

All settings for a language in one file - no more juggling between `configs/` and `cookbook-repo-addons/`.

**Before:**

```bash
# Build settings in one file
make CONFIG_LOCAL_MAKE=configs/config-ocrqa-wp_v2.0.0-all.mk fr-bloom

# Pipeline settings in another file
make CONFIG_LOCAL_MAKE=cookbook-repo-addons/config-fr-unknowns.mk extract-fr
```

**After:**

```bash
# Everything in one file
make CONFIG_LOCAL_MAKE=configs/config-ocrqa-wp_v2.0.0-fr.mk fr-bloom
make CONFIG_LOCAL_MAKE=configs/config-ocrqa-wp_v2.0.0-fr.mk USE_LOCAL_BLOOM=true extract-fr
```

### 2. Automatic Local/Production Toggle

The `USE_LOCAL_BLOOM` variable automatically constructs the correct paths:

```makefile
ifeq ($(USE_LOCAL_BLOOM),true)
  # Automatic local path: build.d/fp_prob_0.00005/ocrqa-wp_v2.0.0-fr.bloom
  OCRQA_BLOOMFILTERS_OPTION ?= build.d/fp_prob_$(FP_PROB)/$(TASK)-$(MODEL_SHORT_NAME)_v$(VERSION)-$(LANGUAGE).bloom
else
  # Automatic HuggingFace URL: hf://impresso-project/OCR-quality-assessment-unigram/ocrqa-wp_v2.0.0-fr.bloom
  OCRQA_BLOOMFILTERS_OPTION ?= hf://impresso-project/OCR-quality-assessment-unigram/ocrqa-wp_v$(VERSION)-fr.bloom
endif
```

### 3. Complete Workflow Support

Single config file supports entire lifecycle:

1. **Build**: `make CONFIG_LOCAL_MAKE=configs/config-ocrqa-wp_v2.0.0-fr.mk fr-bloom`
2. **Test**: `make CONFIG_LOCAL_MAKE=configs/config-ocrqa-wp_v2.0.0-fr.mk USE_LOCAL_BLOOM=true extract-fr`
3. **Deploy**: `make CONFIG_LOCAL_MAKE=configs/config-ocrqa-wp_v2.0.0-fr.mk copy-bloom LANGUAGE=fr`
4. **Production**: `make CONFIG_LOCAL_MAKE=configs/config-ocrqa-wp_v2.0.0-fr.mk extract-fr triage-fr`

### 4. Language-Specific Calibration

Each config includes optimized thresholds based on Wikipedia corpus size:

| Language      | Wikipedia Size | Base Freq | Exponent | Filter Level    |
| ------------- | -------------- | --------- | -------- | --------------- |
| English       | 6.8M articles  | 5000.0    | 2.0      | Most aggressive |
| German        | 2.8M articles  | 3500.0    | 2.0      | Aggressive      |
| French        | 2.5M articles  | 4500.0    | 2.0      | Aggressive      |
| Luxembourgish | 6K articles    | 500.0     | 1.5      | Gentle          |

## Benefits

1. **Simplified Workflow**: One config file for complete language workflow
2. **Reduced Errors**: Automatic path construction eliminates manual path specification
3. **Easier Testing**: Simple toggle between local and production filters
4. **Better Organization**: Clear separation of language-specific vs multi-language configs
5. **Consistent Versioning**: Build and pipeline automatically use matching versions
6. **Comprehensive Documentation**: Clear guidance on when to use each config type

## Backward Compatibility

- Old `cookbook-repo-addons/config-*-unknowns.mk` files still work
- Updated to point to v2.0.0 filters
- Migration guide documents transition path
- No breaking changes to existing workflows

## Files Modified

### New Files Created

- `configs/config-ocrqa-wp_v2.0.0-fr.mk`
- `configs/config-ocrqa-wp_v2.0.0-de.mk`
- `configs/config-ocrqa-wp_v2.0.0-en.mk`
- `configs/config-ocrqa-wp_v2.0.0-lb.mk`
- `cookbook-repo-addons/MIGRATION.md`

### Files Updated

- `configs/README.md` - Complete reorganization and enhancement
- `README.md` - Quick start guide and updated examples
- `cookbook-repo-addons/config-fr-unknowns.mk` - v2.0.0 update with local path docs
- `cookbook-repo-addons/config-de-unknowns.mk` - v2.0.0 update with local path docs
- `cookbook-repo-addons/config-lb-unknowns.mk` - v2.0.0 update with local path docs

## Usage Examples

### French Workflow

```bash
CFG=configs/config-ocrqa-wp_v2.0.0-fr.mk

# Build
make CONFIG_LOCAL_MAKE=$CFG fr-bloom

# Test
make CONFIG_LOCAL_MAKE=$CFG USE_LOCAL_BLOOM=true extract-fr triage-fr

# Deploy
make CONFIG_LOCAL_MAKE=$CFG copy-bloom LANGUAGE=fr

# Production
make CONFIG_LOCAL_MAKE=$CFG extract-fr
```

### German Workflow

```bash
CFG=configs/config-ocrqa-wp_v2.0.0-de.mk

make CONFIG_LOCAL_MAKE=$CFG de-bloom
make CONFIG_LOCAL_MAKE=$CFG USE_LOCAL_BLOOM=true triage-de-gertwol
```

### Multi-Language Batch Build

```bash
# Build all languages at once
make CONFIG_LOCAL_MAKE=configs/config-ocrqa-wp_v2.0.0-all.mk all-blooms
```

## Documentation

- **Main Documentation**: `configs/README.md` - Complete reference and workflow guide
- **Migration Guide**: `cookbook-repo-addons/MIGRATION.md` - Transition from old structure
- **Quick Start**: `README.md` - Getting started with unified configs
- **In-File Documentation**: Each config file includes comprehensive comments

## Next Steps

Consider deprecating `cookbook-repo-addons/config-*-unknowns.mk` in favor of the new unified configs in a future release.
