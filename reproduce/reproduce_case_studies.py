"""Reproduce the case-study results reported in the paper.

Run from the repository folder:

    python reproduce/reproduce_case_studies.py
"""

from pathlib import Path

import pandas as pd

from review_assistant.duplicates import detect_duplicates
from review_assistant.prisma_counts import complete_prisma_counts
from review_assistant.reviewer_tools import calculate_agreement, draw_prisma_diagram

HERE = Path(__file__).resolve().parent


def case_study_1() -> None:
    """Duplicate detection against 49 hand-labelled PubMed-OpenAlex pairs."""
    folder = HERE / "case_study_1" / "independent_evaluation"
    records = pd.read_csv(folder / "evaluation_input.csv", dtype=str).fillna("")
    truth = pd.read_csv(folder / "ground_truth_pairs.csv", dtype=str)
    mapping = pd.read_csv(folder / "record_id_mapping.csv", dtype=str)

    matches = detect_duplicates(records)
    found = {
        frozenset(pair)
        for pair in matches.loc[
            matches["status"] == "Confirmed duplicate", ["paper1", "paper2"]
        ].itertuples(index=False)
    }

    to_internal = dict(zip(mapping.iloc[:, 1], mapping.iloc[:, 0]))
    to_internal.update(zip(mapping.iloc[:, 0], mapping.iloc[:, 0]))

    tp = fp = fn = tn = 0
    for row in truth.itertuples(index=False):
        pair = frozenset(
            (to_internal.get(row.pubmed_id, row.pubmed_id),
             to_internal.get(row.openalex_id, row.openalex_id))
        )
        is_duplicate = str(row.ground_truth).strip().lower() in {"duplicate", "1", "true", "yes"}
        detected = pair in found
        tp += is_duplicate and detected
        fn += is_duplicate and not detected
        fp += (not is_duplicate) and detected
        tn += (not is_duplicate) and not detected

    precision = tp / (tp + fp) if tp + fp else 0.0
    recall = tp / (tp + fn) if tp + fn else 0.0
    f1 = 2 * precision * recall / (precision + recall) if precision + recall else 0.0
    print("Case study 1")
    print(f"  records: {len(records)}, labelled pairs: {len(truth)}")
    print(f"  TP={tp} FP={fp} FN={fn} TN={tn}")
    print(f"  precision={precision:.2%} recall={recall:.2%} F1={f1:.2%}")


def case_study_2() -> None:
    """Two-reviewer agreement and the interim PRISMA diagram."""
    folder = HERE / "case_study_2"
    screening = pd.read_csv(folder / "paired_screening_results.csv")
    decisions = pd.DataFrame({
        "record_id": screening["record_id"],
        "reviewer_1": screening["reviewer_1_decision"],
        "reviewer_2": screening["reviewer_2_decision"],
    })
    agreement = calculate_agreement(decisions)

    counts = complete_prisma_counts(
        identified=15, duplicates_removed=5, records_excluded=1,
        reports_not_retrieved=3, full_text_excluded=1,
        sources={"PubMed": 10, "Scopus": 5},
        full_text_reasons={"No clinical prediction or detection model": 1},
    )
    output = folder / "prisma_reproduced.png"
    draw_prisma_diagram(counts, output)

    print("Case study 2")
    print(f"  records: {agreement['records']}, agreement: {agreement['percent_agreement']:.0f}%")
    print(f"  expected agreement: {agreement['expected_agreement']:.2f}, "
          f"Cohen's kappa: {agreement['cohens_kappa']:.3f} "
          f"(95% CI {agreement['kappa_ci_low']:.2f} to {agreement['kappa_ci_high']:.2f})")
    print(f"  PABAK: {agreement['pabak']:.2f}, Gwet's AC1: {agreement['gwet_ac1']:.3f}")
    main = {key: counts[key] for key in ("identified", "duplicates_removed", "screened", "records_excluded",
                                          "reports_sought", "reports_not_retrieved", "reports_assessed",
                                          "full_text_excluded", "studies_included")}
    print(f"  PRISMA counts: {main}")
    print(f"  diagram saved to {output.relative_to(HERE)}")


if __name__ == "__main__":
    case_study_1()
    print()
    case_study_2()
