# Configuration Migration Guide

## Status: Deprecated

The configuration files in `cookbook-repo-addons/` are deprecated in favor of the unified language-specific configs in `configs/`.

## Migration Path

### Old Structure (DEPRECATED)

```
configs/config-ocrqa-wp_v2.0.0-all.mk     # Build settings only
cookbook-repo-addons/config-fr-unknowns.mk # Pipeline settings only
cookbook-repo-addons/config-de-unknowns.mk # Pipeline settings only
cookbook-repo-addons/config-lb-unknowns.mk # Pipeline settings only
```

**Problem:** Settings split across two locations, difficult to maintain consistency.

### New Structure (RECOMMENDED)

```
configs/config-ocrqa-wp_v2.0.0-fr.mk  # Complete French config (build + pipeline)
configs/config-ocrqa-wp_v2.0.0-de.mk  # Complete German config (build + pipeline)
configs/config-ocrqa-wp_v2.0.0-en.mk  # Complete English config (build + pipeline)
configs/config-ocrqa-wp_v2.0.0-lb.mk  # Complete Luxembourgish config (build + pipeline)
configs/config-ocrqa-wp_v2.0.0-all.mk # Multi-language builds only
```

**Benefits:** All settings in one place, easy local/production toggle with `USE_LOCAL_BLOOM`.

## Migration Examples

### French

**Old way:**

```bash
# Build
make CONFIG_LOCAL_MAKE=configs/config-ocrqa-wp_v2.0.0-all.mk fr-bloom

# Test with local (had to manually specify path)
CONFIG_LOCAL_MAKE=cookbook-repo-addons/config-fr-unknowns.mk \
  OCRQA_BLOOMFILTERS_OPTION=build.d/fp_prob_0.00001/ocrqa-wp_v2.0.0-fr.bloom \
  make extract-fr

# Use production
make CONFIG_LOCAL_MAKE=cookbook-repo-addons/config-fr-unknowns.mk extract-fr
```

**New way:**

```bash
# Build
make CONFIG_LOCAL_MAKE=configs/config-ocrqa-wp_v2.0.0-fr.mk fr-bloom

# Test with local (automatic path)
make CONFIG_LOCAL_MAKE=configs/config-ocrqa-wp_v2.0.0-fr.mk USE_LOCAL_BLOOM=true extract-fr

# Use production
make CONFIG_LOCAL_MAKE=configs/config-ocrqa-wp_v2.0.0-fr.mk extract-fr
```

### German

**Old way:**

```bash
make CONFIG_LOCAL_MAKE=configs/config-ocrqa-wp_v2.0.0-all.mk de-bloom
make CONFIG_LOCAL_MAKE=cookbook-repo-addons/config-de-unknowns.mk triage-de-gertwol
```

**New way:**

```bash
make CONFIG_LOCAL_MAKE=configs/config-ocrqa-wp_v2.0.0-de.mk de-bloom
make CONFIG_LOCAL_MAKE=configs/config-ocrqa-wp_v2.0.0-de.mk USE_LOCAL_BLOOM=true triage-de-gertwol
```

### Luxembourgish

**Old way:**

```bash
make CONFIG_LOCAL_MAKE=configs/config-ocrqa-wp_v2.0.0-all.mk lb-bloom
make CONFIG_LOCAL_MAKE=cookbook-repo-addons/config-lb-unknowns.mk extract-lb triage-lb
```

**New way:**

```bash
make CONFIG_LOCAL_MAKE=configs/config-ocrqa-wp_v2.0.0-lb.mk lb-bloom
make CONFIG_LOCAL_MAKE=configs/config-ocrqa-wp_v2.0.0-lb.mk USE_LOCAL_BLOOM=true extract-lb triage-lb
```

## Key Improvements

### 1. Unified Configuration

All settings for a language in one file - no need to juggle multiple configs.

### 2. Automatic Local/Production Toggle

```bash
# Automatically uses correct local path
USE_LOCAL_BLOOM=true

# Automatically uses correct HuggingFace URL
USE_LOCAL_BLOOM=false  # (default)
```

### 3. Consistent Versioning

Build and pipeline use the same VERSION and NORMALIZATION_VERSION automatically.

### 4. Easier Testing

Build and immediately test with the same config file:

```bash
CFG=configs/config-ocrqa-wp_v2.0.0-fr.mk
make CONFIG_LOCAL_MAKE=$CFG fr-bloom
make CONFIG_LOCAL_MAKE=$CFG USE_LOCAL_BLOOM=true extract-fr
```

## Backward Compatibility

The old `cookbook-repo-addons/config-*-unknowns.mk` files still work but are no longer maintained. They have been updated to point to v2.0.0 filters but won't receive further updates.

## Documentation

See `configs/README.md` for complete documentation of the unified configuration system.
