# Adaptive Frequency Threshold

## Overview

The Bloom filter generation script uses an **adaptive frequency threshold** that adjusts the minimum frequency requirement based on word length. This is linguistically motivated and addresses OCR quality assurance needs more effectively than a fixed threshold.

## Linguistic Motivation

### Zipf's Law and Word Length

Research in corpus linguistics has established several key relationships:

1. **Shorter words are more frequent**: Function words like "a", "the", "of", "I" are among the most common in any language
2. **Longer words are less frequent**: Technical terms and compound words appear less often
3. **OCR errors favor short strings**: Random character combinations are more likely to form short sequences than long ones

### The Problem with Fixed Thresholds

Legacy mode uses one threshold for single characters
(`--single-char-min-frequency`, default 500) and one for all longer words
(`--min-frequency`, default 2). This creates a sharp discontinuity and does not
reflect the gradual relationship between word length and expected frequency.

## Adaptive Threshold Function

### Mathematical Model

The adaptive mode uses a **power-law decay**, truncated to an integer:

```
threshold(length) = max(min_freq, int(base_freq / length^exponent))
```

A word from a frequency list enters the filter only if its frequency reaches
the threshold for its length. Words from `*.rw.txt` files are always included.

### Parameters

| Parameter   | CLI option             | CLI default | Values in the v2.0.0 configs                  |
| ----------- | ---------------------- | ----------- | --------------------------------------------- |
| `base_freq` | `--adaptive-base-freq` | 500.0       | de, fr: 2500.0; en: 4000.0; lb: 500.0         |
| `exponent`  | `--adaptive-exponent`  | 2.0         | de, fr, lb: 2.0; en: 2.72                     |
| `min_freq`  | `--min-frequency`      | 2           | 2                                             |

`base_freq` sets the threshold for single characters, `exponent` how fast it
falls with length, and `min_freq` the floor for long words. The larger the
Wikipedia, the higher `base_freq` can be: Luxembourgish uses 500 because its
Wikipedia is small.

### Example Thresholds

| Word length | base 500, exp 2 | base 2500, exp 2 | base 4000, exp 2.72 |
| ----------- | -------------- | --------------- | ---------------- |
| 1           | 500            | 2500            | 4000             |
| 2           | 125            | 625             | 607              |
| 3           | 55             | 277             | 201              |
| 4           | 31             | 156             | 92               |
| 5           | 20             | 100             | 50               |
| 7           | 10             | 51              | 20               |
| 10          | 5              | 25              | 7                |
| 15          | 2              | 11              | 2                |
| 20          | 2              | 6               | 2                |
| 30          | 2              | 2               | 2                |

The values for any parameters are printed by `adaptive_threshold_quickref.py`
(see [Testing](#testing)).

### Choice of Exponent

- **exp = 1.0**: linear decay; high thresholds remain for 3–5 character words
- **exp = 1.5**: moderate decay
- **exp = 2.0**: quadratic decay, used for de, fr and lb
- **exp > 2.5**: very steep; the floor is reached at about 10 characters

Short strings are where OCR noise and real words collide, so they get the high
thresholds; long strings are rarely produced by chance, so a low floor keeps
rare long words in the filter.

## Usage

### Command Line

```bash
# Adaptive mode with the CLI defaults (base 500, exponent 2.0)
python lib/ocrqa_create_bloom_filter.py \
    -o lexicon.bloom \
    input.freq.tsv words.rw.txt

# Parameters of the German and French v2.0.0 filters
python lib/ocrqa_create_bloom_filter.py \
    -o lexicon.bloom \
    --adaptive-base-freq 2500 --adaptive-exponent 2.0 --min-frequency 2 \
    input.freq.tsv words.rw.txt

# Legacy mode
python lib/ocrqa_create_bloom_filter.py \
    -o lexicon.bloom \
    --frequency-threshold-mode legacy \
    --single-char-min-frequency 500 --min-frequency 2 \
    input.freq.tsv words.rw.txt
```

With `make`, set the per-language variables (`de_ADAPTIVE_BASE_FREQ` etc.); see
[MAKEFILE_GUIDE.md](MAKEFILE_GUIDE.md).

### Options

| Option                        | Default    | Description                              |
| ----------------------------- | ---------- | ---------------------------------------- |
| `--frequency-threshold-mode`  | `adaptive` | `adaptive` or `legacy`                   |
| `--adaptive-base-freq`        | `500.0`    | Base frequency of the power law          |
| `--adaptive-exponent`         | `2.0`      | Exponent of the power law                |
| `--min-frequency`             | `2`        | Floor threshold                          |
| `--single-char-min-frequency` | `500`      | Legacy mode: single-character threshold  |

## Tuning

| Observation                                              | Change                                    |
| -------------------------------------------------------- | ----------------------------------------- |
| Too many short OCR errors are accepted as known words    | Increase `base_freq` or decrease `exponent` |
| Rare but valid short words are reported as unknown       | Decrease `base_freq`, or add them to `*.rw.txt` |
| Rare valid long words (compounds) are reported as unknown | Keep `min_freq` low; add them to `*.rw.txt` |
| Small frequency source (small Wikipedia)                 | Lower `base_freq` (lb: 500)               |

Check the effect of a change with the statistics in the `.bloom.json` file and
with `lib/check_words_bloom.py` on a sample text (see
[RELEASE_PROCESS.md](../RELEASE_PROCESS.md)). Curated word lists usually fix
individual words better than threshold changes.

**Example:** a 3-character word that appears 100 times in Wikipedia is in the
filter with the CLI defaults (threshold 55) but not with base 2500
(threshold 277).

## Implementation Details

### Code Location

The adaptive threshold is implemented in:

- `lib/ocrqa_create_bloom_filter.py`
- Method: `BloomFilterProcessor.get_frequency_threshold(word_length)`

### Processing Flow

1. Read frequency file: `<count>\t<word>`
2. Extract word and frequency
3. **Call `get_frequency_threshold(len(word))`**
4. Compare frequency to threshold
5. If frequency < threshold: add word parts to exclusion set
6. If frequency ≥ threshold: add word to Bloom filter

### Logging

The script logs the selected mode and parameters:

The log and the `.bloom.json` file record the mode and parameters; the log
also lists the threshold for each word length that occurs.

## Testing

The script `adaptive_threshold_quickref.py` prints the threshold for each word
length:

```bash
python3 adaptive_threshold_quickref.py -b 2500 -e 2.0 -m 2 -l 20
```

## References

- **Zipf, G. K.** (1949). _Human Behavior and the Principle of Least Effort_
- **Piantadosi, S. T., Tily, H., & Gibson, E.** (2011). "Word lengths are optimized for efficient communication." _PNAS_, 108(9), 3526-3529.
- **Kanungo, T., et al.** (2007). "A statistical, nonparametric methodology for document degradation model validation." _IEEE TPAMI_, 22(11), 1209-1223.

## Version History

- **October 2025**: adaptive mode introduced (base 100, exponent 1.5, min 5), then
  made more aggressive (base 500, exponent 2.0, min 2)
- **November 2025**: per-language values in the config files

Details are in [history/](history/).
