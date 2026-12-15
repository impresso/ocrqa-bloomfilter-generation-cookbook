#!/usr/bin/env python3
"""Preprocess tokenized Wikipedia text (histnorm-style normalization)."""

import argparse
import re
import unicodedata
from typing import Iterator, List

SENTENCEFINAL = set(".!;:?")
DIGITRE = re.compile(r"^[\d.,'`-]+$")


def digit_sub(match: re.Match[str]) -> str:
    return re.sub(r"\d", "0", match.group())


def iter_sentences(line: str) -> Iterator[List[str]]:
    result: List[str] = []
    for word in line.split():
        result.append(word)
        if word in SENTENCEFINAL:
            yield result
            result = []
    yield result


def main(args: argparse.Namespace) -> None:
    for line in args.infile:
        if not line.rstrip():
            if not args.filter_boundaries:
                print()
            continue

        for tokens in iter_sentences(line):
            if len(tokens) < 2 and args.filter_empty:
                continue
            if args.filter_punctuation:
                tokens = [
                    t
                    for t in tokens
                    if not all(unicodedata.category(ch).startswith("P") for ch in t)
                ]
            if args.unicode_normalize is not None:
                tokens = [
                    unicodedata.normalize(args.unicode_normalize, t) for t in tokens
                ]
            if args.lower:
                tokens = [t.lower() for t in tokens]
            if args.digits:
                tokens = [DIGITRE.sub(digit_sub, t) for t in tokens]
            if args.spaces != " ":
                tokens = [re.sub(" ", args.spaces, t) for t in tokens]
            print(" ".join(tokens))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Preprocess tokenized Wikipedia text for unigram frequency counts."
    )
    parser.add_argument(
        "infile", type=argparse.FileType("r", encoding="UTF-8"), help="Input file"
    )
    parser.add_argument(
        "-A",
        "--all",
        action="store_true",
        default=False,
        help='Equivalent to "-bdepl -s ÷ -u NFC"; overrides all other options',
    )
    parser.add_argument(
        "-b",
        "--filter-boundaries",
        action="store_true",
        default=False,
        help="Remove empty lines (indicating sentence boundaries)",
    )
    parser.add_argument(
        "-d",
        "--digits",
        action="store_true",
        default=False,
        help="Replace digits in numeric tokens with zeroes",
    )
    parser.add_argument(
        "-e",
        "--filter-empty",
        action="store_true",
        default=False,
        help="Filter sentences with fewer than 2 tokens",
    )
    parser.add_argument(
        "-l", "--lower", action="store_true", default=False, help="Lowercase everything"
    )
    parser.add_argument(
        "-p",
        "--filter-punctuation",
        action="store_true",
        default=False,
        help="Filter tokens consisting only of punctuation characters",
    )
    parser.add_argument(
        "-s",
        "--spaces",
        type=str,
        default=" ",
        help=(
            'Replace spaces within tokens with this character (default: "%(default)s")'
        ),
    )
    parser.add_argument(
        "-u",
        "--unicode-normalize",
        choices=("NFC", "NFKC", "NFD", "NFKD"),
        default=None,
        help="Perform Unicode normalization to given standard form (default: None)",
    )

    parsed_args = parser.parse_args()
    if parsed_args.all:
        parsed_args.filter_boundaries = True
        parsed_args.digits = True
        parsed_args.filter_empty = True
        parsed_args.filter_punctuation = True
        parsed_args.lower = True
        parsed_args.spaces = "÷"
        parsed_args.unicode_normalize = "NFC"

    main(parsed_args)
