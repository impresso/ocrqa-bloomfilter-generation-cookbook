#!/usr/bin/env python3
"""
Interactive tokenizer - reads text from stdin and outputs subtokens.

Usage:
    echo "hello~world" | python3 tokenize_stdin.py
    python3 tokenize_stdin.py <<< "test|||here"
    python3 tokenize_stdin.py  # then type text and press Ctrl+D
"""

import sys

from impresso_pipelines.ocrqa.ocrqa_pipeline import subtokens


def main():
    # Read all input from stdin
    text = sys.stdin.read().strip()

    if not text:
        print("Error: No input provided", file=sys.stderr)
        print("Usage: echo 'your text' | python3 tokenize_stdin.py", file=sys.stderr)
        sys.exit(1)

    # Get subtokens
    tokens = subtokens(text, version="2")

    # Output as list
    print(tokens)


if __name__ == "__main__":
    main()
