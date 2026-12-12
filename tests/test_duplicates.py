
import pandas as pd

from review_assistant.duplicates import detect_duplicates


def make_papers(title1, title2, doi1="", doi2=""):
    return pd.DataFrame([
        {
            "record_id": "A001",
            "title": title1,
            "authors": "Smith",
            "year": 2024,
            "doi": doi1,
            "pmid": None
        },
        {
            "record_id": "A002",
            "title": title2,
            "authors": "Brown",
            "year": 2023,
            "doi": doi2,
            "pmid": None
        }
    ])


def test_missing_identifiers():
    df = make_papers(
        "Artificial Intelligence in Healthcare",
        "Climate Change and Agriculture"
    )

    matches = detect_duplicates(df)

    assert len(matches) == 0


def test_matching_doi_and_title():
    df = make_papers(
        "Artificial Intelligence in Healthcare",
        "Artificial Intelligence in Healthcare",
        "10.1234/abc",
        "10.1234/abc"
    )

    matches = detect_duplicates(df)

    assert len(matches) == 1
    assert matches.iloc[0]["status"] == "Confirmed duplicate"


def test_conflicting_titles():
    df = make_papers(
        "Artificial Intelligence in Healthcare",
        "Climate Change and Agriculture",
        "10.1234/abc",
        "10.1234/abc"
    )

    matches = detect_duplicates(df)

    assert len(matches) == 1
    assert matches.iloc[0]["status"] == "Identifier conflict - review"


from review_assistant.duplicates import remove_confirmed_duplicates


def test_remove_confirmed_duplicates():
    df = pd.DataFrame([
        {"record_id": "A001"},
        {"record_id": "A002"},
        {"record_id": "A003"}
    ])

    matches = pd.DataFrame([
        {
            "paper1": "A001",
            "paper2": "A002",
            "status": "Confirmed duplicate"
        }
    ])

    cleaned, removed = remove_confirmed_duplicates(df, matches)

    assert removed == 1
    assert len(cleaned) == 2
    assert cleaned["record_id"].tolist() == ["A001", "A003"]


def test_no_confirmed_duplicates():
    df = pd.DataFrame([
        {"record_id": "A001"},
        {"record_id": "A002"}
    ])

    matches = pd.DataFrame([
        {
            "paper1": "A001",
            "paper2": "A002",
            "status": "Uncertain"
        }
    ])

    cleaned, removed = remove_confirmed_duplicates(df, matches)

    assert removed == 0
    assert len(cleaned) == 2


from review_assistant.duplicates import apply_review_decision


def test_review_same():
    df = pd.DataFrame({
        "record_id": ["A001", "A002"]
    })

    result = apply_review_decision(
        df, "A001", "A002", "same"
    )

    assert len(result) == 1
    assert result.iloc[0]["record_id"] == "A001"


def test_review_different():
    df = pd.DataFrame({
        "record_id": ["A001", "A002"]
    })

    result = apply_review_decision(
        df, "A001", "A002", "different"
    )

    assert len(result) == 2


def test_review_invalid_decision():
    df = pd.DataFrame({
        "record_id": ["A001", "A002"]
    })

    import pytest

    with pytest.raises(ValueError):
        apply_review_decision(
            df, "A001", "A002", "maybe"
        )


def test_different_dois_require_review():
    import pandas as pd
    from review_assistant.duplicates import detect_duplicates

    papers = pd.DataFrame([
        {
            "record_id": "A",
            "title": "Artificial Intelligence in Healthcare",
            "authors": "Smith J",
            "year": "2024",
            "doi": "10.1234/abc",
            "pmid": ""
        },
        {
            "record_id": "B",
            "title": "Artificial Intelligence in Healthcare",
            "authors": "Smith J",
            "year": "2024",
            "doi": "10.9999/different",
            "pmid": ""
        }
    ])

    matches = detect_duplicates(papers)

    assert len(matches) == 1
    assert matches.iloc[0]["status"] == "Identifier conflict - review"

def test_year_tolerance():
    for year, expected_match in [
        ("2024", True),
        ("2023", True),
        ("2025", True),
        ("2022", False),
        ("2026", False),
        ("", False),
        ("unknown", False)
    ]:
        df = make_papers(
            "Artificial Intelligence in Healthcare",
            "Artificial Intelligence in Healthcare"
        )

        df["authors"] = ["Smith, John", "Smith J"]
        df["year"] = ["2024", year]

        matches = detect_duplicates(df)

        if expected_match:
            assert len(matches) == 1
            assert matches.iloc[0]["status"] == "Likely duplicate"
        else:
            assert matches.empty
def test_custom_likely_threshold():
    df = make_papers(
        "Artificial Intelligence in Healthcare",
        "Artificial Intelligence in Health Care Systems"
    )

    df["authors"] = ["Smith J", "Smith, John"]

    settings = {
        "title_similarity_review": 70,
        "title_similarity_likely": 80
    }

    matches = detect_duplicates(df, settings=settings)

    assert len(matches) == 1
    assert matches.iloc[0]["status"] == "Likely duplicate"


def test_custom_review_threshold():
    df = make_papers(
        "Artificial Intelligence in Healthcare",
        "Artificial Intelligence in Health Care Systems"
    )

    df["authors"] = ["Smith J", "Smith, John"]

    settings = {
        "title_similarity_review": 70,
        "title_similarity_likely": 100
    }

    matches = detect_duplicates(df, settings=settings)

    assert len(matches) == 1
    assert matches.iloc[0]["status"] == "Uncertain"

    settings["title_similarity_review"] = 100

    matches = detect_duplicates(df, settings=settings)

    assert matches.empty


def test_invalid_thresholds():
    import pytest

    df = make_papers("Paper A", "Paper B")

    settings = {
        "title_similarity_review": 95,
        "title_similarity_likely": 80
    }

    with pytest.raises(ValueError):
        detect_duplicates(df, settings=settings)