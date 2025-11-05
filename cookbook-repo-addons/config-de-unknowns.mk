# configuration file for running the impresso-ocr-qa-unigram pipeline in
# --verbose-output mode for collecting unknowns for German
# CONFIG_LOCAL_MAKE=cookbook-repo-addons/config-de-unknowns.mk make triage-de-gertwol

NEWSPAPER ?= FedGazDe
LANGUAGE ?= de
EXTRACT_LANGUAGE ?= de
S3_BUCKET_OCRQA ?= 40-processed-data-sandbox
PROCESS_LABEL_OCRQA ?= ocrqalexicon
OCRQA_LANGUAGES_OPTION ?= de
# Use HuggingFace bloom filter (production) or local path for testing:
# For local testing: build.d/fp_prob_0.00005_base_3500.0/ocrqa-wp_v2.0.0-de.bloom
# For production: hf://impresso-project/OCR-quality-assessment-unigram/ocrqa-wp_v2.0.0-de.bloom
OCRQA_BLOOMFILTERS_OPTION ?= hf://impresso-project/OCR-quality-assessment-unigram/ocrqa-wp_v2.0.0-de.bloom 
OCRQA_VERBOSE_OUTPUT_OPTION ?= --verbose-output
