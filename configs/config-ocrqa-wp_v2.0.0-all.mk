###############################################################################
# Configuration for OCR QA Bloom Filter v2.0.0
# 
# This configuration file sets up parameters for generating v2.0.0 Bloom filters
# with v2 normalization (OCR artifacts isolated as separate tokens).
#
# Usage:
#   make CONFIG_LOCAL_MAKE=configs/config-ocrqawp_v2-0-0.mk de-bloom
#   make CONFIG_LOCAL_MAKE=configs/config-ocrqawp_v2-0-0.mk all-blooms
###############################################################################

# Bloom Filter Output Version
# This is the semantic version number used in the filename (e.g., 2.0.0, 2.0.1)
# Minor versions indicate dictionary/threshold changes
VERSION := 2.0.0

# Normalization Version
# This is an integer (1 or 2) indicating the normalization algorithm
# Version 2: enhanced normalization with OCR artifact isolation
NORMALIZATION_VERSION := 2

# Languages to build (can be overridden on command line)
LANGUAGE_LIST := de fr en lb nl

# False Positive Probability
# Lower = larger file but more accurate
# 0.00001 = 1 in 100,000 false positive rate
FP_PROB := 0.00005

###############################################################################
# Frequency Threshold Configuration
###############################################################################

# Adaptive frequency threshold mode (recommended for v2.0.0)
FREQ_THRESHOLD_MODE := adaptive

# Global defaults (used if language-specific values not set)
MIN_FREQUENCY := 2
ADAPTIVE_BASE_FREQ := 500.0
ADAPTIVE_EXPONENT := 2.0

# Legacy mode fallback (only used if FREQ_THRESHOLD_MODE=legacy)
SINGLE_CHAR_MIN_FREQUENCY := 500

###############################################################################
# Language-Specific Overrides
# 
# Threshold settings are calibrated based on Wikipedia corpus size:
# - English: Largest corpus (~6.8M articles) - most aggressive filtering
# - German: Large corpus (~2.8M articles) - aggressive filtering
# - French: Large corpus (~2.5M articles) - aggressive filtering  
# - Dutch: Large corpus (~2.2M articles) - aggressive filtering
# - Luxembourgish: Small corpus (~6K articles) - gentle filtering
###############################################################################

# English configuration (largest Wikipedia)
# Most aggressive filtering due to very large corpus size
en_MIN_FREQUENCY := 2
en_ADAPTIVE_BASE_FREQ := 4000.0
en_ADAPTIVE_EXPONENT := 2.72

# French configuration (large Wikipedia)
# Aggressive filtering for large corpus
fr_MIN_FREQUENCY := 2
fr_ADAPTIVE_BASE_FREQ := 2500.0
fr_ADAPTIVE_EXPONENT := 2.0

# German configuration (large Wikipedia)
# Aggressive filtering for large corpus
de_MIN_FREQUENCY := 2
de_ADAPTIVE_BASE_FREQ := 2500.0
de_ADAPTIVE_EXPONENT := 2.0
# Luxembourgish configuration (small Wikipedia)
# Gentle filtering due to small corpus size
# Uses v2 normalization with apostrophe handling (lb_LANGUAGE_CODE := lb)
lb_MIN_FREQUENCY := 2
lb_ADAPTIVE_BASE_FREQ := 500.0
lb_ADAPTIVE_EXPONENT := 2.0
lb_LANGUAGE_CODE := lb

# Dutch configuration (large Wikipedia)
# Aggressive filtering for large corpus
nl_MIN_FREQUENCY := 2
nl_ADAPTIVE_BASE_FREQ := 2500.0
nl_ADAPTIVE_EXPONENT := 2.0
nl_LANGUAGE_CODE := nl

###############################################################################
# Build and Deployment Settings
###############################################################################

# Task identifier
TASK := ocrqa

# Model short name (wp = word probability)
MODEL_SHORT_NAME := wp

# HuggingFace model directory for deployment
HF_MODEL_DIR := OCR-quality-assessment-unigram

# Logging level for build process
# Options: DEBUG, INFO, WARNING, ERROR
LOGGING_LEVEL := INFO

###############################################################################
# Notes on Language-Specific Threshold Configuration
###############################################################################
#
# English (base=4000, exp=2.72, min=2):
# Largest Wikipedia (~6.8M articles) - most aggressive filtering
# - 1-char:  4000  | 2-char:  607  | 3-char:  201  | 4-char:  92
# - 5-char:  50    | 7-char:  20   | 10-char: 7    | 15-char: 2
# - 20-char: 2
#
# German (base=2500, exp=2.0, min=2):
# Large Wikipedia (~2.8M articles) - aggressive filtering
# - 1-char:  2500  | 2-char:  625  | 3-char:  277  | 4-char:  156
# - 5-char:  100   | 7-char:  51   | 10-char: 25   | 15-char: 11
# - 20-char: 6     | 30-char: 2 (floor)
#
# French (base=2500, exp=2.0, min=2):
# Large Wikipedia (~2.5M articles) - aggressive filtering
# - 1-char:  2500  | 2-char:  625  | 3-char:  277  | 4-char:  156
# - 5-char:  100   | 7-char:  51   | 10-char: 25   | 15-char: 11
# - 20-char: 6     | 30-char: 2 (floor)
#
# Luxembourgish (base=500, exp=2.0, min=2):
# Small Wikipedia (~6K articles) - gentle filtering
# - 1-char:  500   | 2-char:  125  | 3-char:  55   | 4-char:  31
# - 5-char:  20    | 7-char:  10   | 10-char: 5    | 15-char: 2
# - 20-char: 2
#
# Dutch (base=2500, exp=2.0, min=2):
# Large Wikipedia (~2.2M articles) - aggressive filtering
# - 1-char:  2500  | 2-char:  625  | 3-char:  277  | 4-char:  156
# - 5-char:  100   | 7-char:  51   | 10-char: 25   | 15-char: 11
# - 20-char: 6     | 30-char: 2 (floor)
#
# This calibration ensures that:
# - Large corpora filter aggressively (low-freq items likely errors)
# - Small corpora filter gently (low-freq items may be legitimate rare words)
# - All reach the same MIN_FREQUENCY=2 floor for very long words
#
###############################################################################
