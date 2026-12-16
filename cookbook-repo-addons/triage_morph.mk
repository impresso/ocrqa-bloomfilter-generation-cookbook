
EXTRACT_LANGUAGE ?= de
MAX_ANNOTATIONS ?= 20
# German morphological analyzer (external, not part of this repository).
# It reads one word per line and writes TSV lines whose last column is
# <unknown> for words it cannot analyze. Set the command in config.local.mk:
#   MORPH_ANALYZER_CMD := <analyzer command and options>
MORPH_ANALYZER_CMD ?=
#IGNORE_MORPH_UNKNOWN ?= $(EMPTY)
IGNORE_MORPH_UNKNOWN ?= --ignore-morph-unknown
extract-de-morph:
	@test -n "$(MORPH_ANALYZER_CMD)" || { echo "Set MORPH_ANALYZER_CMD (German morphological analyzer)"; exit 1; }
	mkdir -p $(BUILD_DIR)/triage-$(EXTRACT_LANGUAGE)/ && \
	python lib/extract_unknown_words.py \
	--s3-prefix $(OCRQA_RESULTS_S3_PREFIX)/$(NEWSPAPER)/ \
	-e $(BUILD_DIR)/triage-$(EXTRACT_LANGUAGE)/$(NEWSPAPER).txt \
	-t $(BUILD_DIR)/triage-$(EXTRACT_LANGUAGE)/$(NEWSPAPER).tsv \
	-l $(EXTRACT_LANGUAGE)
	head -n 20000 $(BUILD_DIR)/triage-$(EXTRACT_LANGUAGE)/$(NEWSPAPER).txt | $(MORPH_ANALYZER_CMD) > $(BUILD_DIR)/triage-$(EXTRACT_LANGUAGE)/$(NEWSPAPER).txt.morph

triage-de-morph:
	@python lib/triage_script.py \
	--input-is-morph-analysis  \
	$(IGNORE_MORPH_UNKNOWN) \
	--max-annotation $(MAX_ANNOTATIONS) \
	--unclear_file lex/$(EXTRACT_LANGUAGE)/unclear_words.txt \
	--ocr_error_file lex/$(EXTRACT_LANGUAGE)/ocr_errors.nw.txt \
	--realword_ocr_error_file lex/$(EXTRACT_LANGUAGE)/realword_ocr_errors.nw.txt \
	--old_spelling_file lex/$(EXTRACT_LANGUAGE)/old_spelling.rw.txt \
	--modern_spelling_file lex/$(EXTRACT_LANGUAGE)/modern_spelling.rw.txt \
	$(BUILD_DIR)/triage-$(EXTRACT_LANGUAGE)/$(NEWSPAPER).txt.morph && \
	sort < lex/$(EXTRACT_LANGUAGE)/unclear_words.txt >lex/$(EXTRACT_LANGUAGE)/unclear_words.txt.old && \
	sort < lex/$(EXTRACT_LANGUAGE)/ocr_errors.nw.txt > lex/$(EXTRACT_LANGUAGE)/ocr_errors.nw.txt.old && \
	sort < lex/$(EXTRACT_LANGUAGE)/realword_ocr_errors.nw.txt > lex/$(EXTRACT_LANGUAGE)/realword_ocr_errors.nw.txt.old && \
	sort < lex/$(EXTRACT_LANGUAGE)/old_spelling.rw.txt > lex/$(EXTRACT_LANGUAGE)/old_spelling.rw.txt.old && \
	sort < lex/$(EXTRACT_LANGUAGE)/modern_spelling.rw.txt > lex/$(EXTRACT_LANGUAGE)/modern_spelling.rw.txt.old
	sort -u lex/$(EXTRACT_LANGUAGE)/unclear_words.txt lex/$(EXTRACT_LANGUAGE)/unclear_words.txt.new  > lex/$(EXTRACT_LANGUAGE)/unclear_words.txt.sorted && mv lex/$(EXTRACT_LANGUAGE)/unclear_words.txt.sorted  lex/$(EXTRACT_LANGUAGE)/unclear_words.txt && rm lex/$(EXTRACT_LANGUAGE)/unclear_words.txt.new
	sort -u lex/$(EXTRACT_LANGUAGE)/ocr_errors.nw.txt lex/$(EXTRACT_LANGUAGE)/ocr_errors.nw.txt.new  > lex/$(EXTRACT_LANGUAGE)/ocr_errors.nw.txt.sorted && mv lex/$(EXTRACT_LANGUAGE)/ocr_errors.nw.txt.sorted  lex/$(EXTRACT_LANGUAGE)/ocr_errors.nw.txt && rm lex/$(EXTRACT_LANGUAGE)/ocr_errors.nw.txt.new
	sort -u lex/$(EXTRACT_LANGUAGE)/realword_ocr_errors.nw.txt lex/$(EXTRACT_LANGUAGE)/realword_ocr_errors.nw.txt.new  > lex/$(EXTRACT_LANGUAGE)/realword_ocr_errors.nw.txt.sorted && mv lex/$(EXTRACT_LANGUAGE)/realword_ocr_errors.nw.txt.sorted  lex/$(EXTRACT_LANGUAGE)/realword_ocr_errors.nw.txt && rm lex/$(EXTRACT_LANGUAGE)/realword_ocr_errors.nw.txt.new
	sort -u lex/$(EXTRACT_LANGUAGE)/old_spelling.rw.txt lex/$(EXTRACT_LANGUAGE)/old_spelling.rw.txt.new  > lex/$(EXTRACT_LANGUAGE)/old_spelling.rw.txt.sorted && mv lex/$(EXTRACT_LANGUAGE)/old_spelling.rw.txt.sorted  lex/$(EXTRACT_LANGUAGE)/old_spelling.rw.txt && rm lex/$(EXTRACT_LANGUAGE)/old_spelling.rw.txt.new
	sort -u lex/$(EXTRACT_LANGUAGE)/modern_spelling.rw.txt lex/$(EXTRACT_LANGUAGE)/modern_spelling.rw.txt.new  > lex/$(EXTRACT_LANGUAGE)/modern_spelling.rw.txt.sorted && mv lex/$(EXTRACT_LANGUAGE)/modern_spelling.rw.txt.sorted  lex/$(EXTRACT_LANGUAGE)/modern_spelling.rw.txt && rm lex/$(EXTRACT_LANGUAGE)/modern_spelling.rw.txt.new
	bbdiff lex/$(EXTRACT_LANGUAGE)/unclear_words.txt lex/$(EXTRACT_LANGUAGE)/unclear_words.txt.old || true
	bbdiff lex/$(EXTRACT_LANGUAGE)/ocr_errors.nw.txt lex/$(EXTRACT_LANGUAGE)/ocr_errors.nw.txt.old || true
	bbdiff lex/$(EXTRACT_LANGUAGE)/realword_ocr_errors.nw.txt lex/$(EXTRACT_LANGUAGE)/realword_ocr_errors.nw.txt.old || true
	bbdiff lex/$(EXTRACT_LANGUAGE)/old_spelling.rw.txt lex/$(EXTRACT_LANGUAGE)/old_spelling.rw.txt.old || true
	bbdiff lex/$(EXTRACT_LANGUAGE)/modern_spelling.rw.txt lex/$(EXTRACT_LANGUAGE)/modern_spelling.rw.txt.old || true
