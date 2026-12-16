#!/usr/bin/env jq -rf
# Extract unknown words from check_words_bloom.py JSON output
# Usage: jq -rf extract_unknowns.jq results.json
#    or: python check_words_bloom.py input.jsonl.bz2 lexicon.bloom | jq -rf extract_unknowns.jq

.unknowns[] | .w
