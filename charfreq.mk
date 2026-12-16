#### ENABLE LOGGING FIRST
include cookbook/log.mk
include cookbook/make_settings.mk
include cookbook/setup.mk

default: help

# Configuration
PYTHON ?= python3
CARGO ?= cargo
AWS ?= aws

PROVIDER_LIST ?= BCUL BL BNF BNL FedGaz LeTemps NZZ SNL SWA SWISSINFO

CHARFREQ_PREFIXES ?= $(addprefix s3://112-canonical-final/,$(PROVIDER_LIST))

CHARFREQ_OUTPUT_DIR ?= $(BUILD_DIR)/132-component-final/canonical-data-provider-textlines
CHARFREQ_BIN ?= charfreq/target/release/charfreq
CHARFREQ_LOG_LEVEL ?= $(LOGGING_LEVEL)
CHARFREQ_TEXT_S3_PREFIX ?=

ifneq ($(strip $(CHARFREQ_TEXT_S3_PREFIX)),)
CHARFREQ_TEXT_S3_PREFIX := $(CHARFREQ_TEXT_S3_PREFIX:%/=%)/
endif

$(call log.info, CHARFREQ_PREFIXES)
$(call log.info, CHARFREQ_OUTPUT_DIR)
$(call log.info, CHARFREQ_TEXT_S3_PREFIX)

# Path helpers
extract_basename = $(strip $(notdir $(patsubst %/,%,$(1))))
text_path = $(CHARFREQ_OUTPUT_DIR)/$(call extract_basename,$(1)).txt.zst
json_path = $(CHARFREQ_OUTPUT_DIR)/$(call extract_basename,$(1)).txt.charfreq.json
s3_uri = $(CHARFREQ_TEXT_S3_PREFIX)$(call extract_basename,$(1)).txt.zst

# Normalize prefix by adding trailing slash if not present
normalize_prefix = $(if $(filter %/,$(1)),$(1),$(1)/)

# Build charfreq binary
$(CHARFREQ_BIN):
	$(MAKE_SILENCE_RECIPE)$(CARGO) build --release --manifest-path charfreq/Cargo.toml

# Extract textlines and compress to PROVIDER.txt.zst
define textlines_rule
$(call text_path,$(1)):
	$(MAKE_SILENCE_RECIPE)mkdir -p $$(@D)
	$(MAKE_SILENCE_RECIPE)$(PYTHON) extract_canonical_text.py \
		--infile $(call normalize_prefix,$(1)) \
		--outfile $$@ \
		--log-level $(CHARFREQ_LOG_LEVEL) \
		--log-file $$@.log || { rm -f $$@; exit 1; }
endef

# Generate char frequency JSON as PROVIDER.txt.charfreq.json
define charfreq_rule
$(call json_path,$(1)): $(call text_path,$(1)) $(CHARFREQ_BIN)
	$(MAKE_SILENCE_RECIPE)zstdcat $$< | $(CHARFREQ_BIN) > $$@.tmp && mv $$@.tmp $$@
endef

# Upload textlines to S3
define upload_rule
$(call text_path,$(1)).uploaded: $(call text_path,$(1))
	$(MAKE_SILENCE_RECIPE)$(AWS) s3 cp $$< $(call s3_uri,$(1)) && touch $$@
endef

$(foreach p,$(CHARFREQ_PREFIXES),$(eval $(call textlines_rule,$(p))))
$(foreach p,$(CHARFREQ_PREFIXES),$(eval $(call charfreq_rule,$(p))))
$(foreach p,$(CHARFREQ_PREFIXES),$(eval $(call upload_rule,$(p))))

TEXT_TARGETS := $(foreach p,$(CHARFREQ_PREFIXES),$(call text_path,$(p)))
JSON_TARGETS := $(foreach p,$(CHARFREQ_PREFIXES),$(call json_path,$(p)))
UPLOAD_TARGETS := $(foreach p,$(CHARFREQ_PREFIXES),$(call text_path,$(p)).uploaded)


# Targets
.PHONY: charfreq charfreq-textlines charfreq-upload clean-charfreq

charfreq-textlines: $(TEXT_TARGETS)
	@echo "Textlines: $(CHARFREQ_OUTPUT_DIR)/*.txt.zst"

charfreq: $(JSON_TARGETS)
	@echo "Character frequencies: $(CHARFREQ_OUTPUT_DIR)/*.txt.charfreq.json"

charfreq-upload: $(UPLOAD_TARGETS)
	@echo "Uploaded to: $(CHARFREQ_TEXT_S3_PREFIX)"

clean-charfreq:
	$(MAKE_SILENCE_RECIPE)rm -rf $(CHARFREQ_OUTPUT_DIR)

help::
	@echo "  charfreq-textlines CHARFREQ_PREFIXES=\"s3://...\"      # Extract compressed textlines (PROVIDER.txt.zst)"
	@echo "  charfreq CHARFREQ_PREFIXES=\"s3://...\"                # Generate char frequencies (PROVIDER.txt.charfreq.json)"
	@echo "  charfreq-upload CHARFREQ_TEXT_S3_PREFIX=\"s3://...\"   # Upload textlines to S3"
	@echo "  clean-charfreq                                        # Remove all outputs"
