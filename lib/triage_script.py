"""
Triage Script for ocrqa-bloomfilter-generation-cookbook (OCR QA Bloom filter generation)

This script is designed to assist in the triage of tab-separated data files, particularly
for OCR (Optical Character Recognition) quality assurance and lexicon generation. The script
presents words to a curator for classification into different categories, such as OCR errors,
correct OCR words, unclear words, real word OCR errors, old spelling words, and modern spelling words.

The script supports the following functionalities:
- Loading existing words from specified files to avoid reclassification.
- Presenting words to the curator for classification.
- Saving classified words into new files with a .new extension.
- Handling output of a German morphological analyzer, optionally skipping words it does not know.

Usage:
    python triage_script.py <input_file> [options]

Arguments:
    input_file: Path to the input TSV file.

Options:
    --ocr_error_file: Path to the OCR error file (default: ocr_errors.txt).
    --ocr_word_file: Path to the OCR word file (default: ocr_words.txt).
    --unclear_file: Path to the unclear words file (default: unclear_words.txt).
    --realword_ocr_error_file: Path to the real word OCR error file (default: realword_ocr_errors.txt).
    --old_spelling_file: Path to the old spelling words file (default: old_spelling_words.txt).
    --modern_spelling_file: Path to the modern spelling file (default: modern_spelling.txt).
    --max-annotation: Maximum number of words to present to the curator (default: 100).
    --input-is-morph-analysis: The input file is morphological analyzer output (TSV).
    --ignore-morph-unknown: Skip words with '<unknown>' in the last column (with --input-is-morph-analysis).

Example:
    python triage_script.py data.tsv --max-annotation 50 --input-is-morph-analysis --ignore-morph-unknown
"""

import os
import sys
import argparse

if os.name == "nt":
    import msvcrt
else:
    import tty
    import termios


def get_single_char():
    if os.name == "nt":
        return msvcrt.getch().decode("utf-8")
    else:
        fd = sys.stdin.fileno()
        old_settings = termios.tcgetattr(fd)
        try:
            tty.setraw(sys.stdin.fileno())
            ch = sys.stdin.read(1)
        finally:
            termios.tcsetattr(fd, termios.TCSADRAIN, old_settings)
        return ch


def load_existing_words(file_path):
    if not os.path.exists(file_path):
        return set()
    with open(file_path, "r", encoding="utf-8") as file:
        return set(line.strip().lower() for line in file)


def main():
    parser = argparse.ArgumentParser(description="Triage tab-separated data.")
    parser.add_argument("input_file", help="Path to the input TSV file")
    parser.add_argument(
        "--ocr_error_file",
        default="ocr_errors.nw.txt",
        help="Path to the OCR error file (default: ocr_errors.nw.txt)",
    )
    parser.add_argument(
        "--realword_ocr_error_file",
        default="realword_ocr_errors.nw.txt",
        help=(
            "Path to the real word OCR error file (default: realword_ocr_errors.nw.txt)"
        ),
    )
    parser.add_argument(
        "--ocr_word_file",
        default="ocr_words.rw.txt",
        help="Path to the OCR word file (default: ocr_words.rw.txt)",
    )
    parser.add_argument(
        "--unclear_file",
        default="unclear_words.txt",
        help="Path to the unclear words file (default: unclear_words.txt)",
    )
    parser.add_argument(
        "--old_spelling_file",
        default="old_spelling_words.rw.txt",
        help="Path to the old spelling words file (default: old_spelling_words.rw.txt)",
    )
    parser.add_argument(
        "--max-annotation",
        type=int,
        default=100,
        help="Maximum number of words to present to the curator (default: 100)",
    )
    parser.add_argument(
        "--header",
        action="store_true",
        help=(
            "The first line of the input is a header: skip it and show the other"
            " columns as name=value next to each word (e.g. freq, top_correction)"
        ),
    )
    parser.add_argument(
        "--input-is-morph-analysis",
        action="store_true",
        help="The input file is morphological analyzer output (TSV)",
    )
    parser.add_argument(
        "--ignore-morph-unknown",
        action="store_true",
        help=(
            "Skip words with '<unknown>' in the last column"
            " (with --input-is-morph-analysis)"
        ),
    )
    parser.add_argument(
        "--modern_spelling_file",
        default="modern_spelling.rw.txt",
        help="Path to the modern spelling file (default: modern_spelling.rw.txt)",
    )
    args = parser.parse_args()

    if not os.path.exists(args.input_file):
        print(f"Input file '{args.input_file}' not found.")
        exit(1)

    # Load existing words from the specified files
    existing_errors = load_existing_words(args.ocr_error_file)  # OCR errors
    existing_words = load_existing_words(args.ocr_word_file)  # Correct OCR words
    existing_unclear = load_existing_words(args.unclear_file)  # Unclear words
    existing_realword_ocr_errors = load_existing_words(
        args.realword_ocr_error_file
    )  # Real word OCR errors
    existing_old_spelling = load_existing_words(
        args.old_spelling_file
    )  # Old spelling words
    existing_modern_spelling = load_existing_words(
        args.modern_spelling_file
    )  # Modern spelling words

    categorized_words = set()
    annotation_count = 0

    with open(args.input_file, "r", encoding="utf-8") as infile, open(
        args.ocr_error_file + ".new", "a", encoding="utf-8"
    ) as error_file_new, open(
        args.ocr_word_file + ".new", "a", encoding="utf-8"
    ) as word_file_new, open(
        args.unclear_file + ".new", "a", encoding="utf-8"
    ) as unclear_file_new, open(
        args.realword_ocr_error_file + ".new", "a", encoding="utf-8"
    ) as realword_ocr_error_file_new, open(
        args.old_spelling_file + ".new", "a", encoding="utf-8"
    ) as old_spelling_file_new, open(
        args.modern_spelling_file + ".new", "a", encoding="utf-8"
    ) as modern_spelling_file_new:

        column_names = []
        if args.header:
            column_names = infile.readline().rstrip("\n").split("\t")

        for line in infile:
            if annotation_count >= args.max_annotation:
                print("Reached maximum annotation limit. Stopping...")
                break
            parts = line.strip().split("\t")
            if len(parts) < 1:
                continue
            word = parts[0].lower()  # Convert word to lowercase
            if args.input_is_morph_analysis:
                if args.ignore_morph_unknown and parts[-1] == "<unknown>":
                    continue
            if (
                word in existing_errors
                or word in existing_words
                or word in existing_unclear
                or word in existing_realword_ocr_errors
                or word in existing_old_spelling
                or word in existing_modern_spelling
                or word in categorized_words
            ):
                continue
            print(
                "BAD WORDS: 'e' for OCR ERROR,  'r' for bad real word from OCR"
                " ERROR\nGOOD WORDS  'k' for correct word, 'o' for old spelling, "
                " OTHER: 'u' for unclear case,  'q' toq quit early\n\n",
                end="",
                flush=True,
            )
            context = ""
            if len(parts) > 1 and not args.input_is_morph_analysis:
                names = column_names[1:] or [str(i) for i in range(1, len(parts))]
                context = "   " + "  ".join(
                    f"{n}={v}" for n, v in zip(names, parts[1:])
                )
            print(f"Presenting word: {word}{context}")
            key = get_single_char().strip().lower()
            print(key)  # Print the key to show feedback to the user
            if key == "e":
                error_file_new.write(word + "\n")
                existing_errors.add(word)
            elif key == "k":
                modern_spelling_file_new.write(word + "\n")
                existing_modern_spelling.add(word)
            elif key == "u":
                unclear_file_new.write(word + "\n")
                existing_unclear.add(word)
            elif key == "r":
                realword_ocr_error_file_new.write(word + "\n")
                existing_realword_ocr_errors.add(word)
            elif key == "o":
                old_spelling_file_new.write(word + "\n")
                existing_old_spelling.add(word)
            elif key == "q":
                print("Quitting...")
                break
            elif key == "m":
                modern_spelling_file_new.write(word + "\n")
                existing_modern_spelling.add(word)
            else:
                print("Invalid key pressed. Skipping word.")
            categorized_words.add(word)
            annotation_count += 1


if __name__ == "__main__":
    main()
