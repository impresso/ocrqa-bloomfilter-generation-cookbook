# Makefile for collecting and processing OCRQA data
# Read the README.md for more information on how to use this Makefile.
# Or run `make` for online help.

###
# SETTINGS FOR THE MAKE PROGRAM

# Define the shell to use for executing commands
SHELL := /bin/dash

# Enable strict error handling
export SHELLOPTS := errexit:pipefail

# Keep intermediate files generated for the build process
.SECONDARY:

# Delete intermediate files if the target fails
.DELETE_ON_ERROR:

# Suppress all default rules
.SUFFIXES:

# A variable for representing an empty string
EMPTY :=
#  we cannot use log.debug here because it is not defined yet.
#  $(call log.debug, EMPTY)

###
# SETTINGS FOR THE BUILD PROCESS
CONFIG_LOCAL_MAKE ?= config.local.mk

# Load local config if it exists (ignore silently if it does not exists)
-include $(CONFIG_LOCAL_MAKE)


# Load our make logging functions
include cookbook/log.mk

# now we can show the content of the local config
  $(call log.debug, CONFIG_LOCAL_MAKE)

# Set the logging level: DEBUG, INFO, WARNING, ERROR
LOGGING_LEVEL ?= INFO

include cookbook/setup.mk

# help: Show this help message
help::
	@echo ""
	@echo "Usage: make [target]"


.DEFAULT_GOAL := help
PHONY_TARGETS += help


include cookbook/setup_python.mk


###############################################################################
# BLOOM FILTER FILE COMPILATION
###############################################################################
# Define required variables

#LANGUAGE_LIST ?= de de19th fr
LANGUAGE_LIST ?= de fr


VERSION           ?= 1.0.5
LANGUAGE          := de
TASK			  := ocrqa
MODEL_SHORT_NAME  := wp
FP_PROB           := 0.001
# MODEL_ID = TASK [ "_" SUBTASK ] "-" MODEL_SPECIFITY [ "_" MODEL_VERSION ] "-" LANG  ;

de-REALWORD-FILES := lex/de/realwords.rw.txt lex/de/oldspelling.rw.txt
de-FREQUENCY-FILES := lex/de/dewiki.unigram.freq.tsv
de-NONWORD-FILES := lex/de/nonwords.nw.txt

fr-REALWORD-FILES := lex/fr/realwords.rw.txt lex/fr/morphalou31.rw.txt
fr-FREQUENCY-FILES := lex/fr/frwiki.unigram.freq.tsv
fr-NONWORD-FILES := lex/fr/nonwords.nw.txt

# Path to the built Bloom filter dictionary file
# MODEL_ID_SCHEMA: spacy_v3.6.0-multilingual
BLOOM_FILTER_FILE := $(BUILD_DIR)/fp_prob_$(FP_PROB)/$(TASK)-$(MODEL_SHORT_NAME)_v$(VERSION)-$(LANGUAGE).bloom
  $(call log.info, BLOOM_FILTER_FILE)



HF_MODEL_DIR      := OCR-quality-assessment-unigram
.PHONY: copy-bloom
copy-bloom:
	@echo "Copying Bloom filter from $(BLOOM_FILTER_FILE) to $(HF_MODEL_DIR)/bloom/"
	cp $(BLOOM_FILTER_FILE) $(HF_MODEL_DIR)/bloom/

.PHONY: commit-bloom
commit-bloom:
	@echo "Committing Bloom filter update in HuggingFace module."
	cd $(HF_MODEL_DIR) && \
	git add bloom/ && \
	git commit -m "Update Bloom filter: $(VERSION) $(LANGUAGE) $(MODEL_SHORT_NAME) FP=$(FP_PROB)"

.PHONY: push-bloom
push-bloom:
	@echo "Pushing committed updates in HuggingFace module."
	cd $(HF_MODEL_DIR) && git push

.PHONY: deploy-bloom
deploy-bloom: copy-bloom commit-bloom push-bloom
	@echo "Bloom filter deployed successfully."

.PHONY: $(PHONY_TARGETS)
