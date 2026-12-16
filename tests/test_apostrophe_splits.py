"""Apostrophe tokenization of normalization v2 (impresso-pipelines).

Records the current behavior: an apostrophe followed by a single final letter
is split off ("it's" -> "it", "'s"; also "don't" -> "don", "'t"); a single
letter plus apostrophe at the start is split off ("l'auto" -> "l'", "auto");
other word-internal apostrophes are kept. A failure here means the pinned
impresso-pipelines version changed the normalization.
"""

from functools import partial

import pytest

from impresso_pipelines.ocrqa.ocrqa_pipeline import subtokens as _subtokens

subtokens = partial(_subtokens, version="2")

CASES = [
    # apostrophe + single final letter: split
    ("it's", ["it", "'s"]),
    ("that's", ["that", "'s"]),
    ("don't", ["don", "'t"]),
    ("can't", ["can", "'t"]),
    ("won't", ["won", "'t"]),
    # apostrophe + several final letters: kept
    ("we'll", ["we'll"]),
    # single-letter elision at the start: split
    ("d'un", ["d'", "un"]),
    ("l'auto", ["l'", "auto"]),
    ("c'est", ["c'", "est"]),
    # longer prefix or internal apostrophe: kept
    ("qu'il", ["qu'il"]),
    ("aujourd'hui", ["aujourd'hui"]),
    ("ge'nt", ["ge'nt"]),
    # combined
    ("it's l'auto", ["it", "'s", "l'", "auto"]),
]


@pytest.mark.parametrize("text,expected", CASES)
def test_apostrophe_splits(text, expected):
    assert subtokens(text) == expected
