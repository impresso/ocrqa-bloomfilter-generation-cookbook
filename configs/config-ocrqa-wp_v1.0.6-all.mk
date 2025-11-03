###############################################################################
# Configuration for OCR QA Bloom Filter v1.0.6
# 
# This configuration file sets up parameters for generating v1.0.6 Bloom filters
# with v1 normalization (all punctuation becomes spaces, no OCR artifact isolation).
#
# Usage:
#   make CONFIG_LOCAL_MAKE=configs/config-ocrqa-wp_v1.0.6-all.mk de-bloom
#   make CONFIG_LOCAL_MAKE=configs/config-ocrqa-wp_v1.0.6-all.mk all-blooms
###############################################################################

# Bloom Filter Output Version
# This is the semantic version number used in the filename (e.g., 1.0.6, 1.0.7)
# Minor versions indicate dictionary/threshold changes
VERSION := 1.0.6

# Normalization Version
# This is an integer (1 or 2) indicating the normalization algorithm
# Version 1: basic normalization where all punctuation becomes spaces
NORMALIZATION_VERSION := 1

# Languages to build (can be overridden on command line)
LANGUAGE_LIST := de fr en

# False Positive Probability
# Lower = larger file but more accurate
# 0.00001 = 1 in 100,000 false positive rate
FP_PROB := 0.00001

###############################################################################
# Frequency Threshold Configuration
###############################################################################

# Legacy mode for v1 compatibility
FREQ_THRESHOLD_MODE := legacy

# Global defaults
MIN_FREQUENCY := 2
SINGLE_CHAR_MIN_FREQUENCY := 500

# Note: ADAPTIVE_BASE_FREQ and ADAPTIVE_EXPONENT are not used in legacy mode
# but we define them for consistency
ADAPTIVE_BASE_FREQ := 500.0
ADAPTIVE_EXPONENT := 2.0

###############################################################################
# Language-Specific Overrides (v1 compatibility)
###############################################################################

# German configuration (legacy mode)
de_MIN_FREQUENCY := 2
de_SINGLE_CHAR_MIN_FREQUENCY := 500

# French configuration (legacy mode)
fr_MIN_FREQUENCY := 2
fr_SINGLE_CHAR_MIN_FREQUENCY := 500

# English configuration (legacy mode)
en_MIN_FREQUENCY := 2
en_SINGLE_CHAR_MIN_FREQUENCY := 500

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
# Notes on v1 vs v2 Normalization
###############################################################################
#
# v1 Normalization (NORMALIZATION_VERSION := 1.0.5):
# - All punctuation and special characters become spaces
# - Example: "hello~world" → tokens: ['hello', 'world']
# - No language-specific handling
# - Simpler but less accurate for OCR artifact detection
#
# v2 Normalization (NORMALIZATION_VERSION := 2.0.0):
# - OCR artifacts (~, |, §, £, -, etc.) isolated as separate tokens
# - Example: "hello~world" → tokens: ['hello', '~', 'world']
# - Luxembourgish apostrophe handling (ge'nt stays together)
# - Better for detecting OCR quality issues
#
###############################################################################
