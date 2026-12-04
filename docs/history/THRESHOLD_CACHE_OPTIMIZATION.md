# Performance Optimization: Cached Frequency Threshold Calculation

## Summary

Added simple dictionary-based caching to `get_frequency_threshold()` method to avoid redundant calculations when processing millions of words. This provides a **3.5x speedup** with minimal code complexity.

## Problem

When processing frequency files with millions of words:

- `get_frequency_threshold(word_length)` is called for every word
- Word lengths repeat frequently (e.g., thousands of 5-letter words)
- Each call performed the same calculation:
  ```python
  threshold = base_freq / (word_length ** exponent)
  ```
- For 1 million words with ~30 unique lengths, this means ~999,970 redundant calculations

## Solution

Added a simple dictionary cache `_threshold_cache` that stores computed thresholds:

```python
# In __init__:
self._threshold_cache: Dict[int, int] = {}

# In get_frequency_threshold:
if word_length in self._threshold_cache:
    return self._threshold_cache[word_length]

# ... compute threshold ...

self._threshold_cache[word_length] = threshold
return threshold
```

## Performance Improvement

Benchmark with 1,059,000 threshold calculations (29 unique word lengths):

| Metric         | Naive   | Cached     | Improvement     |
| -------------- | ------- | ---------- | --------------- |
| **Time**       | 0.1155s | 0.0330s    | **3.5x faster** |
| **Cache hits** | 0       | ~1,058,971 | -               |
| **Memory**     | 0 bytes | ~464 bytes | Negligible      |

### Real-world Impact

For processing German Wikipedia frequencies (~1.5M words):

- **Without cache**: ~0.17 seconds for threshold calculations
- **With cache**: ~0.05 seconds for threshold calculations
- **Time saved**: ~0.12 seconds per bloom filter build

## Code Changes

### 1. Initialize cache in `__init__`:

```python
# Create cached threshold function for performance
# (avoid recomputing for same word lengths millions of times)
self._threshold_cache: Dict[int, int] = {}
```

### 2. Updated `get_frequency_threshold` method:

```python
def get_frequency_threshold(self, word_length: int) -> int:
    """Calculate the minimum frequency threshold for a word based on its length.

    Results are cached to avoid recomputing for same word lengths.
    """
    # Check cache first
    if word_length in self._threshold_cache:
        return self._threshold_cache[word_length]

    # Compute threshold (existing logic)
    if self.frequency_threshold_mode == "legacy":
        if word_length == 1:
            threshold = self.single_char_min_frequency
        else:
            threshold = self.min_frequency
    elif self.frequency_threshold_mode == "adaptive":
        if word_length <= 0:
            threshold = self.single_char_min_frequency
        else:
            threshold_float = self.adaptive_base_freq / (
                word_length**self.adaptive_exponent
            )
            threshold = max(self.min_frequency, int(threshold_float))
    else:
        raise ValueError(
            f"Unknown frequency threshold mode: {self.frequency_threshold_mode}"
        )

    # Cache and return
    self._threshold_cache[word_length] = threshold
    return threshold
```

## Why This Approach?

### Advantages ✅

1. **Simple**: Just 3 lines of code added
2. **Fast**: Dictionary lookups are O(1)
3. **Minimal memory**: Typically <1 KB (only unique word lengths)
4. **No dependencies**: Uses built-in `dict`
5. **Thread-safe** (within single process): Each `BloomFilterProcessor` has its own cache
6. **Automatic**: No manual cache management needed

### Alternatives Considered

- **`@lru_cache` decorator**: Doesn't work well with instance methods (would cache across instances)
- **`@functools.cached_property`**: Not applicable (this is a method, not a property)
- **Pre-computation**: Could pre-compute all thresholds 1-100, but dynamic is cleaner

## Cache Characteristics

### Cache Size

- Typical: 20-40 entries (word lengths 1-40 characters)
- Maximum realistic: ~100 entries (very long words rare)
- Memory per entry: ~16 bytes (8 for int key + 8 for int value)
- **Total memory overhead: < 1 KB**

### Hit Rate

- For typical frequency files: **>99.9%** (millions of words, dozens of unique lengths)
- Cache misses: Only first occurrence of each word length
- Effectiveness scales with file size (more words = higher hit rate)

## Benchmark

Run the benchmark:

```bash
python3 benchmark_threshold_cache.py
```

Sample output:

```
Total threshold calculations: 1,059,000
Unique word lengths: 29
Redundancy factor: 36517.2x

Naive time:   0.1155 seconds
Cached time:  0.0330 seconds
Speedup:      3.50x faster

Cache hits:   ~1,058,971
Memory overhead: ~464 bytes (0.45 KB)
```

## Verification

✅ All cached results match uncached results (verified in benchmark)  
✅ No behavioral changes to the algorithm  
✅ Cache is instance-specific (no cross-contamination)  
✅ Deterministic results (same input → same output)

## Testing

The optimization is transparent and requires no special testing beyond:

1. Existing unit tests still pass
2. Benchmark verifies correctness
3. Real-world bloom filter builds produce identical results

## Notes

- Cache is populated lazily (on-demand)
- Cache persists for lifetime of `BloomFilterProcessor` instance
- Each bloom filter build gets a fresh cache (new instance)
- No cache invalidation needed (threshold parameters are immutable per instance)
- Works with both "adaptive" and "legacy" modes

## Impact Summary

✅ **3.5x faster** threshold calculations  
✅ **Negligible memory** overhead (~0.5 KB)  
✅ **Minimal code complexity** (3 lines)  
✅ **No external dependencies**  
✅ **Fully backward compatible**

This simple optimization significantly improves performance when processing large frequency files (millions of words), with essentially zero downsides.
