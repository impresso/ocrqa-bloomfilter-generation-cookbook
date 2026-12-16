###############################################################################
# Unified Configuration for French OCR QA v2.0.1
# 
# This configuration file includes ALL settings for French:
# - Building bloom filters (VERSION, thresholds, sources)
#
# Usage Examples:
#   # Build French bloom filter
#   make CONFIG_LOCAL_MAKE=configs/config-ocrqa-wp_v2.0.1-fr.mk fr-bloom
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
LANGUAGE := fr

# False Positive Probability
# Lower = larger file but more accurate
# 0.00001 = 1 in 100,000 false positive rate
FP_PROB := 0.00005

# Frequency Threshold Configuration
FREQ_THRESHOLD_MODE := adaptive

# French-specific thresholds (large Wikipedia ~2.5M articles)
# Aggressive filtering for large corpus
$(LANGUAGE)_MIN_FREQUENCY := 2
$(LANGUAGE)_ADAPTIVE_BASE_FREQ := 2500.0
$(LANGUAGE)_ADAPTIVE_EXPONENT := 2.0

# Task and Model identifiers
TASK := ocrqa
MODEL_SHORT_NAME := wp

# HuggingFace model directory for deployment
HF_MODEL_DIR := OCR-quality-assessment-unigram

# Logging level for build process
LOGGING_LEVEL := INFO

###############################################################################
# French Threshold Details
###############################################################################
#
# French configuration (base=2500.0, exp=2.0, min=2):
# Large Wikipedia (~2.5M articles) - aggressive filtering
# - 1-char:  2500  | 2-char:  625  | 3-char:  277  | 4-char:  156
# - 5-char:  100   | 7-char:  51   | 10-char: 25   | 15-char: 11
# - 20-char: 6     | 30-char: 2
#
# This calibration ensures aggressive filtering for the large French Wikipedia
# corpus while maintaining reasonable acceptance of legitimate rare words.
#
###############################################################################
