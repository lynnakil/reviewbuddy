"""Benchmark duplicate detection on real ASySD records."""

from time import perf_counter

from evaluate_asysd import (
    DATA_DIR,
    load_dataset,
    prepare_dataset,
)

from review_assistant.duplicates import (
    detect_duplicates,
    remove_confirmed_duplicates,
)

path = next(DATA_DIR.glob("*depression*.csv"))

raw = load_dataset(path)
papers = prepare_dataset(raw)

# Reproducible random ordering
papers = papers.sample(
    frac=1,
    random_state=2026
).reset_index(drop=True)

for size in [1000, 5000, 20000]:
    subset = papers.head(size).copy()

    print(f"\nBenchmark: {size:,} records", flush=True)

    start = perf_counter()

    matches = detect_duplicates(subset)

    detection_time = perf_counter() - start

    clean, removed = remove_confirmed_duplicates(
        subset, matches
    )

    total_time = perf_counter() - start

    print("Candidate pairs:", len(matches))
    print("Automatically removed:", removed)
    print("Remaining records:", len(clean))
    print(f"Detection time: {detection_time:.4f} seconds")
    print(f"Total runtime: {total_time:.4f} seconds")