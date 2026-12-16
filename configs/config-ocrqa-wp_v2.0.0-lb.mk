###############################################################################
# Unified Configuration for Luxembourgish OCR QA v2.0.0
# 
# This configuration file includes ALL settings for Luxembourgish:
# - Building bloom filters (VERSION, thresholds, sources)
# - Using bloom filters in pipeline (S3, newspaper, bloom filter selection)
#
# Usage Examples:
#   # Build Luxembourgish bloom filter
#   make CONFIG_LOCAL_MAKE=configs/config-ocrqa-wp_v2.0.0-lb.mk lb-bloom
#
#   # Test with local bloom filter
#   make CONFIG_LOCAL_MAKE=configs/config-ocrqa-wp_v2.0.0-lb.mk USE_LOCAL_BLOOM=true extract-lb
#
#   # Use production HuggingFace filter
#   make CONFIG_LOCAL_MAKE=configs/config-ocrqa-wp_v2.0.0-lb.mk extract-lb triage-lb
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
LANGUAGE := lb

# Language code for normalization (uses lb for apostrophe handling)
LANGUAGE_CODE := lb

# False Positive Probability
# Lower = larger file but more accurate
# 0.00001 = 1 in 100,000 false positive rate
FP_PROB := 0.00005

# Frequency Threshold Configuration
FREQ_THRESHOLD_MODE := adaptive

# Luxembourgish-specific thresholds (small Wikipedia ~6K articles)
# Gentle filtering due to small corpus size
$(LANGUAGE)_MIN_FREQUENCY := 2
$(LANGUAGE)_ADAPTIVE_BASE_FREQ := 500.0
$(LANGUAGE)_ADAPTIVE_EXPONENT := 2.0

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
# Empty by default (can be overridden)
NEWSPAPER ?= $(EMPTY)

# Extract language (can be overridden)
EXTRACT_LANGUAGE ?= lb

# S3 configuration for pipeline
S3_BUCKET_OCRQA ?= 140-processed-data-sandbox
PROCESS_LABEL_OCRQA ?= ocrqalexicon

# OCR QA pipeline options
OCRQA_LANGUAGES_OPTION ?= lb
OCRQA_VERBOSE_OUTPUT_OPTION ?= --verbose-output

# Bloom Filter Selection
# Toggle between local (testing) and HuggingFace (production) bloom filters
# Set USE_LOCAL_BLOOM=true to use locally built filter, false for production
USE_LOCAL_BLOOM ?= false

ifeq ($(USE_LOCAL_BLOOM),true)
  # Local bloom filter path (built by this config)
  # Path includes FP_PROB and $(LANGUAGE)_ADAPTIVE_BASE_FREQ for reproducibility
  OCRQA_BLOOMFILTERS_OPTION ?= build.d/fp_prob_$(FP_PROB)_base_$($(LANGUAGE)_ADAPTIVE_BASE_FREQ)/$(TASK)-$(MODEL_SHORT_NAME)_v$(VERSION)-$(LANGUAGE).bloom
else
  # Production HuggingFace bloom filter
  OCRQA_BLOOMFILTERS_OPTION ?= hf://impresso-project/OCR-quality-assessment-unigram/ocrqa-wp_v$(VERSION)-lb.bloom
endif

###############################################################################
# Luxembourgish Threshold Details
###############################################################################
#
# Luxembourgish configuration (base=500.0, exp=2.0, min=2):
# Small Wikipedia (~6K articles) - gentle filtering
# - 1-char:  500   | 2-char:  125  | 3-char:  55   | 4-char:  31
# - 5-char:  20    | 7-char:  10   | 10-char: 5    | 15-char: 2
# - 20-char: 2     | 30-char: 2
#
# This calibration uses gentler filtering appropriate for the small
# Luxembourgish Wikipedia corpus, where low-frequency items are more likely
# to be legitimate rare words rather than errors.
#
# Note: Uses LANGUAGE_CODE=lb for proper apostrophe handling in v2 normalization
#
###############################################################################
