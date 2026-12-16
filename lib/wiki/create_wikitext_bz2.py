"""Create tokenized WikiText from WikiExtractor JSON bz2 output.

Articles are tokenized using the Moses tokenizer (sacremoses).
Articles with fewer than 100 tokens are skipped.
"""

import argparse
import bz2
import json
import re
from pathlib import Path
from typing import Iterator, Optional

from sacremoses import MosesTokenizer


def get_texts(root: Path) -> Iterator[str]:
    """Yield article texts from WikiExtractor output directories."""
    for dir_ in sorted(root.iterdir()):
        if not dir_.is_dir():
            print(f"Ignoring {dir_}")
            continue
        for wiki_file in sorted(dir_.iterdir()):
            if wiki_file.suffix != ".bz2":
                print(f"Ignoring {wiki_file}")
                continue
            print(f"Working on {wiki_file}")
            with bz2.open(wiki_file, mode="rt", encoding="utf-8") as f_in:
                for line in f_in:
                    article = json.loads(line)
                    text = article["text"]
                    title = article["title"]
                    if text.strip() == title:
                        continue
                    yield f"={title}=\n{text}"


def write_wikitext(
    file_path: Path,
    text_iter: Iterator[str],
    mt: MosesTokenizer,
    num_tokens: Optional[int],
    mode: str = "w",
) -> None:
    """Tokenize articles and write them to file_path."""
    total_num_tokens = 0
    print(f"Writing to {file_path}...")
    i = 0
    with open(file_path, mode, encoding="utf-8") as f_out:
        for i, text in enumerate(text_iter):
            num_tokens_article = 0
            tokenized_paragraphs = []
            for paragraph in text.split("\n"):
                paragraph = re.sub(r"<.+?>", "", paragraph)
                paragraph = re.sub(r"^=\s*.+?\s*=$", "", paragraph)
                tokenized = mt.tokenize(
                    paragraph.strip(), return_str=True, escape=False
                )
                tokenized_paragraphs.append(tokenized)

                tokens = [t for t in tokenized.split(" ") if t]
                num_tokens_article += len(tokens) + 1

            if num_tokens_article < 100:
                continue

            for tokenized in tokenized_paragraphs:
                f_out.write(tokenized + "\n")

            total_num_tokens += num_tokens_article + 1
            if num_tokens is not None and total_num_tokens > num_tokens:
                break
            if i % 10000 == 0 and i > 0:
                print(
                    f"Processed {i:,} documents. Total # tokens: {total_num_tokens:,}."
                )
    print(f"{file_path}. # documents: {i:,}. # tokens: {total_num_tokens:,}.")


def main(args: argparse.Namespace) -> None:
    input_path = Path(args.input)
    output = Path(args.output)
    if not input_path.exists():
        raise FileNotFoundError(f"Input directory does not exist: {input_path}")
    output.mkdir(parents=True, exist_ok=True)

    mt = MosesTokenizer(args.lang)
    text_iter = get_texts(input_path)
    write_wikitext(output / "wiki.tokens.txt", text_iter, mt, None)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Tokenize WikiExtractor JSON bz2 output with MosesTokenizer."
    )
    parser.add_argument(
        "-i",
        "--input",
        required=True,
        help=(
            "Directory where Wikipedia data extracted with WikiExtractor is located "
            "(AA, AB, AC, ...)."
        ),
    )
    parser.add_argument(
        "-o",
        "--output",
        required=True,
        help="Output directory where wiki.tokens.txt will be saved.",
    )
    parser.add_argument(
        "-l",
        "--lang",
        required=True,
        help="ISO language code of the Wikipedia dump (e.g. de, fr, en, lb, nl).",
    )
    main(parser.parse_args())
