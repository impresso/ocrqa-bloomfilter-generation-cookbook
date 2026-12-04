# Extract Canonical Text Script

## Overview

`extract_canonical_text.py` is a standalone script that extracts all text from canonical page data with proper dehyphenation handling. It processes the hierarchical structure of canonical pages (regions → paragraphs → lines → tokens) and applies the same dehyphenation logic used in `impresso_langident_systems.py`.

## Features

- **Dehyphenation**: Properly handles hyphenated words by:

  - Skipping the first part of hyphenated words (marked with `hy: true`)
  - Using the normalized form (`nf` field) for the complete word
  - Preserving regular tokens using the `tx` field

- **S3 Support**: Can process data from:

  - S3 prefix patterns (processes all matching `.jsonl.bz2` files)
  - Single S3 files
  - Local files

- **Line-based Output**: Outputs one text line per output line (preserving line structure from the source)

## Usage

### Basic Usage

```bash
# Extract from S3 prefix to stdout
python extract_canonical_text.py \
    -i s3://bucket/NEWSPAPER/pages/NEWSPAPER-YEAR/NEWSPAPER-

# Extract from S3 prefix to file
python extract_canonical_text.py \
    -i s3://bucket/NEWSPAPER/pages/NEWSPAPER-YEAR/NEWSPAPER- \
    -o output.txt

# Extract from local file
python extract_canonical_text.py \
    -i local_pages.jsonl.bz2 \
    -o output.txt
```

### With Logging

```bash
# Enable debug logging to file
python extract_canonical_text.py \
    -i s3://bucket/NEWSPAPER/pages/NEWSPAPER-YEAR/NEWSPAPER- \
    -o output.txt \
    --log-level DEBUG \
    --log-file extraction.log
```

## Command-Line Arguments

| Argument          | Description                                           | Default       |
| ----------------- | ----------------------------------------------------- | ------------- |
| `-i`, `--infile`  | Input file path or S3 prefix (required)               | -             |
| `-o`, `--outfile` | Output file path                                      | `/dev/stdout` |
| `--log-file`      | Write log messages to specified file                  | -             |
| `--log-level`     | Logging level (DEBUG, INFO, WARNING, ERROR, CRITICAL) | `INFO`        |

## Input Format

The script expects canonical page format data in JSONL format (optionally compressed with bz2). Each line should contain a JSON object representing a page with the following structure:

```json
{
  "id": "page-id",
  "r": [
    {
      "pOf": "content-item-id",
      "p": [
        {
          "l": [
            {
              "t": [
                { "tx": "word1" },
                { "tx": "hyphen", "hy": true },
                { "tx": "ated", "nf": "hyphenated" },
                { "tx": "word2", "gn": true },
                { "tx": "3" }
              ]
            }
          ]
        }
      ]
    }
  ]
}
```

## Output Format

The script outputs plain text with one line per line from the source documents. Dehyphenation is applied, and spacing is preserved according to the `gn` (glue next) field.

Example output:

```
This is the first line with hyphenated words properly handled.
This is the second line with word23 glued together.
```

## Dehyphenation Logic

1. **Hyphenated word first part** (`hy: true`): Skipped entirely
2. **Hyphenated word second part** (`nf` field present): Uses the normalized form which contains the complete dehyphenated word
3. **Regular tokens**: Uses the `tx` field
4. **Spacing**: Tokens are followed by a space unless `gn: true` (glue next)

## Dependencies

- `smart_open`: For reading from S3 and local files
- `impresso_cookbook`: For S3 client setup and utilities

Install dependencies:

```bash
pip install smart_open boto3
```

## Example Workflow

```bash
# Extract text from a newspaper year
python extract_canonical_text.py \
    -i s3://impresso-canonical/GDL/pages/GDL-1900/GDL- \
    -o gdl_1900_text.txt \
    --log-level INFO \
    --log-file gdl_1900_extraction.log

# Check the output
head -n 20 gdl_1900_text.txt

# Check the log for statistics
cat gdl_1900_extraction.log | grep "Extraction complete"
```

## Statistics and Logging

The script logs:

- Number of files found (for S3 prefix patterns)
- Processing progress (every 100 pages)
- Final statistics:
  - Total pages processed
  - Total files processed
  - Total lines extracted
  - Output location

## Comparison with impresso_langident_systems.py

This script uses the same text extraction and dehyphenation logic as `impresso_langident_systems.py`, specifically the `_extract_text_from_page()` method. The main differences are:

1. **Purpose**: This script outputs plain text, while `impresso_langident_systems.py` performs language identification
2. **Output**: Line-based text vs. JSON with language predictions
3. **Grouping**: Outputs all lines sequentially vs. grouping by content item

## Troubleshooting

### No files found

If you see "No files found matching S3 prefix", verify:

- The S3 prefix is correct
- The files have `.jsonl.bz2` extension
- You have proper AWS credentials configured

### Empty output

If the output is empty, check:

- The input files are in correct canonical format
- The pages contain regions with text tokens
- Enable `--log-level DEBUG` to see detailed processing information
