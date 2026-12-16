#!/usr/bin/env python3
"""Count token frequencies from stdin and output `freq<TAB>word` sorted descending."""

import re
import sys
from collections import Counter

PARENS_RE = re.compile(r"\(.*?\)")
BRACKETS_RE = re.compile(r"\[.*?\]")


def main() -> None:
    freq: Counter[str] = Counter()
    for line in sys.stdin:
        line = PARENS_RE.sub("", line.rstrip("\r\n"))
        line = BRACKETS_RE.sub("", line)
        freq.update(line.split())

    for word, count in freq.most_common():
        sys.stdout.write(f"{count}\t{word}\n")


if __name__ == "__main__":
    main()
