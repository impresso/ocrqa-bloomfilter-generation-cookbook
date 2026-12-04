# Detailed Approach: Wikipedia-Based Bloom Filters for OCR QA

## Talk Purpose

This document explains the approach used in this repository to build compact
language dictionaries for OCR quality assessment. It is written as source
material for a presentation: each major section can become one or more slides.

The central idea is:

> Build a language-specific word dictionary from Wikipedia frequency data, then
> adjust it with curated include and exclude lists, and store the final accepted
> vocabulary in a Bloom filter for fast large-scale OCR checks.

The focus here is the Wikipedia filter, the length-based frequency decay
function, and the curated lists that modify the filter behavior.

---

## Laymen's Summary: What Is a Bloom Filter?

A Bloom filter is a very compact way to answer one question:

> "Have I probably seen this word before?"

It is useful when we need to check millions or billions of words quickly and do
not want to store a huge plain-text dictionary in memory.

Imagine a Bloom filter as a checklist made of many tiny switches. When we add a
word such as `newspaper`, we do not store the word itself. Instead, several
mathematical functions turn the word into positions on the checklist, and those
positions are switched on. Later, when we test `newspaper`, we calculate the
same positions again. If all those switches are on, the filter says "probably
yes". If any switch is off, the answer is definitely "no".

This gives Bloom filters two important properties:

1. **They never miss a word that was inserted.**
   If a word was added to the filter, the filter will report it as present.

2. **They can sometimes say yes by accident.**
   A word that was never inserted may still hit switches that were set by other
   words. This is called a false positive.

For OCR quality assessment, this trade-off is acceptable and useful. We want a
fast way to identify words that are probably valid language words versus words
that are suspicious. A Bloom filter may occasionally let a bad OCR token pass as
"known", but it will not incorrectly reject a valid word that we deliberately
inserted.

The false-positive probability is configurable in this repository with
`FP_PROB`, for example `0.00001` or `0.00005`. Lower values make accidental
matches rarer but increase the filter size.

---

## Problem: OCR QA Needs a Practical Vocabulary Test

OCR output from historical newspapers contains a mixture of:

- correctly recognized words,
- historical spelling variants,
- language-specific morphology,
- names and abbreviations,
- punctuation and OCR artifacts,
- split, merged, or corrupted tokens,
- systematic OCR confusions such as broken letters or wrongly recognized
  diacritics.

The OCR QA pipeline needs to classify tokens as broadly:

- **known**: likely valid, normal language material;
- **unknown**: suspicious, worth counting as potential OCR noise.

A plain full dictionary is not enough:

- Modern dictionaries miss historical forms.
- Historical dictionaries are incomplete.
- Wikipedia includes many real words but also names, markup artifacts, rare
  fragments, and noisy tokens.
- Very short strings are dangerous because many OCR errors are one or two
  characters long.
- Very long low-frequency words may still be legitimate compounds or names,
  especially in Germanic languages.

The approach therefore combines frequency data with curated control lists.

---

## High-Level Pipeline

The build process is:

```text
Wikipedia frequency data
    + curated real-word include lists
    + curated non-word exclude lists
    + normalization/tokenization rules
    + length-based adaptive frequency threshold
        |
        v
accepted vocabulary
        |
        v
Bloom filter + metadata JSON + build log
```

The repository builds one Bloom filter per language:

- German: `de`
- French: `fr`
- English: `en`
- Luxembourgish: `lb`

The main generated artifact is a `.bloom` file. Each Bloom filter is accompanied
by:

- a `.bloom.json` metadata file recording build parameters;
- a `.bloom.log` file recording what happened during the build.

This matters because small threshold or list changes can change OCR QA behavior.
The metadata lets us later answer: "Which exact rules produced this filter?"

---

## Why Wikipedia?

Wikipedia is used as a broad, multilingual, openly available source of word
frequency data.

For each language, Wikipedia-derived unigram frequency files provide entries of
the form:

```text
frequency    word    tokenized_form
```

In this repository these files live under `lex/{language}/`, for example:

- `lex/de/dewiki.unigram.freq.tsv.bz2`
- `lex/fr/frwiki.unigram.freq.tsv.bz2`
- `lex/en/enwiki.unigram.freq.tsv.bz2`
- `lex/lb/lbwiki.unigram.freq.tsv.bz2`

Wikipedia is not treated as a perfect dictionary. It is treated as a large
evidence source:

- A word seen often in Wikipedia is probably real.
- A word seen once may be real, but may also be noise, markup, a typo, or a rare
  proper name.
- The amount of frequency evidence needed should depend on word length.

This is where the frequency decay function enters.

---

## Core Idea: Frequency Thresholds Should Depend on Word Length

A fixed frequency threshold is too crude.

Suppose we require every Wikipedia word to appear at least 10 times before it is
accepted:

- That may be too permissive for short tokens such as `rn`, `l`, `ii`, or `0`.
- It may be too strict for long valid words, compounds, or historical terms that
  naturally occur only a few times.

The repository therefore uses an adaptive threshold:

```text
threshold(length) = max(min_frequency, base_frequency / length^exponent)
```

In code and configuration this is controlled by:

- `FREQ_THRESHOLD_MODE=adaptive`
- `ADAPTIVE_BASE_FREQ`
- `ADAPTIVE_EXPONENT`
- `MIN_FREQUENCY`
- `SINGLE_CHAR_MIN_FREQUENCY`

For words longer than one character, the threshold decays as word length grows.
Short words must be frequent to enter the Bloom filter. Long words can enter
with lower frequency.

Single-character words are handled specially because OCR produces many isolated
single-character artifacts. They use `SINGLE_CHAR_MIN_FREQUENCY` rather than the
normal decay formula.

---

## Intuition Behind the Decay Function

The frequency decay function encodes a practical linguistic observation:

> Short strings are common and ambiguous; long strings are rarer but carry more
> evidence that they are intentional words.

For example:

- A two-character token seen twice is weak evidence. It could easily be OCR
  noise.
- A fifteen-character token seen twice is stronger evidence. Random OCR noise is
  less likely to repeatedly produce the same long sequence.

The decay function therefore asks:

- **Short token?** Require many Wikipedia occurrences.
- **Medium token?** Require a moderate number.
- **Long token?** Allow low frequency, down to a floor.

The `min_frequency` floor prevents the threshold from falling below a minimum,
usually `2`. This means a word generally needs to be observed more than once
unless it is explicitly included by a curated real-word list.

---

## Example Threshold Table

With:

```text
base_frequency = 2500
exponent = 2.0
min_frequency = 2
```

the approximate thresholds are:

| Word length | Required frequency | Interpretation |
| ----------- | ------------------ | -------------- |
| 1 | special single-char rule | very strict |
| 2 | 625 | extremely strict |
| 3 | 277 | very strict |
| 4 | 156 | strict |
| 5 | 100 | strict |
| 6 | 69 | moderate |
| 7 | 51 | moderate |
| 8 | 39 | moderate |
| 9 | 30 | lower |
| 10 | 25 | lower |
| 15 | 11 | permissive |
| 20 | 6 | permissive |
| 30 | 2 | floor |

The exact values depend on the language configuration.

For Luxembourgish, where Wikipedia is much smaller, thresholds must be gentler.
A small Wikipedia corpus does not provide the same frequency evidence as German,
French, or English Wikipedia.

---

## Language-Specific Calibration

The filter is built separately for each language because the available Wikipedia
corpus size and language morphology differ.

Configuration files under `configs/` define language-specific parameters. The
current v2 configurations include:

| Language | Typical source | Base frequency | Exponent | Rationale |
| -------- | -------------- | -------------- | -------- | --------- |
| German (`de`) | large Wikipedia | around `2500.0` | `2.0` | aggressive enough for a large corpus, but allows compounds |
| French (`fr`) | large Wikipedia | around `4500.0` | `2.0` | stricter due to large corpus and many short function words |
| English (`en`) | largest Wikipedia | around `4000.0` to `5000.0` | `2.0` or steeper in some configs | strong filtering because data is abundant |
| Luxembourgish (`lb`) | small Wikipedia | around `500.0` | `1.5` or `2.0` depending on config | gentler filtering because valid words have fewer observations |

The exact committed configuration should be checked in the language-specific
`configs/config-ocrqa-wp_v2.0.0-*.mk` file when preparing final slides.

The important presentation point is not one magic number. The important point is
that the threshold is calibrated to the evidence available per language.

---

## What Gets Inserted Into the Bloom Filter?

The final Bloom filter contains tokens accepted from several sources.

There are three broad input categories:

1. Wikipedia frequency files: `*.freq.tsv` or `*.freq.tsv.bz2`
2. Real-word include lists: `*.rw.txt`
3. Non-word exclude lists: `*.nw.txt`

These sources intentionally have different semantics.

---

## Source Type 1: Wikipedia Frequency Files

Frequency files are the main vocabulary source.

For each word-frequency entry:

1. Read the frequency count.
2. Normalize and tokenize the word using the selected normalization version.
3. Compute the token length.
4. Compute the adaptive frequency threshold for that length.
5. Insert the token only if its frequency is high enough.
6. Track low-frequency excluded words for diagnostics.

In simplified pseudocode:

```text
for each (frequency, word) in wikipedia_frequency_file:
    tokens = normalize_and_tokenize(word)
    for token in tokens:
        threshold = threshold(length(token))
        if frequency >= threshold:
            accept token
        else:
            exclude token as low-frequency
```

This gives Wikipedia data an evidence-based role: it contributes vocabulary
only when the observed frequency is convincing for the token length.

---

## Source Type 2: Real-Word Lists (`*.rw.txt`)

Real-word lists are manual or semi-manual include lists.

They contain words that should be accepted even if the Wikipedia frequency data
does not justify them.

Examples include:

- historical spellings;
- domain-specific words;
- language-specific forms missing from Wikipedia;
- curated corrections from previous OCR QA runs;
- forms known to be valid but rare.

Files in this category include examples such as:

- `lex/de/old_spelling.rw.txt`
- `lex/de/modern_spelling.rw.txt`
- `lex/de/realwords.rw.txt`
- `lex/fr/old_spelling.rw.txt`
- `lex/fr/modern_spelling.rw.txt`
- `lex/fr/morph.rw.txt`
- `lex/fr/single_char.rw.txt`
- `lex/en/modern_spelling.rw.txt`
- `lex/en/old_spelling.rw.txt`
- `lex/lb/modern_spelling.rw.txt`
- `lex/lb/old_spelling.rw.txt`

Important behavior:

- Each line is treated as one curated entry.
- It is normalized, but not split into multiple subtokens in the same way as
  Wikipedia frequency entries.
- Lines beginning with comment markers can document decisions.

This distinction gives curators control. If a curator wants to include an
apostrophe form as a single accepted word, it can be placed on one line. If the
parts should be handled separately, they can be listed separately.

Real-word lists are the main mechanism for increasing recall: they prevent
valid words from being marked unknown just because Wikipedia missed them or
because the word is rare.

---

## Source Type 3: Non-Word Lists (`*.nw.txt`)

Non-word lists are manual or semi-manual exclude lists.

They contain tokens that should not be accepted, even if they appear in
Wikipedia data or arise during processing.

Examples include:

- common OCR artifacts;
- repeated garbage patterns;
- known false friends that look word-like;
- real-word OCR errors;
- systematic confusions observed in production.

Files in this category include examples such as:

- `lex/de/ocr_errors.nw.txt`
- `lex/de/realword_ocr_errors.nw.txt`
- `lex/fr/ocr_errors.nw.txt`
- `lex/fr/realword_ocr_errors.nw.txt`
- `lex/en/ocr_errors.nw.txt`
- `lex/lb/ocr_errors.nw.txt`
- `lex/lb/realword_ocr_errors.nw.txt`

Non-word lists are processed first so they can block unwanted entries. This is
important because some bad OCR tokens may occur frequently enough to pass a
frequency threshold. Frequency alone is not always enough to distinguish a
valid word from a systematic OCR artifact.

Non-word lists are the main mechanism for increasing precision: they prevent
known bad tokens from being treated as valid vocabulary.

---

## Why Have Both `ocr_errors.nw.txt` and `realword_ocr_errors.nw.txt`?

The repository distinguishes two types of non-word intervention.

`ocr_errors.nw.txt` is for obvious OCR garbage and invalid tokens. These are
strings that should be excluded because they are not meaningful words.

`realword_ocr_errors.nw.txt` is for cases where a token may look like a real
word or may be a real word in another context, but in this OCR QA setting it is
known to be a systematic error pattern.

This matters because OCR QA is not only about language correctness in the
abstract. It is about whether a token is useful evidence of OCR quality for a
specific newspaper-processing workflow.

---

## Normalization: Making Comparison Fair

Before tokens are inserted or checked, they are normalized. The current v2
approach isolates OCR artifacts more carefully than the legacy v1 behavior.

The goal is to avoid comparing raw OCR strings directly when superficial
differences should not matter, while still preserving meaningful distinctions.

Normalization handles issues such as:

- Unicode normalization;
- apostrophe and hyphen variants;
- digit normalization;
- punctuation and OCR artifact handling;
- language-specific tokenization behavior.

The selected normalization version is stored in the Bloom filter metadata. This
is essential because a Bloom filter built with one normalization scheme should
be queried with the same normalization scheme.

---

## How the Lists Modify Behavior

The adaptive Wikipedia threshold gives the default behavior:

```text
Accept words when Wikipedia frequency is high enough for their length.
```

The curated lists then override or shape that behavior:

| List type | Effect | Why it exists |
| --------- | ------ | ------------- |
| `*.freq.tsv(.bz2)` | evidence-based inclusion | broad vocabulary from Wikipedia |
| `*.rw.txt` | force include | keep rare but valid words |
| `*.nw.txt` | force exclude | remove OCR artifacts and known bad tokens |
| `unclear_words.txt` | triage holding area | track words needing human decision |

The result is not a pure dictionary and not a pure statistical model. It is a
controlled lexicon:

- Wikipedia supplies scale.
- Frequency thresholds supply statistical discipline.
- Real-word lists supply domain recall.
- Non-word lists supply OCR-specific precision.
- Triage files support iterative improvement.

---

## Triage Loop: Improving the Filter Over Time

The Bloom filter is not built once and forgotten. It improves through an
iteration loop:

```text
Run OCR QA on data
    |
    v
Inspect frequent unknown words
    |
    v
Classify them manually or semi-manually
    |
    v
Move valid forms to *.rw.txt
Move invalid forms to *.nw.txt
Keep uncertain forms in unclear_words.txt
    |
    v
Rebuild Bloom filter
```

This loop is important because historical newspaper OCR produces errors that
are difficult to anticipate from Wikipedia alone.

The most useful candidates for curation are usually high-frequency unknowns:

- If they are valid, adding them improves coverage significantly.
- If they are invalid, adding them to non-word lists helps identify OCR noise
  more consistently.

---

## Precision and Recall Trade-Off

This approach balances two competing goals:

1. **Recall of valid words**
   Avoid marking legitimate words as unknown.

2. **Precision of unknown detection**
   Avoid accepting OCR garbage as known.

The threshold parameters and curated lists move the system along this trade-off.

More aggressive filtering:

- higher base frequency;
- steeper exponent;
- stricter non-word lists;
- fewer manual real-word inclusions.

Effects:

- more unknowns;
- better detection of OCR noise;
- higher risk of rejecting rare valid words.

More permissive filtering:

- lower base frequency;
- gentler exponent;
- more real-word inclusions.

Effects:

- fewer unknowns;
- better coverage of rare words;
- higher risk of allowing OCR artifacts through.

The right point depends on the downstream use case. For quality assessment, a
slightly conservative vocabulary is often useful because unknown rates should
remain sensitive to OCR degradation.

---

## Why Store Metadata?

Each Bloom filter should be reproducible.

The metadata JSON records information such as:

- filter version;
- Git version;
- normalization version;
- input files;
- false-positive probability;
- adaptive threshold mode;
- base frequency;
- exponent;
- minimum frequency;
- estimated and actual word counts.

This makes the Bloom filter auditable. Without metadata, two `.bloom` files with
the same name could behave differently without an easy explanation.

For a presentation, this is worth emphasizing:

> The Bloom filter is not just a binary artifact. It is a versioned, documented
> model of what the project considers "known vocabulary" at a given point.

---

## Example Build Concept

A typical language build combines configuration and a language target:

```bash
CFG=configs/config-ocrqa-wp_v2.0.0-de.mk
make CONFIG_LOCAL_MAKE=$CFG de-bloom
```

The build output path includes relevant parameters, for example:

```text
build.d/fp_prob_{FP_PROB}_base_{ADAPTIVE_BASE_FREQ}/ocrqa-wp_v{VERSION}-{lang}.bloom
```

This prevents different experimental configurations from overwriting each
other.

---

## Suggested Presentation Structure

### Slide 1: Title

Wikipedia-Based Bloom Filters for OCR Quality Assessment

Key message:

> We use Wikipedia as large-scale vocabulary evidence, then adapt it for
> historical OCR with frequency decay and curated control lists.

### Slide 2: The OCR QA Problem

Show examples of OCR tokens:

- valid word;
- historical spelling;
- rare compound;
- OCR artifact;
- systematic OCR error.

Explain that the pipeline needs fast known/unknown classification at scale.

### Slide 3: Bloom Filters in Plain Language

Use the checklist metaphor:

- compact memory structure;
- answers "probably present" or "definitely absent";
- no false negatives for inserted words;
- small configurable false-positive rate.

### Slide 4: Why Wikipedia?

Explain:

- multilingual;
- broad coverage;
- frequency evidence;
- not perfect, therefore filtered and curated.

### Slide 5: Why Frequency Alone Is Not Enough

Contrast:

- short tokens need strong evidence;
- long tokens can be valid even when rare.

Introduce the adaptive threshold.

### Slide 6: Frequency Decay Function

Show:

```text
threshold(length) = max(min_frequency, base_frequency / length^exponent)
```

Explain each parameter:

- `base_frequency`: overall strictness;
- `exponent`: how quickly strictness decays with length;
- `min_frequency`: lower floor;
- special single-character threshold.

### Slide 7: Threshold Table

Show a table for one language, for example German with base `2500` and exponent
`2.0`.

Point out:

- two-letter tokens must be frequent;
- long tokens can enter with low frequency;
- this encodes practical OCR risk.

### Slide 8: Language Calibration

Show that German, French, English, and Luxembourgish differ.

Main point:

> A large Wikipedia supports aggressive thresholds; a small Wikipedia needs
> gentler thresholds.

### Slide 9: Curated Lists

Show the three source categories:

- `*.freq.tsv.bz2`: Wikipedia evidence;
- `*.rw.txt`: force include;
- `*.nw.txt`: force exclude.

Explain that the final filter is controlled, not blindly generated.

### Slide 10: Real-Word Lists

Explain:

- historical spellings;
- morphology;
- rare valid words;
- manually curated corrections.

Main point:

> Real-word lists protect valid language from being treated as OCR noise.

### Slide 11: Non-Word Lists

Explain:

- OCR artifacts;
- systematic false positives;
- real-word-like OCR errors.

Main point:

> Non-word lists stop frequent OCR errors from becoming accepted vocabulary.

### Slide 12: Iterative Triage Loop

Show:

```text
unknown words -> human decision -> rw/nw/unclear -> rebuild
```

Explain that the filter improves with production feedback.

### Slide 13: Reproducibility

Show:

- `.bloom`
- `.bloom.json`
- `.bloom.log`

Main point:

> The filter is a versioned artifact with documented assumptions.

### Slide 14: Final Takeaway

Summarize:

- Bloom filters make lookup fast and compact.
- Wikipedia provides scalable vocabulary evidence.
- Adaptive frequency decay handles word-length risk.
- Curated lists adapt the generic source to historical OCR.
- Metadata and versioning make the result reproducible.

---

## One-Minute Summary

We build compact dictionaries for OCR quality assessment by starting from
Wikipedia word frequencies. A word is accepted only if it occurs often enough,
but "often enough" depends on word length: short tokens need high frequency
because OCR often creates short garbage strings, while long tokens can be
accepted with lower frequency because repeated long strings are stronger
evidence of real words. We then modify this statistical baseline with curated
lists: real-word lists force in rare but valid words, and non-word lists force
out known OCR artifacts and systematic errors. The accepted vocabulary is stored
as a Bloom filter, which gives very fast and memory-efficient "known or unknown"
checks at scale, with a small configurable false-positive rate.

---

## Key Terms for the Audience

- **OCR**: Optical Character Recognition, the process of converting scanned page
  images into text.
- **Token**: A unit checked by the system, usually a word-like string after
  normalization.
- **Known word**: A token accepted by the Bloom filter.
- **Unknown word**: A token not accepted by the Bloom filter, therefore
  suspicious for OCR QA.
- **Bloom filter**: A compact probabilistic data structure for membership
  checks.
- **False positive**: A token that was not inserted but is reported as present
  by the Bloom filter.
- **Adaptive threshold**: A frequency threshold that changes with word length.
- **Real-word list (`*.rw.txt`)**: Curated include list.
- **Non-word list (`*.nw.txt`)**: Curated exclude list.
- **Triage**: Human or semi-automated review of uncertain words.

