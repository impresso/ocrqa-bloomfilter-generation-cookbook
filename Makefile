#### ENABLE LOGGING FIRST
# USER-VARIABLE: LOGGING_LEVEL
# Defines the logging level for the Makefile.

# Load our make logging functions
include cookbook/log.mk

# USER-VARIABLE: CONFIG_LOCAL_MAKE
# Defines the name of the local configuration file to include.
#
# This file is used to override default settings and provide local configuration. If a
# file with this name exists in the current directory, it will be included. If the file
# does not exist, it will be silently ignored. Never add the file called config.local.mk
# to the repository! If you have stored config files in the repository set the
# CONFIG_LOCAL_MAKE variable to a different name.
CONFIG_LOCAL_MAKE ?= config.local.mk
  $(call log.info, CONFIG_LOCAL_MAKE)

# Load local config if it exists (ignore silently if it does not exists)
-include $(CONFIG_LOCAL_MAKE)

# Now we can use the logging function to show the current logging level
  $(call log.info, LOGGING_LEVEL)

# BASIC CONFIGURATION AND SETTINGS FOR THE MAKE PROGRAM
include cookbook/make_settings.mk

# OVERWRITE THE SHELL VARIABLE here if you need to use a different shell than /bin/dash
# SHELL := /bin/bash

###
# SETTINGS FOR THE BUILD PROCESS
CONFIG_LOCAL_MAKE ?= config.local.mk

# Load local config if it exists (ignore silently if it does not exists)
-include $(CONFIG_LOCAL_MAKE)
  $(call log.debug, CONFIG_LOCAL_MAKE)

# help: Show this help message
# This is a double colon target, all relevant targets should add their own help after
# the target definition

help::
	@echo ""
	@echo "Usage: make [target]"
	@echo ""
	@echo "Main Targets:"

.DEFAULT_GOAL := help
PHONY_TARGETS += help

include cookbook/setup.mk
include cookbook/setup_python.mk

###############################################################################
# BLOOM FILTER FILE COMPILATION
# 
# This section handles the creation, management, and deployment of Bloom filter
# dictionaries for OCR quality assessment. Bloom filters are probabilistic data
# structures used to efficiently test whether words are in a dictionary.
#
# The build process:
# 1. Collects lexicon files for each language (frequency lists, curated word lists)
# 2. Creates Bloom filters with specified false positive probability
# 3. Optionally deploys filters to HuggingFace Hub for distribution
###############################################################################

# Define required variables for Bloom filter generation

# Languages to build Bloom filters for
# Can be overridden: make all-blooms LANGUAGE_LIST="de fr"
#LANGUAGE_LIST ?= de de19th fr
LANGUAGE_LIST ?= de fr en 
  $(call log.info, LANGUAGE_LIST)

# Version number for the Bloom filter model
VERSION           ?= 1.0.5
  $(call log.info, VERSION)

# Default language for single-language operations
LANGUAGE          ?= de
  $(call log.info, LANGUAGE)

# Task identifier for the OCR quality assessment
TASK              := ocrqa
  $(call log.info, TASK)

# Short name for the model type (wp = word probability)
MODEL_SHORT_NAME  := wp
  $(call log.info, MODEL_SHORT_NAME)

# False positive probability for Bloom filter (lower = larger file, more accurate)
FP_PROB           := 0.00001
  $(call log.info, FP_PROB)

# Default minimum frequency threshold for including words
MIN_FREQUENCY     ?= 2
  $(call log.info, MIN_FREQUENCY)

# MODEL_ID = TASK [ "_" SUBTASK ] "-" MODEL_SPECIFITY [ "_" MODEL_VERSION ] "-" LANG  ;

###############################################################################
# LANGUAGE-SPECIFIC LEXICON FILE DEFINITIONS
# 
# Each language has its own set of lexicon files that contribute to the Bloom filter.
# Files can be categorized as:
# - .rw.txt: Real word lists (words that should be in dictionary)
# - .nw.txt: Non-word lists (OCR errors, noise words to exclude)
# - .freq.tsv: Frequency lists from Wikipedia or other corpora
###############################################################################

# German lexicon files
# interactive curation files
de_LEX_FILES += lex/de/realword_ocr_errors.nw.txt lex/de/ocr_errors.nw.txt 
de_LEX_FILES += lex/de/old_spelling.rw.txt lex/de/modern_spelling.rw.txt
# other files
de_LEX_FILES += lex/de/dewiki.unigram.freq.tsv.bz2
de_MIN_FREQUENCY ?= 3
  $(call log.info, de_LEX_FILES)
  $(call log.info, de_MIN_FREQUENCY)

# French lexicon files
# interactive curation files
fr_LEX_FILES += lex/fr/realword_ocr_errors.nw.txt lex/fr/ocr_errors.nw.txt
fr_LEX_FILES += lex/fr/old_spelling.rw.txt lex/fr/modern_spelling.rw.txt
# other files
fr_LEX_FILES += lex/fr/morph.rw.txt.bz2 lex/fr/single_char.rw.txt.bz2 
fr_LEX_FILES += lex/fr/frwiki.unigram.freq.tsv.bz2
fr_MIN_FREQUENCY ?= 2
  $(call log.info, fr_LEX_FILES)
  $(call log.info, fr_MIN_FREQUENCY)

# English lexicon files
en_LEX_FILES += lex/en/modern_spelling.rw.txt lex/en/enwiki.unigram.freq.tsv.bz2
en_MIN_FREQUENCY ?= 5
  $(call log.info, en_LEX_FILES)
  $(call log.info, en_MIN_FREQUENCY)

# Luxembourgish lexicon files
lb_LEX_FILES += lex/lb/lbwiki.unigram.freq.tsv.bz2  lex/lb/wortschatz.freq.tsv.bz2
lb_LEX_FILES += lex/lb/modern_spelling.rw.txt  lex/lb/old_spelling.rw.txt
lb_LEX_FILES += lex/lb/ocr_errors.nw.txt lex/lb/realword_ocr_errors.nw.txt
  $(call log.info, lb_LEX_FILES)

# Path to the built Bloom filter dictionary file
BLOOM_FILTER_FILE := $(BUILD_DIR)/fp_prob_$(FP_PROB)/$(TASK)-$(MODEL_SHORT_NAME)_v$(VERSION)-$(LANGUAGE).bloom
  $(call log.info, BLOOM_FILTER_FILE)

###############################################################################
# BLOOM FILTER BUILD TARGETS
###############################################################################

# Pattern rule to generate a Bloom filter for any language
# Usage: make de-bloom, make fr-bloom, etc.
%-bloom: $(BUILD_DIR)/fp_prob_$(FP_PROB)/$(TASK)-$(MODEL_SHORT_NAME)_v$(VERSION)-%.bloom
	$(call log.info, "Bloom filter for language $* is ready: $<")

help::
	@echo "  %-bloom         Build Bloom filter for specific language (e.g., de-bloom, fr-bloom)"

# Actual build rule for the Bloom filter
# This target creates the Bloom filter from the lexicon files
$(BUILD_DIR)/fp_prob_$(FP_PROB)/$(TASK)-$(MODEL_SHORT_NAME)_v$(VERSION)-%.bloom:
	mkdir -p $(@D) \
	&& \
	python3 lib/ocrqa_create_bloom_filter.py \
		--git-version $(GIT_VERSION) \
		-p $(FP_PROB) \
		--diagnose-bloom \
		-o $@ \
		--min-frequency $(value $*_MIN_FREQUENCY) \
		--log-file $@.log  \
		$(value $*_LEX_FILES)

# Build Bloom filters for all configured languages
all-blooms:
	$(MAKE) $(foreach lang,$(LANGUAGE_LIST),$(lang)-bloom)

help::
	@echo "  all-blooms      Build Bloom filters for all languages: $(LANGUAGE_LIST)"

###############################################################################
# HUGGINGFACE HUB DEPLOYMENT TARGETS
# 
# These targets handle copying, committing, and pushing Bloom filters to a
# HuggingFace Hub repository for distribution and version control.
###############################################################################

# Directory containing the HuggingFace model repository
HF_MODEL_DIR      := OCR-quality-assessment-unigram
  $(call log.info, HF_MODEL_DIR)

# Copy Bloom filter to HuggingFace model directory
# Usage: LANGUAGE=de make copy-bloom
.PHONY: copy-bloom
copy-bloom:
	@echo "Copying Bloom filter from $(BLOOM_FILTER_FILE) to $(HF_MODEL_DIR)/"
	cp -a $(BLOOM_FILTER_FILE) $(BLOOM_FILTER_FILE).log $(HF_MODEL_DIR)

help::
	@echo "  copy-bloom      Copy Bloom filter to HuggingFace model directory (set LANGUAGE=xx)"

# Copy all Bloom filters to HuggingFace directory
all-copy-bloom:
	$(MAKE) $(foreach lang,$(LANGUAGE_LIST),copy-bloom LANGUAGE=$(lang))

help::
	@echo "  all-copy-bloom  Copy all Bloom filters to HuggingFace model directory"

# Commit Bloom filter changes to git repository
.PHONY: commit-bloom
commit-bloom:
	@echo "Committing Bloom filter update in HuggingFace module."
	cd $(HF_MODEL_DIR) && \
	git add . && \
	git commit -m "Update Bloom filter: $(VERSION) $(LANGUAGE) $(MODEL_SHORT_NAME) FP=$(FP_PROB)"

help::
	@echo "  commit-bloom    Commit Bloom filter changes to git repository"

# Push committed changes to remote repository
.PHONY: push-bloom
push-bloom:
	@echo "Pushing committed updates in HuggingFace module."
	cd $(HF_MODEL_DIR) && git push

help::
	@echo "  push-bloom      Push Bloom filter changes to remote repository"

# Complete deployment pipeline: copy, commit, and push
.PHONY: deploy-bloom
deploy-bloom: copy-bloom commit-bloom push-bloom
	@echo "Bloom filter deployed successfully."

help::
	@echo "  deploy-bloom    Deploy Bloom filter (copy, commit, and push) for set LANGUAGE"

# Deploy Bloom filters for all languages
.PHONY: deploy-all-blooms
deploy-all-blooms: $(foreach lang,$(LANGUAGE_LIST),deploy-$(lang)-bloom)

help::
	@echo "  deploy-all-blooms Deploy Bloom filters for all languages: $(LANGUAGE_LIST)"

# Pattern rule to deploy Bloom filter for a specific language
.PHONY: deploy-%-bloom
deploy-%-bloom: %-bloom
	$(MAKE) copy-bloom LANGUAGE=$* && \
	$(MAKE) commit-bloom LANGUAGE=$* && \
	$(MAKE) push-bloom LANGUAGE=$*

help::
	@echo "  deploy-%-bloom  Deploy Bloom filter for specific language (e.g., deploy-de-bloom)"

###############################################################################
# LEXICON FILE MANAGEMENT TARGETS
# 
# These targets help manage the lexicon files used to build Bloom filters,
# including compression, decompression, and sorting operations.
###############################################################################

# Compress all lexicon files using bzip2 to save space
.PHONY: compress-lexicons
compress-lexicons:
	bzip2 lex/*/*.tsv

help::
	@echo "  compress-lexicons Compress all lexicon TSV files using bzip2"

# Decompress lexicon files for processing
.PHONY: decompress-lexicons
decompress-lexicons:
	bunzip2 lex/*/*.txt.bz2 lex/*/*.tsv.bz2

help::
	@echo "  decompress-lexicons Decompress lexicon files compressed with bzip2"

# Sort and remove duplicates from real word (.rw.txt) lexicon files
.PHONY: sort-lexicons
sort-lexicons: decompress-lexicons
	for f in $(shell ls lex/*/*.rw.txt 2>/dev/null || true) ; do \
		echo "Sorting and deduplicating: $$f" ; \
		sort -u "$$f" > "$$f".tmp && mv "$$f".tmp "$$f" ; \
	done

help::
	@echo "  sort-lexicons   Sort and remove duplicates from all .rw.txt lexicon files"

help::
	@echo ""
	@echo "Variables:"
	@echo "  LANGUAGE_LIST   Languages to process (default: $(LANGUAGE_LIST))"
	@echo "  LANGUAGE        Single language for operations (default: $(LANGUAGE))"
	@echo "  VERSION         Bloom filter version (default: $(VERSION))"
	@echo "  FP_PROB         False positive probability (default: $(FP_PROB))"
	@echo "  MIN_FREQUENCY   Minimum word frequency threshold (default: $(MIN_FREQUENCY))"
	@echo ""
	@echo "Examples:"
	@echo "  make de-bloom                    # Build German Bloom filter"
	@echo "  make all-blooms                  # Build all Bloom filters"
	@echo "  make deploy-de-bloom            # Deploy German Bloom filter"
	@echo "  make LANGUAGE=fr deploy-bloom   # Deploy French Bloom filter"
	@echo "  make VERSION=1.1.0 all-blooms  # Build with specific version"

# Include additional makefiles for extended functionality
include cookbook-repo-addons/triage.mk
include cookbook-repo-addons/triage_gertwol.mk
