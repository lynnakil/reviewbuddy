"""Summarise the usability study: SUS scores and time saved.

Usage:
    python reproduce/user_study/analyze_study.py reproduce/user_study/results.xlsx
"""
import sys
from statistics import mean, median, stdev

import pandas as pd

SUS_COLUMNS = [f"sus_q{i}" for i in range(1, 11)]


def sus_score(answers: list[int]) -> float:
    """System Usability Scale score (0-100) from 10 answers on a 1-5 scale.

    Odd items count (answer - 1), even items count (5 - answer);
    the total is multiplied by 2.5 (Brooke, 1996).
    """
    if len(answers) != 10 or any(a not in (1, 2, 3, 4, 5) for a in answers):
        raise ValueError("SUS needs 10 answers, each from 1 to 5")
    total = sum((a - 1) if i % 2 == 0 else (5 - a) for i, a in enumerate(answers))
    return total * 2.5


def describe(values: list[float]) -> str:
    """'mean ± SD (median, min-max)' for a list of numbers."""
    if not values:
        return "no data"
    sd = stdev(values) if len(values) > 1 else 0.0
    return f"{mean(values):.1f} ± {sd:.1f} (median {median(values):.1f}, range {min(values):.1f}-{max(values):.1f})"


def summarize(results: pd.DataFrame) -> dict:
    """Main numbers for the Impact section, from the filled results table."""
    done = results.dropna(subset=SUS_COLUMNS).copy()
    done["role"] = done["role"].astype(str).str.strip()
    done["sus"] = [sus_score([int(v) for v in row]) for row in done[SUS_COLUMNS].values]

    timed = done.dropna(subset=["manual_time_sec", "app_time_sec"])
    manual = timed["manual_time_sec"].astype(float).tolist()
    app = timed["app_time_sec"].astype(float).tolist()
    saved = [m - a for m, a in zip(manual, app)]

    return {
        "participants": len(done),
        "roles": done["role"].value_counts().to_dict(),
        "sus": describe(done["sus"].tolist()),
        "sus_above_68": int((done["sus"] > 68).sum()),
        "manual_time_sec": describe(manual),
        "app_time_sec": describe(app),
        "time_saved_sec": describe(saved),
        "percent_time_saved": round(100 * sum(saved) / sum(manual), 1) if manual else None,
        "manual_duplicates_found_of_5": describe(done["manual_duplicates_found"].dropna().astype(float).tolist()),
        "app_duplicates_found_of_5": describe(done["app_duplicates_found"].dropna().astype(float).tolist()),
        "by_order": by_order(timed),
    }


def by_order(timed: pd.DataFrame) -> dict:
    """Times for participants who did the manual task first and those who used the app first.

    This checks the order effect: if the app is still much faster for people who
    used it first, the result is not just from having already seen the records.
    """
    groups = {}
    for order, group in timed.groupby("order"):
        manual = group["manual_time_sec"].astype(float).tolist()
        app = group["app_time_sec"].astype(float).tolist()
        groups[order] = {
            "participants": len(group),
            "manual_time_sec": describe(manual),
            "app_time_sec": describe(app),
            "percent_time_saved": round(100 * (sum(manual) - sum(app)) / sum(manual), 1),
        }
    return groups


if __name__ == "__main__":
    path = sys.argv[1] if len(sys.argv) > 1 else "reproduce/user_study/results.xlsx"
    for key, value in summarize(pd.read_excel(path)).items():
        if key == "by_order":
            for order, numbers in value.items():
                print(f"{order}: {numbers}")
        else:
            print(f"{key}: {value}")
