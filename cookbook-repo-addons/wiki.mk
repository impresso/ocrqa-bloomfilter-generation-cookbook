###############################################################################
# WIKIPEDIA UNIGRAM FREQUENCY DUMP PIPELINE
#
# Adapted from wp-lmdata-for-histnorm (lib/wp-lmdata.mk).
# Downloads a Wikimedia dump, extracts article text with WikiExtractor,
# tokenizes with MosesTokenizer (sacremoses), normalizes, and produces
# lex/{lang}/{lang}wiki.unigram.freq.tsv.bz2 (freq<TAB>word, sorted descending).
#
# Prerequisites:
#   - wikiextractor (CLI or set WIKIEXTRACTOR_CMD="python3 path/to/WikiExtractor.py")
#   - sacremoses (pip install sacremoses)
#   - curl or wget, bzip2, bzcat
#
# Usage:
#   make wiki-unigram-nl
#   make WIKI_THREADS=16 wiki-unigram-nl
###############################################################################

WIKI_WORK_DIR ?= $(BUILD_DIR)/wiki
WIKI_THREADS ?= 8
WIKI_UNICODENORM ?= NFKC
WIKI_JSON_CHUNK_SIZE ?= 10M
WIKIEXTRACTOR_CMD ?= wikiextractor

define wiki_lang_rules

.PHONY: wiki-download-$(1) wiki-extract-$(1) wiki-tokenize-$(1) wiki-unigram-$(1)

wiki-download-$(1): $(WIKI_WORK_DIR)/$(1)/$(1)wiki-latest-pages-articles.xml.bz2

$(WIKI_WORK_DIR)/$(1)/$(1)wiki-latest-pages-articles.xml.bz2:
	@mkdir -p $$(@D)
	curl -fL --retry 3 -o $$@.tmp \
		https://dumps.wikimedia.org/$(1)wiki/latest/$(1)wiki-latest-pages-articles.xml.bz2
	mv $$@.tmp $$@

wiki-extract-$(1): $(WIKI_WORK_DIR)/$(1)/wikiextractor/.done

$(WIKI_WORK_DIR)/$(1)/wikiextractor/.done: $(WIKI_WORK_DIR)/$(1)/$(1)wiki-latest-pages-articles.xml.bz2
	@mkdir -p $$(@D)
	{ $(WIKIEXTRACTOR_CMD) -c --json --processes $(WIKI_THREADS) \
		-b $(WIKI_JSON_CHUNK_SIZE) --no-templates -o $$(@D) $$< \
		2> $$(@).log && touch $$@ ; } || { rm -rf $$(@D) && exit 1 ; }

wiki-tokenize-$(1): $(WIKI_WORK_DIR)/$(1)/tokenized/wiki.tokens.txt.bz2

$(WIKI_WORK_DIR)/$(1)/tokenized/wiki.tokens.txt.bz2: $(WIKI_WORK_DIR)/$(1)/wikiextractor/.done
	@mkdir -p $$(@D)
	rm -f $$@
	python3 lib/wiki/create_wikitext_bz2.py -i $$(<D) -o $$(@D) -l $(1)
	bzip2 -f $$(@:.bz2=)

$(WIKI_WORK_DIR)/$(1)/preprocessed-$(WIKI_UNICODENORM)/wiki.tokens.txt.bz2: $(WIKI_WORK_DIR)/$(1)/tokenized/wiki.tokens.txt.bz2
	@mkdir -p $$(@D)
	rm -f $$@
	bzcat $$< | python3 lib/wiki/preprocess.py -bdel -s ÷ -u $(WIKI_UNICODENORM) /dev/stdin \
		| bzip2 -c > $$@.tmp && mv $$@.tmp $$@

# The frequencies are built in the work directory and copied into the
# versioned lex/ file only when wiki-unigram-$(1) is requested explicitly.
# lex/ has no rule of its own, so a normal Bloom build never rebuilds it
# from a fresh Wikipedia dump.
wiki-unigram-$(1): $(WIKI_WORK_DIR)/$(1)/$(1)wiki.unigram.freq.tsv.bz2
	@mkdir -p lex/$(1)
	cp $$< lex/$(1)/$(1)wiki.unigram.freq.tsv.bz2
	@echo "Updated lex/$(1)/$(1)wiki.unigram.freq.tsv.bz2"

$(WIKI_WORK_DIR)/$(1)/$(1)wiki.unigram.freq.tsv.bz2: $(WIKI_WORK_DIR)/$(1)/preprocessed-$(WIKI_UNICODENORM)/wiki.tokens.txt.bz2
	@mkdir -p $$(@D)
	bzcat $$< | python3 lib/wiki/freqdist_word_count.py | bzip2 -c > $$@.tmp && mv $$@.tmp $$@
	@echo "Generated $$@"

endef

$(foreach lang,$(LANGUAGE_LIST),$(eval $(call wiki_lang_rules,$(lang))))

help::
	@echo ""
	@echo "Wikipedia Unigram Pipeline:"
	@echo "  wiki-download-XX              Download XXwiki-latest-pages-articles.xml.bz2"
	@echo "  wiki-extract-XX               Extract JSON text with WikiExtractor"
	@echo "  wiki-tokenize-XX              Tokenize extracted articles with MosesTokenizer"
	@echo "  wiki-unigram-XX               Generate lex/XX/XXwiki.unigram.freq.tsv.bz2"
