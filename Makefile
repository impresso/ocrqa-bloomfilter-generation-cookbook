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


.DEFAULT_GOAL := help
PHONY_TARGETS += help


include cookbook/setup.mk
include cookbook/setup_python.mk


###############################################################################
# BLOOM FILTER FILE COMPILATION
###############################################################################
# Define required variables

#LANGUAGE_LIST ?= de de19th fr
LANGUAGE_LIST ?= de fr en 


VERSION           ?= 1.0.5
LANGUAGE          ?= de
TASK              := ocrqa
MODEL_SHORT_NAME  := wp
FP_PROB           := 0.00001
MIN_FREQUENCY     ?= 2
# MODEL_ID = TASK [ "_" SUBTASK ] "-" MODEL_SPECIFITY [ "_" MODEL_VERSION ] "-" LANG  ;


# interactive curation files
de_LEX_FILES += lex/de/realword_ocr_errors.nw.txt lex/de/ocr_errors.nw.txt 
de_LEX_FILES += lex/de/old_spelling.rw.txt lex/de/modern_spelling.rw.txt
# other files
de_LEX_FILES += lex/de/dewiki.unigram.freq.tsv.bz2
de_MIN_FREQUENCY ?= 3

# interactive curation files
fr_LEX_FILES += lex/fr/realword_ocr_errors.nw.txt lex/fr/ocr_errors.nw.txt
fr_LEX_FILES += lex/fr/old_spelling.rw.txt lex/fr/modern_spelling.rw.txt
# other files
fr_LEX_FILES += lex/fr/morph.rw.txt.bz2 lex/fr/single_char.rw.txt.bz2 
fr_LEX_FILES += lex/fr/frwiki.unigram.freq.tsv.bz2

fr_MIN_FREQUENCY ?= 2

en_LEX_FILES += lex/en/modern_spelling.rw.txt lex/en/enwiki.unigram.freq.tsv.bz2

en_MIN_FREQUENCY ?= 5

lb_LEX_FILES += lex/lb/lbwiki.unigram.freq.tsv.bz2  lex/lb/wortschatz.freq.tsv.bz2
lb_LEX_FILES += lex/lb/modern_spelling.rw.txt  lex/lb/old_spelling.rw.txt
lb_LEX_FILES += lex/lb/ocr_errors.nw.txt lex/lb/realword_ocr_errors.nw.txt

# Path to the built Bloom filter dictionary file
BLOOM_FILTER_FILE := $(BUILD_DIR)/fp_prob_$(FP_PROB)/$(TASK)-$(MODEL_SHORT_NAME)_v$(VERSION)-$(LANGUAGE).bloom
  $(call log.info, BLOOM_FILTER_FILE)

# Pattern rule to generate a Bloom filter for any language
%-bloom: $(BUILD_DIR)/fp_prob_$(FP_PROB)/$(TASK)-$(MODEL_SHORT_NAME)_v$(VERSION)-%.bloom
	$(MAKE) $<

# Actual build rule for the Bloom filter
$(BUILD_DIR)/fp_prob_$(FP_PROB)/$(TASK)-$(MODEL_SHORT_NAME)_v$(VERSION)-%.bloom:
	mkdir -p $(@D) && \
	python3 lib/ocrqa_create_bloom_filter.py --git-version $(GIT_VERSION) -p $(FP_PROB) --diagnose-bloom -o $@ --min-frequency $(value $*_MIN_FREQUENCY)  -l $@.log  $(value $*_LEX_FILES)
		 

all-blooms:
	$(MAKE) $(foreach lang,$(LANGUAGE_LIST),$(lang)-bloom)


HF_MODEL_DIR      := OCR-quality-assessment-unigram


.PHONY: copy-bloom
# LANGUAGE=de make copy-bloom
# LANGUAGE=fr make copy-bloom
copy-bloom:
	@echo "Copying Bloom filter from $(BLOOM_FILTER_FILE) to $(HF_MODEL_DIR)/bloom/"
	cp -a $(BLOOM_FILTER_FILE) $(BLOOM_FILTER_FILE).log $(HF_MODEL_DIR)

all-copy-bloom:
	$(MAKE) $(foreach lang,$(LANGUAGE_LIST),$(lang)-bloom)
help::
	@echo "copy-bloom"
	@echo "    Copy Bloom filter to HuggingFace module directory."


.PHONY: commit-bloom
commit-bloom:
	@echo "Committing Bloom filter update in HuggingFace module."
	cd $(HF_MODEL_DIR) && \
	git add bloom/ && \
	git commit -m "Update Bloom filter: $(VERSION) $(LANGUAGE) $(MODEL_SHORT_NAME) FP=$(FP_PROB)"

help::
	@echo "commit-bloom"
	@echo "    Commit Bloom filter changes to git repository."



push-bloom:
	@echo "Pushing committed updates in HuggingFace module."
	cd $(HF_MODEL_DIR) && git push

.PHONY: push-bloom
help::
	@echo "push-bloom"
	@echo "    Push Bloom filter changes to remote repository."



deploy-bloom: copy-bloom commit-bloom push-bloom
	@echo "Bloom filter deployed successfully."

.PHONY: deploy-bloom
help::
	@echo "deploy-bloom"
	@echo "    Deploy Bloom filter (copy, commit, and push)."


deploy-all-blooms: $(foreach lang,$(LANGUAGE_LIST),deploy-$(lang)-bloom)

.PHONY: deploy-all-blooms
help::
	@echo "deploy-all-blooms"
	@echo "    Deploy Bloom filters for all languages (copy, commit, and push)."

deploy-%-bloom: %-bloom
	$(MAKE) copy-bloom LANGUAGE=$* && \
	$(MAKE) commit-bloom LANGUAGE=$* && \
	$(MAKE) push-bloom LANGUAGE=$*

.PHONY: deploy-%-bloom
help::
	@echo "deploy-%-bloom"
	@echo "    Deploy Bloom filter for a specific language (copy, commit, and push)."


compress-lexicons:
	bzip2 lex/*/*.txt lex/*/*.tsv

sort-lexicons: decompress-lexicons
	for f in $(shell ls lex/*/*.rw.txt ) ; do \
		sort -u "$$f" > "$$f".tmp && mv $$f.tmp $$f; \
	done
help::
	@echo "sort-lexicons"
	@echo "    Sort and remove duplicates from all .rw.txt lexicon files."

.PHONY: compress-lexicons
help::
	@echo "compress-lexicons"
	@echo "    Compress all lexicon files using bzip2."


.PHONY: decompress-lexicons
decompress-lexicons:
	bunzip2 lex/*/*.txt.bz2 lex/*/*.tsv.bz2

help::
	@echo "decompress-lexicons"
	@echo "    Decompress lexicon files compressed with bzip2."

include cookbook-repo-addons/triage.mk
include cookbook-repo-addons/triage_gertwol.mk
