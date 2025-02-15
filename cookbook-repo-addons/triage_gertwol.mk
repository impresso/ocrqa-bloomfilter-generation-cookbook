
EXTRACT_LANGUAGE ?= de
MAX_ANNOTATIONS ?= 20
#IGNORE_GERTWOL_UNKNOWN ?= $(EMPTY)
IGNORE_GERTWOL_UNKNOWN ?= --ignore-gertwol-unknown
extract-de-gertwol:
	mkdir -p $(BUILD_DIR)/triage-$(EXTRACT_LANGUAGE)/ && \
	python lib/extract_unknown_words.py \
	--s3-prefix s3://40-processed-data-sandbox/ocrqalexicon/ocrqalexicon-ocrqa-wp_v1.0.5_v1-0-0/$(NEWSPAPER)/ \
	-e $(BUILD_DIR)/triage-$(EXTRACT_LANGUAGE)/$(NEWSPAPER).txt \
	-t $(BUILD_DIR)/triage-$(EXTRACT_LANGUAGE)/$(NEWSPAPER).tsv \
	-l $(EXTRACT_LANGUAGE)
	head -n 20000 $(BUILD_DIR)/triage-$(EXTRACT_LANGUAGE)/$(NEWSPAPER).txt | gertwol-analyser.sh --no-morph -o txt  > $(BUILD_DIR)/triage-$(EXTRACT_LANGUAGE)/$(NEWSPAPER).txt.gertwol

triage-de-gertwol:
	@python lib/triage_script.py \
	--input-is-gertwol  \
	$(IGNORE_GERTWOL_UNKNOWN) \
	--max-annotation $(MAX_ANNOTATIONS) \
	--unclear_file lex/$(EXTRACT_LANGUAGE)/unclear_words.txt \
	--ocr_error_file lex/$(EXTRACT_LANGUAGE)/ocr_errors.nw.txt \
	--realword_ocr_error_file lex/$(EXTRACT_LANGUAGE)/realword_ocr_errors.nw.txt \
	--old_spelling_file lex/$(EXTRACT_LANGUAGE)/old_spelling.rw.txt \
	--modern_spelling_file lex/$(EXTRACT_LANGUAGE)/modern_spelling.rw.txt \
	$(BUILD_DIR)/triage-$(EXTRACT_LANGUAGE)/$(NEWSPAPER).txt.gertwol && \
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
