###############################################################################
# Unified Configuration for English OCR QA v2.0.0
# 
# This configuration file includes ALL settings for English:
# - Building bloom filters (VERSION, thresholds, sources)
# - Using bloom filters in pipeline (S3, newspaper, bloom filter selection)
#
# Usage Examples:
#   # Build English bloom filter
#   make CONFIG_LOCAL_MAKE=configs/config-ocrqa-wp_v2.0.0-en.mk en-bloom
#
#   # Test with local bloom filter
#   make CONFIG_LOCAL_MAKE=configs/config-ocrqa-wp_v2.0.0-en.mk USE_LOCAL_BLOOM=true extract-en
#
#   # Use production HuggingFace filter
#   make CONFIG_LOCAL_MAKE=configs/config-ocrqa-wp_v2.0.0-en.mk extract-en
###############################################################################

###############################################################################
# BUILD CONFIGURATION
###############################################################################

# Bloom Filter Output Version
# This is the semantic version number used in the filename (e.g., 2.0.0, 2.0.1)
# Minor versions indicate dictionary/threshold changes
VERSION := 2.0.0

# Normalization Version
# This is an integer (1 or 2) indicating the normalization algorithm
# Version 2: enhanced normalization with OCR artifact isolation
NORMALIZATION_VERSION := 2

# Language (fixed for this config)
LANGUAGE := en

# False Positive Probability
# Lower = larger file but more accurate
# 0.00001 = 1 in 100,000 false positive rate
FP_PROB := 0.00005

# Frequency Threshold Configuration
FREQ_THRESHOLD_MODE := adaptive

# English-specific thresholds (largest Wikipedia ~6.8M articles)
# Most aggressive filtering due to very large corpus size
$(LANGUAGE)_MIN_FREQUENCY := 2
$(LANGUAGE)_ADAPTIVE_BASE_FREQ := 4000.0
$(LANGUAGE)_ADAPTIVE_EXPONENT := 2.72

# Task and Model identifiers
TASK := ocrqa
MODEL_SHORT_NAME := wp

# HuggingFace model directory for deployment
HF_MODEL_DIR := OCR-quality-assessment-unigram

# Logging level for build process
LOGGING_LEVEL := INFO

###############################################################################
# PIPELINE CONFIGURATION (for using bloom filters)
###############################################################################

# Default newspaper for unknown word extraction
NEWSPAPER ?= $(EMPTY)

# Extract language (can be overridden)
EXTRACT_LANGUAGE ?= en

# S3 configuration for pipeline
S3_BUCKET_OCRQA ?= 40-processed-data-sandbox
PROCESS_LABEL_OCRQA ?= ocrqalexicon

# OCR QA pipeline options
OCRQA_LANGUAGES_OPTION ?= en
OCRQA_VERBOSE_OUTPUT_OPTION ?= --verbose-output

# Bloom Filter Selection
# Toggle between local (testing) and HuggingFace (production) bloom filters
# Set USE_LOCAL_BLOOM=true to use locally built filter, false for production
USE_LOCAL_BLOOM ?= false

ifeq ($(USE_LOCAL_BLOOM),true)
  # Local bloom filter path (built by this config)
  # Path includes FP_PROB and ADAPTIVE_BASE_FREQ for reproducibility
  OCRQA_BLOOMFILTERS_OPTION ?= build.d/fp_prob_$(FP_PROB)_base_$(ADAPTIVE_BASE_FREQ)/$(TASK)-$(MODEL_SHORT_NAME)_v$(VERSION)-$(LANGUAGE).bloom
else
  # Production HuggingFace bloom filter
  OCRQA_BLOOMFILTERS_OPTION ?= hf://impresso-project/OCR-quality-assessment-unigram/ocrqa-wp_v$(VERSION)-en.bloom
endif

###############################################################################
# English Threshold Details
###############################################################################
#
# English configuration (base=5000.0, exp=2.0, min=2):
# Largest Wikipedia (~6.8M articles) - most aggressive filtering
# - 1-char:  5000  | 2-char:  1250 | 3-char:  555  | 4-char:  312
# - 5-char:  200   | 7-char:  102  | 10-char: 50   | 15-char: 22
# - 20-char: 12    | 25-char: 8    | 30-char: 5    | 35-char: 4
# - 40-char: 3     | 45+char: 2 (floor)
#
# This calibration ensures the most aggressive filtering for the largest
# English Wikipedia corpus, where low-frequency items are most likely errors.
#
###############################################################################
