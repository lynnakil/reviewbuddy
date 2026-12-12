"""Evaluate duplicate removal using the ASySD group-based methodology."""

from pathlib import Path
from time import perf_counter

import pandas as pd

from review_assistant.duplicates import (
    detect_duplicates,
    remove_confirmed_duplicates,
)

DATA_DIR = Path(__file__).resolve().parent / "asysd_data"


def load_dataset(path):
    try:
        return pd.read_csv(
            path, encoding="utf-8", low_memory=False
        )
    except UnicodeDecodeError:
        return pd.read_csv(
            path, encoding="cp1252", low_memory=False
        )


def prepare_dataset(raw):
    df = pd.DataFrame()

    df["record_id"] = raw["RecordID"].astype(str)
    df["title"] = raw["Title"].fillna("")
    df["authors"] = raw["Author"].fillna("")

    df["year"] = (
        pd.to_numeric(raw["Year"], errors="coerce")
        .astype("Int64")
        .astype(str)
    )

    df["doi"] = raw["DOI"].fillna("")
    df["journal"] = raw["Journal"].fillna("")
    df["pmid"] = ""
    df["source"] = "ASySD"

    if not df["record_id"].is_unique:
        raise ValueError("Record IDs must be unique")

    return df


def calculate_group_metrics(raw, kept):
    """Python equivalent of ASySD's CalcDedupPerformance."""

    if raw["DuplicateID"].isna().any():
        raise ValueError("Missing duplicate group identifiers")

    evaluation = pd.DataFrame({
        "DuplicateID": raw["DuplicateID"],
        "kept": kept.astype(int),
    })

    group_counts = (
        evaluation.groupby("DuplicateID")["kept"].sum()
    )

    # Publications completely removed
    fp = int((group_counts == 0).sum())

    # Extra copies incorrectly retained
    fn = int((group_counts - 1).clip(lower=0).sum())

    total_kept = int(kept.sum())
    total_removed = len(raw) - total_kept

    tp = total_removed - fp
    tn = total_kept - fn

    precision = tp / (tp + fp) if tp + fp else 0
    recall = tp / (tp + fn) if tp + fn else 0
    specificity = tn / (tn + fp) if tn + fp else 0

    f1 = (
        2 * precision * recall / (precision + recall)
        if precision + recall else 0
    )

    return {
        "Removed": total_removed,
        "Remaining": total_kept,
        "TP": tp,
        "FP": fp,
        "FN": fn,
        "TN": tn,
        "Precision": round(precision, 4),
        "Recall": round(recall, 4),
        "Specificity": round(specificity, 4),
        "F1": round(f1, 4),
    }


def evaluate_diabetes():
    path = next(DATA_DIR.glob("*Diabetes*.csv"))

    raw = load_dataset(path)
    papers = prepare_dataset(raw)

    print("Dataset: Diabetes")
    print("Total records:", len(papers))

    unique_publications = raw["DuplicateID"].nunique()

    print("Gold-standard unique publications:",
          unique_publications)

    print("Gold-standard duplicate copies:",
          len(raw) - unique_publications)

    print("\nRunning duplicate detection...")

    start = perf_counter()

    matches = detect_duplicates(papers)

    clean, removed = remove_confirmed_duplicates(
        papers, matches
    )

    elapsed = perf_counter() - start

    print("\n--- Duplicate detection results ---")
    print("Candidate pairs:", len(matches))
    print(matches["status"].value_counts().to_string())
    print("Automatically removed:", removed)
    print("Remaining records:", len(clean))
    print(f"Runtime: {elapsed:.4f} seconds")

    our_kept = papers["record_id"].isin(
        clean["record_id"]
    )

    asysd_kept = (
        raw["ASySD"].str.strip().str.upper().eq("KEEP")
    )

    human_kept = (
        raw["GOLD"].str.strip().str.upper().eq("KEEP")
    )

    results = pd.DataFrame([
        {
            "Method": "Systematic Review Assistant",
            **calculate_group_metrics(raw, our_kept),
        },
        {
            "Method": "ASySD",
            **calculate_group_metrics(raw, asysd_kept),
        },
        {
            "Method": "Human reviewers",
            **calculate_group_metrics(raw, human_kept),
        },
    ])

    print("\n--- Group-based performance comparison ---")
    print(results.to_string(index=False))

    output_path = (
        Path(__file__).resolve().parent
        / "asysd_evaluation_results.csv"
    )

    results.to_csv(output_path, index=False)

    print("\nResults saved to:", output_path)


if __name__ == "__main__":
    evaluate_diabetes()