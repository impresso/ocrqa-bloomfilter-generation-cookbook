#!/usr/bin/env python3
"""
Test the new aggressive thresholds against real German Wikipedia frequencies.
"""


def get_threshold(length, base_freq=500.0, exponent=2.0, min_freq=2):
    """Calculate adaptive threshold."""
    if length <= 0:
        return int(base_freq)
    threshold = base_freq / (length**exponent)
    return max(min_freq, int(threshold))


# Real German Wikipedia top frequencies
german_wiki = [
    (22531117, "die", 3),
    (20564631, "und", 3),
    (18062307, "0000", 4),
    (16681979, "in", 2),
    (10513132, "von", 3),
    (8519675, "im", 2),
    (8342690, "den", 3),
    (7246207, "des", 3),
    (7021125, "mit", 3),
    (6887733, "das", 3),
    (6743420, "er", 2),
    (5624600, "wurde", 5),
    (5506110, "dem", 3),
    (5433799, "als", 3),
    (4962896, "ist", 3),
    (4940527, "zu", 2),
    (4795474, "auf", 3),
    (4735845, "ein", 3),
    (4629223, "für", 3),
    (4566872, "eine", 4),
    (4161008, "sich", 4),
    (4013375, "an", 2),
    (3861651, "war", 3),
    (3756296, "00", 2),
    (3686069, "nach", 4),
    (3313662, "am", 2),
    (3267267, "00.", 3),
    (3173840, "auch", 4),
    (3075739, "sie", 3),
    (3058019, "aus", 3),
    (3021803, "bei", 3),
    (2955834, "bis", 3),
    (2417060, "zum", 3),
    (2339147, "es", 2),
    (2336062, "einer", 5),
    (2130554, "durch", 5),
    (1837096, "einem", 5),
]

print("=" * 80)
print("TESTING AGGRESSIVE THRESHOLDS (base_freq=500, exponent=2.0, min_freq=2)")
print("Against Real German Wikipedia Frequencies")
print("=" * 80)
print()

print("Threshold Table:")
print("-" * 80)
print(f"{'Length':<10} {'Threshold':<15} {'Sample Words':<30}")
print("-" * 80)
for length in range(1, 21):
    threshold = get_threshold(length)
    # Find sample words from data
    samples = [word for freq, word, wlen in german_wiki if wlen == length][:3]
    sample_str = ", ".join(samples) if samples else "-"
    print(f"{length:<10} {threshold:<15} {sample_str:<30}")
print("-" * 80)
print()

print("=" * 80)
print("TESTING AGAINST REAL DATA")
print("=" * 80)
print()
print(f"{'Freq':<12} {'Word':<12} {'Len':<6} {'Threshold':<12} {'Status':<10}")
print("-" * 80)

included = 0
excluded = 0

for freq, word, length in german_wiki:
    threshold = get_threshold(length)
    status = "✓ INCLUDE" if freq >= threshold else "✗ EXCLUDE"
    if freq >= threshold:
        included += 1
    else:
        excluded += 1

    print(f"{freq:<12,} {word:<12} {length:<6} {threshold:<12} {status:<10}")

print("-" * 80)
print(f"\nSummary of top 37 German Wikipedia words:")
print(f"  Included: {included} ({included/len(german_wiki)*100:.1f}%)")
print(f"  Excluded: {excluded} ({excluded/len(german_wiki)*100:.1f}%)")
print()

# Test what frequencies would be needed for different word lengths
print("=" * 80)
print("MINIMUM FREQUENCIES NEEDED TO BE INCLUDED")
print("=" * 80)
print()
print("How many times must a word appear to be included in the Bloom filter?")
print()
print(f"{'Word Length':<15} {'Min Frequency':<20} {'Example':<30}")
print("-" * 80)
for length in [1, 2, 3, 4, 5, 6, 7, 8, 10, 12, 15, 20]:
    threshold = get_threshold(length)
    examples = {
        1: "single chars (a, I)",
        2: "in, im, zu, an, am",
        3: "die, und, den, mit",
        4: "eine, sich, nach",
        5: "wurde, einer, durch",
        6: "worden, können, sollte",
        7: "während, zwischen",
        8: "deutsche, München",
        10: "bezeichnet, entwickelt",
        12: "Deutschland, beispielsweise",
        15: "charakteristisch",
        20: "very long technical terms",
    }
    example = examples.get(length, "")
    print(f"{length:<15} {threshold:<20} {example:<30}")
print("-" * 80)
print()

print("Interpretation:")
print("  - 2-char words need 125+ occurrences (very aggressive)")
print("  - 3-char words need 55+ occurrences")
print("  - 5-char words need 20+ occurrences")
print("  - 10+ char words need <10 occurrences")
print("  - 15+ char words need only 2+ occurrences (minimum)")
print()
print("This ensures that:")
print("  • Short OCR artifacts are heavily filtered")
print("  • Common function words easily pass the threshold")
print("  • Longer words (likely legitimate) have low requirements")
