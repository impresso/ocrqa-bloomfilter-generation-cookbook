#!/usr/bin/env jq -rf
# Extract known words from check_words_bloom.py JSON output
# Usage: jq -rf extract_knowns.jq results.json
#    or: python check_words_bloom.py input.jsonl.bz2 lexicon.bloom | jq -rf extract_knowns.jq

.unknowns[] | .w
