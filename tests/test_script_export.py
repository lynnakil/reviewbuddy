import pytest

from review_assistant.script_export import build_session_script

IMPORTS = [("PubMed", "data/a.nbib"), ("Scopus", "data/b.csv")]


def test_script_contains_every_step():
    script = build_session_script(
        IMPORTS,
        review_decisions=[{"paper1": "R000002", "paper2": "R000004", "decision": "different"}],
        screening_files={1: "r1.xlsx", 2: "r2.xlsx"},
        prisma_inputs={"identified": 15, "duplicates_removed": 5, "records_excluded": 1,
                       "reports_not_retrieved": 3, "full_text_excluded": 1},
        settings={"random_seed": 2026},
        version="1.0.0",
    )
    compile(script, "session.py", "exec")  
    assert "random.seed(2026)" in script
    assert "(import_pubmed, 'data/a.nbib', 'PubMed')," in script
    assert "('R000002', 'R000004', 'different')," in script
    assert "read_reviewer_decisions('r2.xlsx', reviewer=2)" in script
    assert "complete_prisma_counts(identified=15" in script


def test_optional_steps_are_left_out():
    script = build_session_script(IMPORTS, [], None, None, {"random_seed": 1}, "1.0.0")
    compile(script, "session.py", "exec")
    assert "calculate_agreement" not in script
    assert "draw_prisma_diagram" not in script
    assert "apply_review_decision(clean" not in script


def test_nothing_imported_is_rejected():
    with pytest.raises(ValueError, match="No files"):
        build_session_script([], [], None, None, {}, "1.0.0")

def test_script_with_new_prisma_inputs_is_valid_python():
    script = build_session_script(
        imports=[("PubMed", "real_pubmed.nbib")], review_decisions=[],
        screening_files={1: "r1.xlsx", 2: "r2.xlsx"},
        prisma_inputs={"identified": 15, "duplicates_removed": 5, "records_excluded": 1,
                       "reports_not_retrieved": 3, "full_text_excluded": 1,
                       "sources": {"PubMed": 10, "Scopus": 5},
                       "full_text_reasons": {"No clinical model": 1}},
        settings={"random_seed": 2026}, version="1.1.0")
    compile(script, "replay.py", "exec")
    assert "sources={'PubMed': 10, 'Scopus': 5}" in script
