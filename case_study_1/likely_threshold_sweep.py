from pathlib import Path

import pandas as pd

from evaluate_asysd import load_dataset, prepare_dataset
from review_assistant.duplicates import detect_duplicates


HERE = Path(__file__).resolve().parent
DATA_DIR = HERE / "asysd_data"

REVIEW_THRESHOLD = 80
LIKELY_THRESHOLDS = [80, 85, 90, 95, 100]


def main():
    path = next(DATA_DIR.glob("*Diabetes*.csv"))

    raw = load_dataset(path)
    papers = prepare_dataset(raw)

    group = dict(zip(papers["record_id"], raw["DuplicateID"]))

    rows = []

    for threshold in LIKELY_THRESHOLDS:

        matches = detect_duplicates(
            papers,
            settings={
                "title_similarity_review": REVIEW_THRESHOLD,
                "title_similarity_likely": threshold,
            },
        )

        likely = matches[
            matches["status"] == "Likely duplicate"
        ]

        uncertain = matches[
            matches["status"] == "Uncertain"
        ]

        true_likely = sum(
            group[row.paper1] == group[row.paper2]
            for row in likely.itertuples()
        )

        false_likely = len(likely) - true_likely

        precision = (
            true_likely / len(likely)
            if len(likely) > 0
            else None
        )

        rows.append({
            "review_threshold": REVIEW_THRESHOLD,
            "likely_threshold": threshold,
            "likely_pairs": len(likely),
            "true_likely_pairs": true_likely,
            "false_likely_pairs": false_likely,
            "likely_precision": (
                round(precision, 4)
                if precision is not None
                else None
            ),
            "uncertain_pairs": len(uncertain),
        })

        print(rows[-1], flush=True)

    results = pd.DataFrame(rows)

    output_path = HERE / "likely_threshold_sweep_results.csv"

    results.to_csv(output_path, index=False)

    print("\n" + results.to_string(index=False))
    print("\nSaved to", output_path)


if __name__ == "__main__":
    main()