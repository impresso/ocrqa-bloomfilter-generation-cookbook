
EXTRACT_LANGUAGE ?= fr
MAX_ANNOTATIONS ?= 20

# Diff tool for showing changes (can be overridden)
# Examples: "diff -u", "git diff --no-index --color", "code --diff"
DIFF_TOOL ?= diff -u

# Base directory for lexicon files
LEX_DIR := lex/$(EXTRACT_LANGUAGE)

# S3 prefix of existing OCR QA results (verbose output with unknown words),
# written by the impresso-ocr-qa-unigram pipeline. extract-* only reads them;
# it does not run OCR QA, so the filter used is the one of that run.
OCRQA_RESULTS_S3_PREFIX ?= s3://140-processed-data-sandbox/ocrqalexicon/ocrqalexicon-ocrqa-wp_v1.0.5_v1-0-0

extract-$(EXTRACT_LANGUAGE):
	mkdir -p $(BUILD_DIR)/triage-$(EXTRACT_LANGUAGE) && \
	python lib/extract_unknown_words.py \
	--s3-prefix $(OCRQA_RESULTS_S3_PREFIX)/$(NEWSPAPER) \
	-e $(BUILD_DIR)/triage-$(EXTRACT_LANGUAGE)/$(NEWSPAPER).txt \
	-t $(BUILD_DIR)/triage-$(EXTRACT_LANGUAGE)/$(NEWSPAPER).tsv \
	-l $(EXTRACT_LANGUAGE)

triage-$(EXTRACT_LANGUAGE):
	@python lib/triage_script.py \
	--max-annotation $(MAX_ANNOTATIONS) \
	--unclear_file $(LEX_DIR)/unclear_words.txt \
	--ocr_error_file $(LEX_DIR)/ocr_errors.nw.txt \
	--realword_ocr_error_file $(LEX_DIR)/realword_ocr_errors.nw.txt \
	--old_spelling_file $(LEX_DIR)/old_spelling.rw.txt \
	--modern_spelling_file $(LEX_DIR)/modern_spelling.rw.txt \
	$(BUILD_DIR)/triage-$(EXTRACT_LANGUAGE)/$(NEWSPAPER).txt
	@echo "Merging curated words into lexicon files..."
	@python lib/merge_triage_results.py \
	--diff-tool "$(DIFF_TOOL)" \
	$(LEX_DIR)/unclear_words.txt \
	$(LEX_DIR)/ocr_errors.nw.txt \
	$(LEX_DIR)/realword_ocr_errors.nw.txt \
	$(LEX_DIR)/old_spelling.rw.txt \
	$(LEX_DIR)/modern_spelling.rw.txt

# Triage any TSV with a header line whose first column is the word, e.g. the
# candidate lists of impresso-reocr-cookbook (reports.d/...). The other
# columns are shown next to each word.
#   make triage-tsv-de TRIAGE_TSV=../impresso-reocr-cookbook/reports.d/fzg_bnn_10sample/falsely_known_de_ocr_errors_v201.tsv
TRIAGE_TSV ?=

triage-tsv-$(EXTRACT_LANGUAGE):
	@test -n "$(TRIAGE_TSV)" || { echo "Set TRIAGE_TSV=path/to/file.tsv"; exit 1; }
	@python lib/triage_script.py \
	--header \
	--max-annotation $(MAX_ANNOTATIONS) \
	--unclear_file $(LEX_DIR)/unclear_words.txt \
	--ocr_error_file $(LEX_DIR)/ocr_errors.nw.txt \
	--realword_ocr_error_file $(LEX_DIR)/realword_ocr_errors.nw.txt \
	--old_spelling_file $(LEX_DIR)/old_spelling.rw.txt \
	--modern_spelling_file $(LEX_DIR)/modern_spelling.rw.txt \
	$(TRIAGE_TSV)
	@echo "Merging curated words into lexicon files..."
	@python lib/merge_triage_results.py \
	--diff-tool "$(DIFF_TOOL)" \
	$(LEX_DIR)/unclear_words.txt \
	$(LEX_DIR)/ocr_errors.nw.txt \
	$(LEX_DIR)/realword_ocr_errors.nw.txt \
	$(LEX_DIR)/old_spelling.rw.txt \
	$(LEX_DIR)/modern_spelling.rw.txt
