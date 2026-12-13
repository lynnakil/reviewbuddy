import pandas as pd
import pytest

from review_assistant.prisma_counts import (complete_prisma_counts, format_named_counts,
                                            parse_named_counts, prefill_from_session)
from review_assistant.reviewer_tools import make_prisma_figure, validate_prisma_counts


def test_complete_counts_follow_prisma_arithmetic():
    counts = complete_prisma_counts(identified=15, duplicates_removed=5, records_excluded=1,
                                    reports_not_retrieved=3, full_text_excluded=1)
    assert counts["screened"] == 10
    assert counts["reports_sought"] == 9
    assert counts["reports_assessed"] == 6
    assert counts["studies_included"] == 5
    assert validate_prisma_counts(counts) == counts  


def test_impossible_numbers_are_rejected():
    counts = complete_prisma_counts(identified=5, duplicates_removed=1, records_excluded=10,
                                    reports_not_retrieved=0, full_text_excluded=0)
    with pytest.raises(ValueError):
        validate_prisma_counts(counts)


def test_prefill_uses_session_numbers():
    papers = pd.DataFrame({"record_id": list("ABCDEF")})
    clean = pd.DataFrame({"record_id": list("ABCD")})
    decisions = pd.DataFrame({"record_id": list("ABCD"),
                              "reviewer_1": ["include", "exclude", "exclude", "include"],
                              "reviewer_2": ["include", "exclude", "include", "include"]})
    values = prefill_from_session(papers, clean, decisions)
    assert values["identified"] == 6
    assert values["duplicates_removed"] == 2
    assert values["records_excluded"] == 1  


def test_prefill_with_nothing_loaded():
    assert prefill_from_session(None, None, None)["identified"] == 0


def test_figure_is_returned_not_saved():
    counts = complete_prisma_counts(10, 2, 3, 1, 2)
    figure = make_prisma_figure(counts)
    assert figure.axes  

def test_prefill_counts_records_per_database():
    papers = pd.DataFrame({"record_id": list("ABC"), "source": ["PubMed", "PubMed", "Scopus"]})
    assert prefill_from_session(papers, None, None)["sources"] == {"PubMed": 2, "Scopus": 1}


def test_records_removed_before_screening_include_automation_and_other():
    counts = complete_prisma_counts(20, 5, 2, 0, 1, sources={"PubMed": 12, "Scopus": 8},
                                    automation_removed=3, other_removed=2,
                                    full_text_reasons={"Wrong population": 1})
    assert counts["screened"] == 10
    assert counts["studies_included"] == 7
    assert validate_prisma_counts(counts)["sources"] == {"PubMed": 12, "Scopus": 8}


def test_sources_must_add_up_to_identified():
    counts = complete_prisma_counts(20, 5, 0, 0, 0, sources={"PubMed": 12})
    with pytest.raises(ValueError):
        validate_prisma_counts(counts)


def test_exclusion_reasons_must_add_up():
    counts = complete_prisma_counts(10, 0, 0, 0, 2, full_text_reasons={"Wrong design": 1})
    with pytest.raises(ValueError):
        validate_prisma_counts(counts)


def test_other_methods_arm_adds_included_studies():
    counts = complete_prisma_counts(15, 5, 1, 3, 1,
                                    other_methods={"identified": 2, "not_retrieved": 0, "excluded": 1})
    assert counts["studies_included"] == 6
    assert validate_prisma_counts(counts)["other_methods"]["included"] == 1
    make_prisma_figure(counts)


def test_parse_named_counts():
    assert parse_named_counts("PubMed: 10; Scopus: 5\nWeb of Science: 0") == {
        "PubMed": 10, "Scopus": 5, "Web of Science": 0}
    assert parse_named_counts("  ") == {}
    with pytest.raises(ValueError):
        parse_named_counts("PubMed ten")
    assert format_named_counts({"PubMed": 10, "Scopus": 5}) == "PubMed: 10; Scopus: 5"
