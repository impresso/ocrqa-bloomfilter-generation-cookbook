###############################################################################
# Unified Configuration for Luxembourgish OCR QA v2.0.0
# 
# This configuration file includes ALL settings for Luxembourgish:
# - Building bloom filters (VERSION, thresholds, sources)
#
# Usage Examples:
#   # Build Luxembourgish bloom filter
#   make CONFIG_LOCAL_MAKE=configs/config-ocrqa-wp_v2.0.0-lb.mk lb-bloom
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
