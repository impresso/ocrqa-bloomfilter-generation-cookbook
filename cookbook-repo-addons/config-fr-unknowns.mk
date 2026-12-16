# configuration file for running the impresso-ocr-qa-unigram pipeline in
# --verbose-output mode for collecting unknowns for German
# CONFIG_LOCAL_MAKE=cookbook-repo-addons/config-fr-unknowns.mk make extract-fr
# CONFIG_LOCAL_MAKE=cookbook-repo-addons/config-fr-unknowns.mk NEWSPAPER=EXP make extract-fr triage-fr

NEWSPAPER ?= FedGazFr
LANGUAGE ?= fr
EXTRACT_LANGUAGE ?= fr
S3_BUCKET_OCRQA ?= 140-processed-data-sandbox
PROCESS_LABEL_OCRQA ?= ocrqalexicon
OCRQA_LANGUAGES_OPTION ?= fr
# Use HuggingFace bloom filter (production) or local path for testing:
# For local testing: build.d/fp_prob_0.00005_base_4500.0/ocrqa-wp_v2.0.0-fr.bloom
# For production: hf://impresso-project/OCR-quality-assessment-unigram/ocrqa-wp_v2.0.0-fr.bloom
OCRQA_BLOOMFILTERS_OPTION ?= hf://impresso-project/OCR-quality-assessment-unigram/ocrqa-wp_v2.0.0-fr.bloom 
OCRQA_VERBOSE_OUTPUT_OPTION ?= --verbose-output
