"""Threshold sweep on the ASySD Diabetes benchmark.

For each review threshold, the script runs duplicate detection and reports:

- flagged pairs: pairs sent to the user for a decision (not removed automatically)
- review precision: share of flagged pairs that are true duplicates
- recall and precision if the user accepts every flagged pair (a precision-recall curve)
- recall if the user decides every flagged pair correctly (upper bound after review)

All recall/precision values use the ASySD group-based method
(calculate_group_metrics in evaluate_asysd.py).

Run from the repository folder, with the Diabetes CSV in reproduce/case_study_1/asysd_data/:

    python reproduce/case_study_1/threshold_sweep.py
"""

from pathlib import Path

import pandas as pd

from evaluate_asysd import DATA_DIR, calculate_group_metrics, load_dataset, prepare_dataset
from review_assistant.duplicates import detect_duplicates

HERE = Path(__file__).resolve().parent
REVIEW_THRESHOLDS = [70, 75, 80, 85, 90, 95, 100]
LIKELY_THRESHOLD = 95


def kept_after_merging(record_ids: list[str], pairs: list[tuple[str, str]]) -> pd.Series:
    """Merge the given pairs into groups and keep the first record of each group."""
    parent = {rid: rid for rid in record_ids}

    def find(x: str) -> str:
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    for a, b in pairs:
        ra, rb = find(a), find(b)
        if ra != rb:
            parent[rb] = ra
    seen, kept = set(), []
    for rid in record_ids:
        root = find(rid)
        kept.append(root not in seen)
        seen.add(root)
    return pd.Series(kept)


def main() -> None:
    path = next(DATA_DIR.glob("*Diabetes*.csv"))
    raw = load_dataset(path)
    papers = prepare_dataset(raw)
    ids = papers["record_id"].tolist()
    group = dict(zip(papers["record_id"], raw["DuplicateID"]))

    rows = []
    for review in REVIEW_THRESHOLDS:
        likely = max(review, LIKELY_THRESHOLD)
        matches = detect_duplicates(papers, settings={"title_similarity_review": review,
                                                      "title_similarity_likely": likely})
        pairs = list(zip(matches["paper1"], matches["paper2"]))
        confirmed = [p for p, s in zip(pairs, matches["status"]) if s == "Confirmed duplicate"]
        flagged = [p for p, s in zip(pairs, matches["status"]) if s != "Confirmed duplicate"]
        true_flagged = [p for p in flagged if group[p[0]] == group[p[1]]]

        automatic = calculate_group_metrics(raw, kept_after_merging(ids, confirmed))
        accept_all = calculate_group_metrics(raw, kept_after_merging(ids, confirmed + flagged))
        oracle = calculate_group_metrics(raw, kept_after_merging(ids, confirmed + true_flagged))
        rows.append({
            "review_threshold": review,
            "likely_threshold": likely,
            "flagged_pairs": len(flagged),
            "review_precision": round(len(true_flagged) / len(flagged), 4) if flagged else None,
            "automatic_recall": automatic["Recall"],
            "accept_all_precision": accept_all["Precision"],
            "accept_all_recall": accept_all["Recall"],
            "correct_review_recall": oracle["Recall"],
            "correct_review_precision": oracle["Precision"],
        })
        print(rows[-1], flush=True)

    results = pd.DataFrame(rows)
    results.to_csv(HERE / "threshold_sweep_results.csv", index=False)
    print("\n" + results.to_string(index=False))
    print("\nSaved to", HERE / "threshold_sweep_results.csv")


if __name__ == "__main__":
    main()
