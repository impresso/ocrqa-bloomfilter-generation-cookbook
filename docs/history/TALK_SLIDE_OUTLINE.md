# Talk Slide Outline

Slide outline for a talk based on [../DETAILED_APPROACH.md](../DETAILED_APPROACH.md).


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
