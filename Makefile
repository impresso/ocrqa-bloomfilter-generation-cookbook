#### ENABLE LOGGING FIRST
include cookbook/log.mk

# Shortcut for local configuration
CONFIG_LOCAL_MAKE ?= config.local.mk
ifdef CFG
  CONFIG_LOCAL_MAKE := $(CFG)
endif
$(call log.info, CONFIG_LOCAL_MAKE)
-include $(CONFIG_LOCAL_MAKE)
$(call log.info, LOGGING_LEVEL)

include cookbook/make_settings.mk

# The cookbook runs recipes in dash, which has no pipefail, so a failed
# zstdcat/bzcat in a pipeline would go unnoticed. Use bash with pipefail.
SHELL := /bin/bash
.SHELLFLAGS := -o pipefail -ec
include cookbook/setup.mk

###############################################################################
# BLOOM FILTER CONFIGURATION
###############################################################################

LANGUAGE_LIST ?= de fr en lb nl
$(call log.info, LANGUAGE_LIST)

VERSION           ?= 2.0.0
$(call log.info, VERSION)

NORMALIZATION_VERSION ?= 2
$(call log.info, NORMALIZATION_VERSION)

TASK              ?= ocrqa
MODEL_SHORT_NAME  ?= wp
FP_PROB           ?= 0.00001
MIN_FREQUENCY     ?= 2
FREQ_THRESHOLD_MODE ?= adaptive
ADAPTIVE_BASE_FREQ ?= 500
ADAPTIVE_EXPONENT ?= 2.0
SINGLE_CHAR_MIN_FREQUENCY ?= 500

$(call log.info, TASK)
$(call log.info, MODEL_SHORT_NAME)
$(call log.info, FP_PROB)
$(call log.info, MIN_FREQUENCY)
$(call log.info, FREQ_THRESHOLD_MODE)
$(call log.info, ADAPTIVE_BASE_FREQ)
$(call log.info, ADAPTIVE_EXPONENT)

###############################################################################
# LANGUAGE-SPECIFIC CONFIGURATION
###############################################################################

# German
de_LEX_FILES += lex/de/realword_ocr_errors.nw.txt lex/de/ocr_errors.nw.txt 
de_LEX_FILES += lex/de/old_spelling.rw.txt lex/de/modern_spelling.rw.txt lex/de/realwords.rw.txt
de_LEX_FILES += lex/de/dewiki.unigram.freq.tsv.bz2
de_MIN_FREQUENCY ?= 2
de_ADAPTIVE_BASE_FREQ ?= 2500.0
de_ADAPTIVE_EXPONENT ?= 2.0
de_LANGUAGE_CODE := de
$(call log.info, de_ADAPTIVE_BASE_FREQ)

# French
fr_LEX_FILES += lex/fr/realword_ocr_errors.nw.txt lex/fr/ocr_errors.nw.txt
fr_LEX_FILES += lex/fr/old_spelling.rw.txt lex/fr/modern_spelling.rw.txt
fr_LEX_FILES += lex/fr/morph.rw.txt lex/fr/single_char.rw.txt 
fr_LEX_FILES += lex/fr/frwiki.unigram.freq.tsv.bz2
fr_MIN_FREQUENCY ?= 2
fr_ADAPTIVE_BASE_FREQ ?= 2500.0
fr_ADAPTIVE_EXPONENT ?= 2.0
$(call log.info, fr_ADAPTIVE_BASE_FREQ)

# English
en_LEX_FILES += lex/en/modern_spelling.rw.txt lex/en/ocr_errors.nw.txt  lex/en/enwiki.unigram.freq.tsv.bz2 lex/en/old_spelling.rw.txt
en_MIN_FREQUENCY ?= 2
en_ADAPTIVE_BASE_FREQ ?= 2500.0
en_ADAPTIVE_EXPONENT ?= 2.0
$(call log.info, en_ADAPTIVE_BASE_FREQ)

# Luxembourgish
lb_LEX_FILES += lex/lb/lbwiki.unigram.freq.tsv.bz2  lex/lb/wortschatz.freq.tsv.bz2
lb_LEX_FILES += lex/lb/modern_spelling.rw.txt  lex/lb/old_spelling.rw.txt
lb_LEX_FILES += lex/lb/ocr_errors.nw.txt lex/lb/realword_ocr_errors.nw.txt
lb_MIN_FREQUENCY ?= 2
lb_ADAPTIVE_BASE_FREQ ?= 500.0
lb_ADAPTIVE_EXPONENT ?= 2.0
lb_LANGUAGE_CODE := lb
$(call log.info, lb_ADAPTIVE_BASE_FREQ)

# Dutch
nl_LEX_FILES += lex/nl/realword_ocr_errors.nw.txt lex/nl/ocr_errors.nw.txt
nl_LEX_FILES += lex/nl/old_spelling.rw.txt lex/nl/modern_spelling.rw.txt lex/nl/punctuation.rw.txt
nl_LEX_FILES += lex/nl/nlwiki.unigram.freq.tsv.bz2
nl_MIN_FREQUENCY ?= 2
nl_ADAPTIVE_BASE_FREQ ?= 2500.0
nl_ADAPTIVE_EXPONENT ?= 2.0
nl_LANGUAGE_CODE := nl
$(call log.info, nl_ADAPTIVE_BASE_FREQ)

###############################################################################
# VALIDATE LANGUAGE CONFIGURATION
###############################################################################

# Check that all languages have ADAPTIVE_BASE_FREQ defined
define validate_lang_config
  ifndef $(1)_ADAPTIVE_BASE_FREQ
	$$(error Language $(1) is missing $(1)_ADAPTIVE_BASE_FREQ configuration)
  endif
endef

$(foreach lang,$(LANGUAGE_LIST),$(eval $(call validate_lang_config,$(lang))))

###############################################################################
# BLOOM FILTER PATH TEMPLATE
###############################################################################

# Template function to generate bloom filter path for a language
define bloom_path
$(BUILD_DIR)/fp_prob_$(FP_PROB)_base_$($(1)_ADAPTIVE_BASE_FREQ)/$(TASK)-$(MODEL_SHORT_NAME)_v$(VERSION)-$(1).bloom
endef

# Generate explicit bloom filter paths for all languages
DE_BLOOM := $(call bloom_path,de)
FR_BLOOM := $(call bloom_path,fr)
EN_BLOOM := $(call bloom_path,en)
LB_BLOOM := $(call bloom_path,lb)
NL_BLOOM := $(call bloom_path,nl)

###############################################################################
# BLOOM FILTER BUILD RULES
###############################################################################

# Template to generate build rule for each language
define bloom_build_rule
$(call bloom_path,$(1)): $$($(1)_LEX_FILES)
	@mkdir -p $$(@D)
	python3 lib/ocrqa_create_bloom_filter.py \
		--git-version $$(GIT_VERSION) \
		-p $$(FP_PROB) \
		--diagnose-bloom \
		-o $$@ \
		--version $$(NORMALIZATION_VERSION) \
		$$(if $$($(1)_LANGUAGE_CODE),--language $$($(1)_LANGUAGE_CODE)) \
		--frequency-threshold-mode $$(FREQ_THRESHOLD_MODE) \
		--min-frequency $$(or $$($(1)_MIN_FREQUENCY),$$(MIN_FREQUENCY)) \
		--adaptive-base-freq $$($(1)_ADAPTIVE_BASE_FREQ) \
		--adaptive-exponent $$(or $$($(1)_ADAPTIVE_EXPONENT),$$(ADAPTIVE_EXPONENT)) \
		--single-char-min-frequency $$(SINGLE_CHAR_MIN_FREQUENCY) \
		--log-file $$@.log \
		--log-level $$(LOGGING_LEVEL) \
		--log-lexicon $$@.lexicon.txt \
		$$($(1)_LEX_FILES)
endef

# Generate build rules for all languages
$(foreach lang,$(LANGUAGE_LIST),$(eval $(call bloom_build_rule,$(lang))))

# Individual language targets (for convenience)
.PHONY: de-bloom fr-bloom en-bloom lb-bloom nl-bloom
de-bloom: $(DE_BLOOM)
fr-bloom: $(FR_BLOOM)
en-bloom: $(EN_BLOOM)
lb-bloom: $(LB_BLOOM)
nl-bloom: $(NL_BLOOM)

# Build all bloom filters (supports parallel builds with -j)
.PHONY: all-blooms
all-blooms: $(foreach lang,$(LANGUAGE_LIST),$(call bloom_path,$(lang)))
	@echo "All bloom filters built successfully"

###############################################################################
# HUGGINGFACE DEPLOYMENT
###############################################################################

HF_MODEL_DIR := OCR-quality-assessment-unigram

# Template for per-language deployment
define deploy_bloom_template
.PHONY: deploy-$(1)-bloom
deploy-$(1)-bloom: $(call bloom_path,$(1))
	@echo "Deploying $(1) bloom filter..."
	@# Published filters are immutable (RELEASE_PROCESS.md): refuse to replace one.
	git -C $(HF_MODEL_DIR) pull --ff-only -q
	@if git -C $(HF_MODEL_DIR) cat-file -e HEAD:$$(notdir $$<) 2>/dev/null; then \
		echo "ERROR: $$(notdir $$<) is already published in $(HF_MODEL_DIR)." >&2; \
		echo "       Published filters must not change; build a new VERSION instead." >&2; \
		exit 1; \
	fi
	cp -a $$< $$<.log $$<.json $(HF_MODEL_DIR)/
	cd $(HF_MODEL_DIR) && \
		git add . && \
		git commit -m "Update Bloom filter: $(VERSION) $(1) $(MODEL_SHORT_NAME) FP=$(FP_PROB)" && \
		git push
	@echo "$(1) bloom filter deployed successfully"
endef

# Generate deployment targets for all languages
$(foreach lang,$(LANGUAGE_LIST),$(eval $(call deploy_bloom_template,$(lang))))

# Deploy all bloom filters sequentially (git commits can't be parallel)
.PHONY: deploy-all-blooms
deploy-all-blooms:
	@for lang in $(LANGUAGE_LIST); do \
		$(MAKE) deploy-$$lang-bloom || exit 1; \
	done

###############################################################################
# LOCAL INSTALLATION (for iterative testing, e.g. by impresso-reocr-cookbook)
###############################################################################

# USER-VARIABLE: LOCAL_BLOOM_DIR
# Directory that collects locally built filters under their published file
# names (ocrqa-wp_v{VERSION}-{lang}.bloom + .json + .log). Point OCRQA_BLOOM_DIR
# of impresso-reocr-cookbook to it. Installing again overwrites the same version.
LOCAL_BLOOM_DIR ?= $(abspath local-blooms)

define install_local_bloom_template
.PHONY: install-local-$(1)-bloom
install-local-$(1)-bloom: $(call bloom_path,$(1))
	mkdir -p $(LOCAL_BLOOM_DIR)
	cp -a $$< $$<.json $$<.log $(LOCAL_BLOOM_DIR)/
	@echo "Installed $$(notdir $$<) in $(LOCAL_BLOOM_DIR)"
endef

$(foreach lang,$(LANGUAGE_LIST),$(eval $(call install_local_bloom_template,$(lang))))

.PHONY: install-local-all-blooms
install-local-all-blooms: $(foreach lang,$(LANGUAGE_LIST),install-local-$(lang)-bloom)

###############################################################################
# LEXICON MANAGEMENT
###############################################################################

.PHONY: compress-lexicons
compress-lexicons:
	bzip2 lex/*/*.tsv

.PHONY: decompress-lexicons
decompress-lexicons:
	bunzip2 lex/*/*.tsv.bz2 || true

.PHONY: sort-lexicons
sort-lexicons: 
	@for f in lex/*/*.rw.txt; do \
		[ -f "$$f" ] || continue; \
		echo "Sorting: $$f"; \
		sort -u "$$f" > "$$f.tmp" && mv "$$f.tmp" "$$f"; \
	done

###############################################################################
# TARGET: setup-uv
#: Installs the locked Python environment into .venv with uv
setup:: setup-uv
setup-uv:
	uv sync --dev
.PHONY: setup-uv

# TESTING
###############################################################################

.PHONY: test test-cov test-unit lint type-check qa
test:
	uv run pytest tests/ -v

test-cov:
	uv run pytest tests/ -v --cov=lib --cov-report=html --cov-report=term

test-unit:
	uv run pytest tests/ -v -m "unit"

lint:
	uv run flake8 lib/ tests/ --max-line-length=88 --extend-ignore=E203,W503

type-check:
	uv run mypy lib/ --ignore-missing-imports

qa: test lint type-check
	@echo "All quality checks passed!"

###############################################################################
# HELP
###############################################################################

help::
	@echo ""
	@echo "Usage: make [target]"
	@echo ""
	@echo "Bloom Filter Targets:"
	@echo "  de-bloom, fr-bloom, en-bloom, lb-bloom, nl-bloom  Build bloom filter for specific language"
	@echo "  all-blooms                    Build all bloom filters (supports -j parallel)"
	@echo "  deploy-XX-bloom               Deploy specific language bloom filter"
	@echo "  deploy-all-blooms             Deploy all bloom filters"
	@echo "  install-local-XX-bloom        Copy a built filter to LOCAL_BLOOM_DIR (no upload)"
	@echo "  install-local-all-blooms      Same for all languages"
	@echo ""
	@echo "Lexicon Management:"
	@echo "  compress-lexicons             Compress TSV files with bzip2"
	@echo "  decompress-lexicons           Decompress bzip2 TSV files"
	@echo "  sort-lexicons                 Sort and deduplicate .rw.txt files"
	@echo ""
	@echo "Testing:"
	@echo "  test                          Run all tests"
	@echo "  test-cov                      Run tests with coverage"
	@echo "  qa                            Run all quality checks"
	@echo ""
	@echo "Variables:"
	@echo "  LANGUAGE_LIST=$(LANGUAGE_LIST)"
	@echo "  VERSION=$(VERSION)"
	@echo "  FP_PROB=$(FP_PROB)"
	@echo "  ADAPTIVE_BASE_FREQ=$(ADAPTIVE_BASE_FREQ)"
	@echo ""
	@echo "Examples:"
	@echo "  make -j4 all-blooms           # Build all languages in parallel"
	@echo "  make de-bloom                 # Build only German"
	@echo "  make deploy-de-bloom          # Deploy German to HuggingFace"

.DEFAULT_GOAL := help

include cookbook-repo-addons/wiki.mk
