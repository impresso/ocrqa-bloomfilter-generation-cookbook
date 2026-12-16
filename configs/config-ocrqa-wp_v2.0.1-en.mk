###############################################################################
# Unified Configuration for English OCR QA v2.0.1
# 
# This configuration file includes ALL settings for English:
# - Building bloom filters (VERSION, thresholds, sources)
#
# Usage Examples:
#   # Build English bloom filter
#   make CONFIG_LOCAL_MAKE=configs/config-ocrqa-wp_v2.0.1-en.mk en-bloom
###############################################################################

###############################################################################
# BUILD CONFIGURATION
###############################################################################

# Bloom Filter Output Version
# This is the semantic version number used in the filename (e.g., 2.0.0, 2.0.1)
# Minor versions indicate dictionary/threshold changes
VERSION := 2.0.1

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
# English Threshold Details
###############################################################################
#
# English configuration (base=4000.0, exp=2.72, min=2):
# Largest Wikipedia (~6.8M articles) - most aggressive filtering
# - 1-char:  4000  | 2-char:  607  | 3-char:  201  | 4-char:  92
# - 5-char:  50    | 7-char:  20   | 10-char: 7    | 15-char: 2
# - 20-char: 2     | 30-char: 2
#
# This calibration ensures the most aggressive filtering for the largest
# English Wikipedia corpus, where low-frequency items are most likely errors.
#
###############################################################################
