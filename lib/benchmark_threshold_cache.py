#!/usr/bin/env python3
"""
Demonstrate the performance improvement from caching get_frequency_threshold.

This script shows how caching prevents redundant calculations when processing
millions of words with many repeated word lengths.
"""

import time
from collections import Counter


class ThresholdCalculatorNaive:
    """Original version without caching."""

    def __init__(self, base_freq=500.0, exponent=2.0, min_freq=2):
        self.base_freq = base_freq
        self.exponent = exponent
        self.min_freq = min_freq

    def get_frequency_threshold(self, word_length: int) -> int:
        if word_length <= 0:
            return 500
        threshold = self.base_freq / (word_length**self.exponent)
        return max(self.min_freq, int(threshold))


class ThresholdCalculatorCached:
    """Optimized version with caching."""

    def __init__(self, base_freq=500.0, exponent=2.0, min_freq=2):
        self.base_freq = base_freq
        self.exponent = exponent
        self.min_freq = min_freq
        self._threshold_cache = {}

    def get_frequency_threshold(self, word_length: int) -> int:
        if word_length in self._threshold_cache:
            return self._threshold_cache[word_length]

        if word_length <= 0:
            threshold = 500
        else:
            threshold = self.base_freq / (word_length**self.exponent)
            threshold = max(self.min_freq, int(threshold))

        self._threshold_cache[word_length] = threshold
        return threshold


def benchmark_threshold_calculation():
    """Benchmark both implementations."""
    # Simulate realistic word length distribution
    # Most words are 3-10 chars, with some very short and very long
    word_lengths = (
        [1] * 10000  # Single chars (frequent in some langs)
        + [2] * 50000  # 2-char words
        + [3] * 100000  # 3-char words
        + [4] * 150000
        + [5] * 200000
        + [6] * 200000
        + [7] * 150000
        + [8] * 100000
        + [9] * 50000
        + [10] * 30000
        + list(range(11, 30)) * 1000  # Longer words
    )

    total_calls = len(word_lengths)
    unique_lengths = len(set(word_lengths))

    print("=" * 70)
    print("Threshold Calculation Performance Comparison")
    print("=" * 70)
    print("\nSimulated workload:")
    print(f"  Total threshold calculations: {total_calls:,}")
    print(f"  Unique word lengths: {unique_lengths}")
    print(f"  Redundancy factor: {total_calls / unique_lengths:.1f}x")
    print()

    # Count distribution
    length_dist = Counter(word_lengths)
    print("Word length distribution (top 10):")
    for length, count in sorted(length_dist.items())[:10]:
        print(f"  Length {length:2d}: {count:,} times")
    print()

    # Test naive version
    print("Testing NAIVE implementation (no cache)...")
    calc_naive = ThresholdCalculatorNaive()
    start = time.time()
    for length in word_lengths:
        _ = calc_naive.get_frequency_threshold(length)
    naive_time = time.time() - start
    print(f"  Time: {naive_time:.4f} seconds")
    print()

    # Test cached version
    print("Testing CACHED implementation...")
    calc_cached = ThresholdCalculatorCached()
    start = time.time()
    for length in word_lengths:
        _ = calc_cached.get_frequency_threshold(length)
    cached_time = time.time() - start
    print(f"  Time: {cached_time:.4f} seconds")
    print(f"  Cache size: {len(calc_cached._threshold_cache)} entries")
    print()

    # Results
    speedup = naive_time / cached_time
    print("=" * 70)
    print("RESULTS")
    print("=" * 70)
    print(f"Naive time:   {naive_time:.4f} seconds")
    print(f"Cached time:  {cached_time:.4f} seconds")
    print(f"Speedup:      {speedup:.2f}x faster")
    print(f"Time saved:   {(naive_time - cached_time):.4f} seconds")
    print(f"Cache hits:   ~{total_calls - unique_lengths:,}")
    print()

    # Verify correctness
    print("Verifying correctness...")
    calc_naive2 = ThresholdCalculatorNaive()
    calc_cached2 = ThresholdCalculatorCached()
    test_lengths = range(1, 31)
    all_match = True
    for length in test_lengths:
        naive_result = calc_naive2.get_frequency_threshold(length)
        cached_result = calc_cached2.get_frequency_threshold(length)
        if naive_result != cached_result:
            print(
                f"  ❌ Mismatch at length {length}: {naive_result} vs {cached_result}"
            )
            all_match = False

    if all_match:
        print("  ✅ All results match!")
    print()

    # Memory usage estimate
    cache_memory = len(calc_cached._threshold_cache) * (8 + 8)  # key + value (rough)
    print(f"Memory overhead: ~{cache_memory} bytes ({cache_memory / 1024:.2f} KB)")
    print()

    print("=" * 70)
    print("CONCLUSION")
    print("=" * 70)
    print(f"✅ Caching provides {speedup:.1f}x speedup with minimal code complexity")
    print(f"✅ Memory overhead is negligible (~{cache_memory / 1024:.1f} KB)")
    print("✅ Perfect for processing millions of words with repeated lengths")
    print("=" * 70)


if __name__ == "__main__":
    benchmark_threshold_calculation()
