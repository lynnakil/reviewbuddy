"""Find, classify and remove duplicate records."""

import pandas as pd
from rapidfuzz import fuzz

from review_assistant.app_settings import DEFAULT_SETTINGS
from review_assistant.cleaning import (
    clean_title,
    clean_doi,
    clean_identifier,
    clean_author
)


def get_first_author(authors: object) -> str:
    """Return the first author's normalised surname and initial."""
    return clean_author(authors)


def detect_duplicates(
    df: pd.DataFrame,
    settings: dict | None = None
) -> pd.DataFrame:
    """Compare every pair of records and return the candidate duplicate pairs.

    Each pair gets a status: 'Confirmed duplicate', 'Identifier conflict -
    review', 'Likely duplicate' or 'Uncertain'. Pairs that do not match are
    left out. Returns columns paper1, paper2, similarity and status.
    """
    config = {**DEFAULT_SETTINGS, **(settings or {})}

    review_threshold = float(config["title_similarity_review"])
    likely_threshold = float(config["title_similarity_likely"])

    if not 0 <= review_threshold <= likely_threshold <= 100:
        raise ValueError("Invalid similarity thresholds")

    matches = []

    for i in range(len(df)):
        for j in range(i + 1, len(df)):
            paper1 = df.iloc[i]
            paper2 = df.iloc[j]

            doi1 = clean_doi(paper1["doi"])
            doi2 = clean_doi(paper2["doi"])

            pmid1 = clean_identifier(paper1["pmid"])
            pmid2 = clean_identifier(paper2["pmid"])

            title1 = clean_title(paper1["title"])
            title2 = clean_title(paper2["title"])

            score = fuzz.ratio(title1, title2)

            same_doi = bool(doi1 and doi1 == doi2)
            same_pmid = bool(pmid1 and pmid1 == pmid2)
            different_doi = bool(doi1 and doi2 and doi1 != doi2)

            try:
                year1 = int(str(paper1["year"]).strip())
                year2 = int(str(paper2["year"]).strip())
                same_year = abs(year1 - year2) <= 1
            except (ValueError, TypeError):
                same_year = False

            author1 = get_first_author(paper1["authors"])
            author2 = get_first_author(paper2["authors"])
            same_author = bool(author1 and author1 == author2)

            if different_doi and (
                score >= review_threshold or same_pmid
            ):
                status = "Identifier conflict - review"

            elif same_doi or same_pmid:
                if title1 == title2 and title1:
                    status = "Confirmed duplicate"
                else:
                    status = "Identifier conflict - review"

            elif score >= likely_threshold and same_year and same_author:
                status = "Likely duplicate"

            elif score >= review_threshold and same_year and same_author:
                status = "Uncertain"

            else:
                continue

            matches.append({
                "paper1": paper1["record_id"],
                "paper2": paper2["record_id"],
                "similarity": round(score, 2),
                "status": status
            })

    return pd.DataFrame(
        matches,
        columns=["paper1", "paper2", "similarity", "status"]
    )


def remove_confirmed_duplicates(
    df: pd.DataFrame, matches: pd.DataFrame
) -> tuple[pd.DataFrame, int]:
    """Keep one record from each group of confirmed duplicates.

    Returns the cleaned table and the number of records removed.
    """
    confirmed = matches[
        matches["status"] == "Confirmed duplicate"
    ]

    parent = {rid: rid for rid in df["record_id"]}

    def find(x: str) -> str:
        while parent[x] != x:
            x = parent[x]
        return x

    def union(a: str, b: str) -> None:
        root_a = find(a)
        root_b = find(b)

        if root_a != root_b:
            parent[root_b] = root_a

    for _, row in confirmed.iterrows():
        union(row["paper1"], row["paper2"])

    seen = set()
    keep_ids = []

    for rid in df["record_id"]:
        root = find(rid)

        if root not in seen:
            seen.add(root)
            keep_ids.append(rid)

    clean_df = df[
        df["record_id"].isin(keep_ids)
    ].copy()

    removed_count = len(df) - len(clean_df)

    return clean_df, removed_count


def apply_review_decision(
    df: pd.DataFrame,
    paper1_id: str,
    paper2_id: str,
    decision: str
) -> pd.DataFrame:
    """Apply the user's decision on a pair: 'same' removes paper2, 'different' keeps both."""
    if decision not in ["same", "different"]:
        raise ValueError("Decision must be 'same' or 'different'")

    if paper1_id == paper2_id:
        raise ValueError("Choose two different records")

    ids = set(df["record_id"])

    if paper1_id not in ids or paper2_id not in ids:
        raise ValueError("One or both record IDs were not found")

    updated_df = df.copy()

    if decision == "same":
        updated_df = updated_df[
            updated_df["record_id"] != paper2_id
        ].copy()

    return updated_df