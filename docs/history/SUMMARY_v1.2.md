# Summary: Aggressive Adaptive Thresholds (v1.2)

## 🎯 Final Defaults

```python
base_freq = 500.0           # 5x more aggressive than v1.1
exponent = 2.0              # Quadratic decay (was 1.5)
min_freq = 2                # Lower floor for long words (was 5)
```

## 📊 Threshold Examples

| Word Length | Threshold | Example German Words              |
| ----------- | --------- | --------------------------------- |
| 1 char      | **500**   | (single chars)                    |
| 2 chars     | **125**   | in, im, zu, an, am, es, er        |
| 3 chars     | **55**    | die, und, den, des, mit, das, war |
| 4 chars     | **31**    | eine, sich, nach, auch            |
| 5 chars     | **20**    | wurde, einer, durch, einem        |
| 6 chars     | **13**    | können, sollte, worden            |
| 7 chars     | **10**    | während, zwischen                 |
| 10 chars    | **5**     | bezeichnet                        |
| 15+ chars   | **2**     | (technical terms)                 |

## ✅ Validation

**Tested against top 37 German Wikipedia words:**

- ✅ **100% pass** the new thresholds
- ✅ Lowest frequency word: "einem" (1.8M occurrences) needs threshold 20 → **92x margin**
- ✅ All common 2-char words (in, im, zu, es, er) appear 2-17M times vs threshold 125

## 🔄 Evolution History

| Version | base_freq | exponent | min_freq | Use Case                       |
| ------- | --------- | -------- | -------- | ------------------------------ |
| v1.0    | 20        | 1.5      | 2        | Small corpora (<10M tokens)    |
| v1.1    | 100       | 1.5      | 5        | Initial Wikipedia-scale        |
| v1.2    | **500**   | **2.0**  | **2**    | **Real Wikipedia data-driven** |

## 🎓 Key Insights from Real Data

German Wikipedia analysis revealed:

1. Even 2-char words appear **millions** of times (not hundreds)
2. 3-char function words appear **3-23 million** times
3. Rare legitimate words still exceed thresholds by huge margins
4. Previous thresholds were **10-50x too low** for this corpus size

## 💡 Why These Numbers?

### base_freq = 500

- Single characters in Wikipedia appear **millions** of times
- OCR noise/artifacts typically appear <100 times
- 500 creates safe margin while being practical

### exponent = 2.0 (Quadratic)

- Creates **smooth but aggressive** decay curve
- 2-char: 500/4 = 125
- 3-char: 500/9 = 55
- 4-char: 500/16 = 31
- Mathematically elegant and empirically sound

### min_freq = 2 (Lower Floor)

- Long words (15+ chars) unlikely to be OCR errors
- Allows rare technical terms with just 2 occurrences
- Better for compound-heavy languages (German, Dutch, Finnish)
- Creates asymmetry: aggressive filtering → permissive for long words

## 📈 Impact

**Compared to v1.1 (base_freq=100, exp=1.5):**

- 2-char words: **3.6x stricter** (35→125)
- 3-char words: **2.9x stricter** (19→55)
- 5-char words: **2.5x stricter** (8→20)
- 12+ char words: **More permissive** (5→3→2)

**Expected results:**

- 60-80% fewer short-word entries
- Dramatically reduced OCR noise
- Smaller, faster Bloom filters
- Better quality assessment precision

## 🚀 Quick Start

**Default (recommended for Wikipedia-scale):**

```bash
python ocrqa_create_bloom_filter.py -o lexicon.bloom input.freq.tsv words.rw.txt
```

**For smaller corpora (10-50M tokens):**

```bash
python ocrqa_create_bloom_filter.py -o lexicon.bloom \
    --adaptive-base-freq 200 --adaptive-exponent 1.5 --min-frequency 2 \
    input.freq.tsv words.rw.txt
```

**For very noisy/poor OCR:**

```bash
python ocrqa_create_bloom_filter.py -o lexicon.bloom \
    --adaptive-base-freq 1000 --adaptive-exponent 2.2 --min-frequency 2 \
    input.freq.tsv words.rw.txt
```

## 📝 Documentation

- [AGGRESSIVE_THRESHOLDS_UPDATE.md](AGGRESSIVE_THRESHOLDS_UPDATE.md) - Full rationale
- [ADAPTIVE_FREQUENCY_THRESHOLD.md](../ADAPTIVE_FREQUENCY_THRESHOLD.md) - Complete guide
- [test_new_aggressive_thresholds.py](test_new_aggressive_thresholds.py) - Validation script

## 🎯 Conclusion

These **data-driven** thresholds are optimized for:

- ✅ Historical newspaper archives (Impresso project)
- ✅ Wikipedia-scale corpora (100M+ tokens)
- ✅ Aggressive OCR noise filtering
- ✅ Real-world German Wikipedia frequency distributions

The update ensures legitimate words pass easily while OCR artifacts are filtered ruthlessly.
