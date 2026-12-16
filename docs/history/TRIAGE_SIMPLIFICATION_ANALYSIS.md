# Triage Workflow Simplification Analysis

## Current Issues

### 1. **Massive Code Repetition** (Critical)

Lines 22-36 repeat the same pattern 5 times for different files:

- `unclear_words.txt`
- `ocr_errors.nw.txt`
- `realword_ocr_errors.nw.txt`
- `old_spelling.rw.txt`
- `modern_spelling.rw.txt`

**Current code**: 15 lines (5 files × 3 operations each)
**Potential**: Can be reduced to ~5 lines using Make functions or shell loops

### 2. **Hardcoded Outdated S3 Path**

```makefile
--s3-prefix s3://40-processed-data-sandbox/ocrqalexicon/ocrqalexicon-ocrqa-wp_v1.0.5_v1-0-0/$(NEWSPAPER)
```

- Version `v1.0.5_v1-0-0` is hardcoded
- Should use variables: `$(VERSION)`, `$(NORMALIZATION_VERSION)`, or `$(S3_BUCKET_OCRQA)`, `$(PROCESS_LABEL_OCRQA)`

### 3. **Tool Lock-in: BBEdit Dependency**

`bbdiff` is macOS-specific and requires BBEdit license.

- Not portable to Linux/Windows
- Blocks CI/CD automation
- Not everyone has BBEdit

**Alternatives:**

- `diff -u` (universal, built-in)
- `git diff --no-index` (color, familiar to developers)
- Optional: `code --diff` (VS Code), `vimdiff`, `meld`

### 4. **Inefficient File Operations**

Each file goes through multiple operations:

```bash
# Current: 4 operations per file
sort < file.txt > file.txt.old                                    # 1. Backup
sort -u file.txt file.txt.new > file.txt.sorted                  # 2. Merge
mv file.txt.sorted file.txt                                       # 3. Rename
rm file.txt.new                                                   # 4. Cleanup
bbdiff file.txt file.txt.old || true                             # 5. Diff
```

**Can be simplified to:**

```bash
# Better: 2-3 operations per file
cp file.txt file.txt.old                                          # 1. Backup
sort -u file.txt.old file.txt.new -o file.txt                    # 2. Merge in-place
diff -u file.txt.old file.txt || true                            # 3. Diff
```

### 5. **Missing Error Handling**

No checks if:

- Files exist before processing
- Sort operations succeed
- Triage script completes successfully

### 6. **Poor Variable Naming**

`EXTRACT_LANGUAGE` vs `LANGUAGE` confusion in codebase.

## Proposed Simplifications

### Option A: Use Make Functions (Most Elegant)

```makefile
# Define file list
TRIAGE_FILES := unclear_words.txt ocr_errors.nw.txt realword_ocr_errors.nw.txt \
                old_spelling.rw.txt modern_spelling.rw.txt

# Define base directory
LEX_DIR := lex/$(EXTRACT_LANGUAGE)

# Function to merge and diff a file
define merge-and-diff
	@echo "Processing $(1)..."
	@cp $(LEX_DIR)/$(1) $(LEX_DIR)/$(1).old 2>/dev/null || touch $(LEX_DIR)/$(1).old
	@sort -u $(LEX_DIR)/$(1).old $(LEX_DIR)/$(1).new -o $(LEX_DIR)/$(1) 2>/dev/null || true
	@rm -f $(LEX_DIR)/$(1).new
	@diff -u $(LEX_DIR)/$(1).old $(LEX_DIR)/$(1) || true
endef

triage-$(EXTRACT_LANGUAGE):
	@python lib/triage_script.py \
		--max-annotation $(MAX_ANNOTATIONS) \
		--unclear_file $(LEX_DIR)/unclear_words.txt \
		--ocr_error_file $(LEX_DIR)/ocr_errors.nw.txt \
		--realword_ocr_error_file $(LEX_DIR)/realword_ocr_errors.nw.txt \
		--old_spelling_file $(LEX_DIR)/old_spelling.rw.txt \
		--modern_spelling_file $(LEX_DIR)/modern_spelling.rw.txt \
		$(BUILD_DIR)/triage-$(EXTRACT_LANGUAGE)/$(NEWSPAPER).txt
	$(foreach file,$(TRIAGE_FILES),$(call merge-and-diff,$(file)))
```

**Benefits:**

- 15 lines → ~10 lines (40% reduction)
- Easy to add new files
- DRY principle
- Clearer intent

### Option B: Use Shell Loop (More Readable)

```makefile
triage-$(EXTRACT_LANGUAGE):
	@python lib/triage_script.py ... \
		$(BUILD_DIR)/triage-$(EXTRACT_LANGUAGE)/$(NEWSPAPER).txt
	@for file in unclear_words.txt ocr_errors.nw.txt realword_ocr_errors.nw.txt \
	             old_spelling.rw.txt modern_spelling.rw.txt; do \
		echo "Processing $$file..."; \
		cp lex/$(EXTRACT_LANGUAGE)/$$file lex/$(EXTRACT_LANGUAGE)/$$file.old 2>/dev/null || touch lex/$(EXTRACT_LANGUAGE)/$$file.old; \
		sort -u lex/$(EXTRACT_LANGUAGE)/$$file.old lex/$(EXTRACT_LANGUAGE)/$$file.new -o lex/$(EXTRACT_LANGUAGE)/$$file 2>/dev/null || true; \
		rm -f lex/$(EXTRACT_LANGUAGE)/$$file.new; \
		diff -u lex/$(EXTRACT_LANGUAGE)/$$file.old lex/$(EXTRACT_LANGUAGE)/$$file || true; \
	done
```

**Benefits:**

- Easier to understand for shell users
- 15 lines → ~8 lines (50% reduction)
- Standard shell patterns

### Option C: Move Logic to Python Script (Best Long-term)

Create `lib/merge_triage_results.py`:

```python
#!/usr/bin/env python3
"""Merge triage results and show diffs."""
import sys
import subprocess
from pathlib import Path

def merge_and_diff(filepath: Path):
    old_path = filepath.with_suffix(filepath.suffix + '.old')
    new_path = filepath.with_suffix(filepath.suffix + '.new')

    # Backup
    if filepath.exists():
        old_path.write_text(filepath.read_text())

    # Merge
    if new_path.exists():
        old_lines = set(old_path.read_text().splitlines()) if old_path.exists() else set()
        new_lines = set(new_path.read_text().splitlines())
        merged = sorted(old_lines | new_lines)
        filepath.write_text('\n'.join(merged) + '\n')
        new_path.unlink()

    # Diff
    subprocess.run(['diff', '-u', str(old_path), str(filepath)], check=False)

if __name__ == '__main__':
    for file in sys.argv[1:]:
        merge_and_diff(Path(file))
```

**Makefile becomes:**

```makefile
triage-$(EXTRACT_LANGUAGE):
	@python lib/triage_script.py ... \
		$(BUILD_DIR)/triage-$(EXTRACT_LANGUAGE)/$(NEWSPAPER).txt
	@python lib/merge_triage_results.py \
		lex/$(EXTRACT_LANGUAGE)/unclear_words.txt \
		lex/$(EXTRACT_LANGUAGE)/ocr_errors.nw.txt \
		lex/$(EXTRACT_LANGUAGE)/realword_ocr_errors.nw.txt \
		lex/$(EXTRACT_LANGUAGE)/old_spelling.rw.txt \
		lex/$(EXTRACT_LANGUAGE)/modern_spelling.rw.txt
```

**Benefits:**

- Testable Python code
- Better error handling
- Can add progress indicators
- Cross-platform
- Can easily add features (colored diff, statistics, etc.)

## Additional Improvements

### 1. Fix S3 Path Hardcoding

```makefile
# Add at top of file
S3_BUCKET_OCRQA ?= 40-processed-data-sandbox
PROCESS_LABEL_OCRQA ?= ocrqalexicon
S3_PATH_VERSION ?= $(TASK)-$(MODEL_SHORT_NAME)_v$(VERSION)_v$(NORMALIZATION_VERSION)-0-0

extract-$(EXTRACT_LANGUAGE):
	mkdir -p $(BUILD_DIR)/triage-$(EXTRACT_LANGUAGE) && \
	python lib/extract_unknown_words.py \
		--s3-prefix s3://$(S3_BUCKET_OCRQA)/$(PROCESS_LABEL_OCRQA)/$(PROCESS_LABEL_OCRQA)-$(S3_PATH_VERSION)/$(NEWSPAPER) \
		-e $(BUILD_DIR)/triage-$(EXTRACT_LANGUAGE)/$(NEWSPAPER).txt \
		-t $(BUILD_DIR)/triage-$(EXTRACT_LANGUAGE)/$(NEWSPAPER).tsv \
		-l $(EXTRACT_LANGUAGE)
```

### 2. Replace BBEdit with Universal Diff Tool

Add configuration variable:

```makefile
# Diff tool (can be overridden)
DIFF_TOOL ?= diff -u
# Alternatives:
# DIFF_TOOL ?= git diff --no-index --color
# DIFF_TOOL ?= code --diff
```

### 3. Add Error Handling

```makefile
triage-$(EXTRACT_LANGUAGE):
	@python lib/triage_script.py ... || { echo "Triage failed!"; exit 1; }
	@for file in ...; do \
		[ -f "lex/$(EXTRACT_LANGUAGE)/$$file.new" ] || { echo "Warning: $$file.new not created"; continue; }; \
		# ... rest of processing
	done
```

### 4. Add Help Text

```makefile
help::
	@echo "Data Curation Workflow:"
	@echo "  extract-LANG    Extract unknown words from S3 (e.g., extract-fr)"
	@echo "  triage-LANG     Manually curate unknown words (e.g., triage-fr)"
	@echo ""
	@echo "Variables:"
	@echo "  EXTRACT_LANGUAGE  Target language (default: fr)"
	@echo "  NEWSPAPER         Newspaper ID (e.g., FedGazFr)"
	@echo "  MAX_ANNOTATIONS   Max words to review (default: 20)"
```

## Recommended Implementation Order

1. **Quick Win**: Replace bbdiff with diff -u (1 line change)
2. **Medium**: Use shell loop to eliminate repetition (Option B)
3. **Better**: Fix S3 path hardcoding
4. **Best**: Move to Python script for merge logic (Option C)

## Summary

**Current**: 36 lines, macOS-only, hardcoded, repetitive
**Proposed**: 15-20 lines, cross-platform, configurable, maintainable

**Effort**: Low (2-3 hours)
**Impact**: High (easier to maintain, more portable, less error-prone)
