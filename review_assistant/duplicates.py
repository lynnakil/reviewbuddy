"""Find, classify and remove duplicate records."""

from collections import Counter, defaultdict
from math import ceil

import pandas as pd
from rapidfuzz import fuzz

from review_assistant.app_settings import DEFAULT_SETTINGS
from review_assistant.cleaning import (
    clean_title,
    clean_doi,
    clean_identifier,
    clean_author,
)


def get_first_author(authors: object) -> str:
    """Return the first author's normalised surname and initial."""
    return clean_author(authors)


def parse_year(value: object) -> int | None:
    """Convert a publication year to an integer."""
    try:
        return int(str(value).strip())
    except (ValueError, TypeError):
        return None


def prepare_records(df: pd.DataFrame) -> list[dict]:
    """Normalize each record once before duplicate detection."""
    records = []

    for paper in df.to_dict("records"):
        title = clean_title(paper["title"])

        records.append({
            "record_id": paper["record_id"],
            "title": title,
            "doi": clean_doi(paper["doi"]),
            "pmid": clean_identifier(paper["pmid"]),
            "author": get_first_author(paper["authors"]),
            "year": parse_year(paper["year"]),
            "title_length": len(title),
            "characters": Counter(title),
        })

    return records


def build_indexes(records: list[dict]) -> tuple:
    """Build indexes for plausible duplicate candidates."""
    doi_index = defaultdict(list)
    pmid_index = defaultdict(list)
    author_year_index = defaultdict(list)
    character_index = defaultdict(list)
    doi_records = []
    empty_title_records = []

    for i, record in enumerate(records):
        if record["doi"]:
            doi_index[record["doi"]].append(i)
            doi_records.append(i)

            if not record["title"]:
                empty_title_records.append(i)

            for char, count in record["characters"].items():
                character_index[char].append((i, count))

        if record["pmid"]:
            pmid_index[record["pmid"]].append(i)

        if record["author"] and record["year"] is not None:
            key = (record["author"], record["year"])
            author_year_index[key].append(i)

    return (
        doi_index,
        pmid_index,
        author_year_index,
        character_index,
        doi_records,
        empty_title_records,
    )


def get_candidate_indices(
    i: int,
    records: list[dict],
    indexes: tuple,
    review_threshold: float,
) -> set[int]:
    """Return records that could satisfy the duplicate rules."""
    (
        doi_index,
        pmid_index,
        author_year_index,
        character_index,
        doi_records,
        empty_title_records,
    ) = indexes

    record = records[i]
    candidates = set()

    # Block 1: matching DOI.
    if record["doi"]:
        candidates.update(doi_index[record["doi"]])

    # Block 2: matching PMID.
    if record["pmid"]:
        candidates.update(pmid_index[record["pmid"]])

    # Block 3: matching author and publication year ±1.
    if record["author"] and record["year"] is not None:
        for offset in (-1, 0, 1):
            key = (
                record["author"],
                record["year"] + offset,
            )
            candidates.update(author_year_index.get(key, []))

    # Block 4: potential conflicts between different DOIs.
    if record["doi"]:

        if review_threshold == 0:
            candidates.update(doi_records)

        elif not record["title"]:
            candidates.update(empty_title_records)

        else:
            length1 = record["title_length"]
            overlaps = defaultdict(int)

            for char, count1 in record["characters"].items():
                for j, count2 in character_index[char]:

                    if j <= i:
                        continue

                    other = records[j]

                    if record["doi"] == other["doi"]:
                        continue

                    length2 = other["title_length"]

                    # Maximum possible similarity from title lengths.
                    max_similarity = (
                        200 * min(length1, length2)
                        / (length1 + length2)
                    )

                    if max_similarity + 1e-9 < review_threshold:
                        continue

                    overlaps[j] += min(count1, count2)

            for j, overlap in overlaps.items():
                length2 = records[j]["title_length"]

                # Minimum character overlap required to reach
                # the configured title similarity threshold.
                required_overlap = ceil(
                    review_threshold
                    * (length1 + length2)
                    / 200
                    - 1e-9
                )

                if overlap >= required_overlap:
                    candidates.add(j)

    # Compare each pair only once.
    return {j for j in candidates if j > i}


def detect_duplicates(
    df: pd.DataFrame,
    settings: dict | None = None,
) -> pd.DataFrame:
    """Find duplicate candidates using indexed blocking.

    Each pair gets a status: 'Confirmed duplicate',
    'Identifier conflict - review', 'Likely duplicate',
    or 'Uncertain'.
    """
    config = {**DEFAULT_SETTINGS, **(settings or {})}

    review_threshold = float(config["title_similarity_review"])
    likely_threshold = float(config["title_similarity_likely"])

    if not 0 <= review_threshold <= likely_threshold <= 100:
        raise ValueError("Invalid similarity thresholds")

    records = prepare_records(df)
    indexes = build_indexes(records)
    matches = []

    for i, paper1 in enumerate(records):

        candidates = get_candidate_indices(
            i,
            records,
            indexes,
            review_threshold,
        )

        for j in sorted(candidates):
            paper2 = records[j]

            doi1 = paper1["doi"]
            doi2 = paper2["doi"]

            pmid1 = paper1["pmid"]
            pmid2 = paper2["pmid"]

            title1 = paper1["title"]
            title2 = paper2["title"]

            same_doi = bool(doi1 and doi1 == doi2)
            same_pmid = bool(pmid1 and pmid1 == pmid2)
            different_doi = bool(doi1 and doi2 and doi1 != doi2)

            year1 = paper1["year"]
            year2 = paper2["year"]

            same_year = (
                year1 is not None
                and year2 is not None
                and abs(year1 - year2) <= 1
            )

            author1 = paper1["author"]
            author2 = paper2["author"]

            same_author = bool(
                author1 and author1 == author2
            )

            score = fuzz.ratio(title1, title2)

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
                "status": status,
            })

    return pd.DataFrame(
        matches,
        columns=["paper1", "paper2", "similarity", "status"],
    )


def remove_confirmed_duplicates(
    df: pd.DataFrame,
    matches: pd.DataFrame,
) -> tuple[pd.DataFrame, int]:
    """Keep one record from each group of confirmed duplicates."""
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
    decision: str,
) -> pd.DataFrame:
    """Apply the user's decision on a duplicate pair."""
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