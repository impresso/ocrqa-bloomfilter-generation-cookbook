# Build Directory Structure Update

## Change Summary

Updated the bloom filter build directory structure to include both `FP_PROB` and `ADAPTIVE_BASE_FREQ` in the path, ensuring different threshold configurations can coexist without conflicts.

## Before

```
build.d/fp_prob_0.00001/ocrqa-wp_v2.0.0-fr.bloom
```

## After

```
build.d/fp_prob_0.00005_base_4500.0/ocrqa-wp_v2.0.0-fr.bloom
```

## Rationale

Including `ADAPTIVE_BASE_FREQ` in the directory path allows:

1. **Multiple configurations to coexist**: Test different threshold settings without overwriting files
2. **Clear reproducibility**: Directory name immediately shows key parameters
3. **Language-specific calibration**: Each language can use its optimized base frequency
   - French: `base_4500.0`
   - German: `base_3500.0`
   - English: `base_5000.0`
   - Luxembourgish: `base_500.0`

## Files Modified

### Makefile

- Updated `BUILD_SUBDIR` to include both parameters: `fp_prob_$(FP_PROB)_base_$(ADAPTIVE_BASE_FREQ)`
- Modified `%-bloom` pattern rule to use language-specific `ADAPTIVE_BASE_FREQ`
- Updated build rule to use pattern matching: `fp_prob_%_base_%`

### Language-Specific Configs

- `configs/config-ocrqa-wp_v2.0.0-fr.mk` - Updated local path
- `configs/config-ocrqa-wp_v2.0.0-de.mk` - Updated local path
- `configs/config-ocrqa-wp_v2.0.0-en.mk` - Updated local path
- `configs/config-ocrqa-wp_v2.0.0-lb.mk` - Updated local path

### Legacy Configs (cookbook-repo-addons)

- `config-fr-unknowns.mk` - Updated example path in comments
- `config-de-unknowns.mk` - Updated example path in comments
- `config-lb-unknowns.mk` - Updated example path in comments

### Documentation

- `README.md` - Updated file path examples and explanation

## Usage Examples

### French (base_4500.0)

```bash
make CONFIG_LOCAL_MAKE=configs/config-ocrqa-wp_v2.0.0-fr.mk fr-bloom
# Creates: build.d/fp_prob_0.00005_base_4500.0/ocrqa-wp_v2.0.0-fr.bloom

make CONFIG_LOCAL_MAKE=configs/config-ocrqa-wp_v2.0.0-fr.mk USE_LOCAL_BLOOM=true extract-fr
# Uses: build.d/fp_prob_0.00005_base_4500.0/ocrqa-wp_v2.0.0-fr.bloom
```

### German (base_3500.0)

```bash
make CONFIG_LOCAL_MAKE=configs/config-ocrqa-wp_v2.0.0-de.mk de-bloom
# Creates: build.d/fp_prob_0.00005_base_3500.0/ocrqa-wp_v2.0.0-de.bloom
```

### Luxembourgish (base_500.0)

```bash
make CONFIG_LOCAL_MAKE=configs/config-ocrqa-wp_v2.0.0-lb.mk lb-bloom
# Creates: build.d/fp_prob_0.00005_base_500.0/ocrqa-wp_v2.0.0-lb.bloom
```

### Testing Different Thresholds

Now you can easily experiment with different threshold settings:

```bash
# Build with default base frequency
make CONFIG_LOCAL_MAKE=configs/config-ocrqa-wp_v2.0.0-fr.mk fr-bloom
# → build.d/fp_prob_0.00005_base_4500.0/ocrqa-wp_v2.0.0-fr.bloom

# Build with gentler filtering (lower base frequency)
make CONFIG_LOCAL_MAKE=configs/config-ocrqa-wp_v2.0.0-fr.mk ADAPTIVE_BASE_FREQ=2000 fr-bloom
# → build.d/fp_prob_0.00005_base_2000.0/ocrqa-wp_v2.0.0-fr.bloom

# Both files coexist without conflict!
```

## Backward Compatibility

**Breaking change**: Existing builds will be in old directory structure (`fp_prob_*` only). New builds will use the new structure (`fp_prob_*_base_*`).

**Migration**: Rebuild bloom filters using the updated Makefile to use the new directory structure. Old builds can be removed once new builds are verified.

## Technical Implementation

The Makefile now uses:

1. **Variable substitution** in pattern rules to get language-specific base frequency:

   ```makefile
   $(or $(value $*_ADAPTIVE_BASE_FREQ),$(ADAPTIVE_BASE_FREQ))
   ```

2. **Dynamic BUILD_SUBDIR** calculation per target:

   ```makefile
   BUILD_SUBDIR=fp_prob_$(FP_PROB)_base_$(or $(value $*_ADAPTIVE_BASE_FREQ),$(ADAPTIVE_BASE_FREQ))
   ```

3. **Pattern matching** in build rule:
   ```makefile
   $(BUILD_DIR)/fp_prob_%_base_%/$(TASK)-$(MODEL_SHORT_NAME)_v$(VERSION)-%.bloom:
   ```

This ensures the correct directory is created based on the actual parameters used during the build.
