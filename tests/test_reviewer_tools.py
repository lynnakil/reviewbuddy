import json

import pandas as pd
import pytest

from review_assistant.reviewer_tools import (
    calculate_agreement,
    load_settings,
    make_reviewer_sheets,
    save_settings,
    validate_prisma_counts,
)


def test_agreement_known_example():
    decisions = pd.DataFrame({
        "record_id": list("abcdefgh"),
        "reviewer_1": ["include"] * 4 + ["exclude"] * 4,
        "reviewer_2": ["include", "include", "exclude", "include", "exclude", "exclude", "include", "exclude"],
    })
    result = calculate_agreement(decisions)
    assert result["records"] == 8
    assert result["percent_agreement"] == 75.0
    assert result["cohens_kappa"] == pytest.approx(0.5)
    assert result["disagreement_record_ids"] == ["c", "g"]


def test_agreement_rejects_unfinished_decisions():
    decisions = pd.DataFrame({"record_id": ["a"], "reviewer_1": ["include"], "reviewer_2": [""]})
    with pytest.raises(ValueError, match="completed"):
        calculate_agreement(decisions)


def test_make_reviewer_sheet(tmp_path):
    path = make_reviewer_sheets(pd.DataFrame({"record_id": ["R1"], "title": ["A study"]}), tmp_path / "review.xlsx")
    first = pd.read_excel(path, sheet_name="Reviewer 1")
    second = pd.read_excel(path, sheet_name="Reviewer 2")
    assert list(first.columns) == ["record_id", "title", "decision (include/exclude)", "notes"]
    assert pd.isna(first.loc[0, "decision (include/exclude)"])
    assert first.equals(second)


def test_settings_round_trip(tmp_path):
    path = save_settings({"random_seed": 31, "threshold": 80}, tmp_path / "settings.json")
    assert load_settings(path) == json.loads(path.read_text())


def test_prisma_counts_validate_and_reject_inconsistent_numbers():
    counts = {"identified": 10, "duplicates_removed": 2, "screened": 8,
              "records_excluded": 3, "reports_sought": 5,
              "reports_not_retrieved": 1, "reports_assessed": 4,
              "full_text_excluded": 2, "studies_included": 2}
    assert validate_prisma_counts(counts)["studies_included"] == 2
    counts["screened"] = 7
    with pytest.raises(ValueError, match="screened"):
        validate_prisma_counts(counts)


def test_agreement_extras_match_case_study_2():
    reviewer_1 = ["include"] * 8 + ["exclude"] * 2
    reviewer_2 = ["include"] * 8 + ["exclude", "include"]
    result = calculate_agreement(pd.DataFrame({
        "record_id": [f"P{i:02d}" for i in range(10)],
        "reviewer_1": reviewer_1, "reviewer_2": reviewer_2}))
    assert result["expected_agreement"] == pytest.approx(0.74)
    assert result["cohens_kappa"] == pytest.approx(0.6154, abs=1e-4)
    assert result["pabak"] == pytest.approx(0.8)
    assert result["gwet_ac1"] == pytest.approx(0.8658, abs=1e-4)
    assert result["kappa_ci_low"] == pytest.approx(-0.0997, abs=1e-3)
    assert result["kappa_ci_high"] == 1.0


def test_ac1_stays_high_when_kappa_paradox_appears():
    # 19 of 20 agreed, nearly everything included: kappa is low, AC1 and PABAK are not.
    reviewer_1 = ["include"] * 19 + ["exclude"]
    reviewer_2 = ["include"] * 20
    result = calculate_agreement(pd.DataFrame({
        "record_id": range(20), "reviewer_1": reviewer_1, "reviewer_2": reviewer_2}))
    assert result["cohens_kappa"] == pytest.approx(0.0)
    assert result["pabak"] == pytest.approx(0.9)
    assert result["gwet_ac1"] > 0.9
