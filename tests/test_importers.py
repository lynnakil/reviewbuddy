from pathlib import Path


from review_assistant.importers import (
    import_scopus,
    import_pubmed,
    import_wos,
    COLUMNS
)


FIXTURES = Path(__file__).parent / "fixtures"


def test_scopus_import():
    df = import_scopus(FIXTURES / "scopus_sample.csv")

    assert len(df) == 3
    assert df.iloc[0]["source"] == "Scopus"
    assert list(df.columns) == COLUMNS


def test_pubmed_import():
    df = import_pubmed(FIXTURES / "pubmed_sample.nbib")

    assert len(df) == 2
    assert df.iloc[0]["pmid"] == "12345678"
    assert list(df.columns) == COLUMNS


def test_wos_import():
    df = import_wos(FIXTURES / "wos_sample.txt")

    assert len(df) == 2
    assert df.iloc[0]["source"] == "Web of Science"
    assert list(df.columns) == COLUMNS


def test_pubmed_multiline(tmp_path):
    content = """PMID- 12345678
TI  - Artificial Intelligence in
      Healthcare Applications
AU  - Smith J
DP  - 2024
LID - 10.1234/abc [doi]
AB  - This study investigates the
      use of AI in hospitals.
"""

    filepath = tmp_path / "sample.nbib"
    filepath.write_text(content, encoding="utf-8")

    df = import_pubmed(filepath)

    assert len(df) == 1
    assert df.iloc[0]["title"] == (
        "Artificial Intelligence in Healthcare Applications"
    )
    assert df.iloc[0]["abstract"] == (
        "This study investigates the use of AI in hospitals."
    )
    assert df.iloc[0]["doi"] == "10.1234/abc"


def test_wos_abbreviated_columns(tmp_path):
    content = (
        "FN Clarivate Analytics Web of Science\n"
        "VR 1.0\n"
        "PT\tAU\tTI\tSO\tPY\tDI\tAB\n"
        "J\tSmith J\tArtificial Intelligence in Healthcare"
        "\tMedical AI Journal\t2024\t10.1234/abc"
        "\tA study of AI applications.\n"
    )

    filepath = tmp_path / "wos_export.txt"
    filepath.write_text(content, encoding="utf-8")

    df = import_wos(filepath)

    assert len(df) == 1
    assert df.iloc[0]["title"] == (
        "Artificial Intelligence in Healthcare"
    )
    assert df.iloc[0]["year"] == "2024"
    assert df.iloc[0]["doi"] == "10.1234/abc"
def test_ris_import():
    from review_assistant.importers import import_ris, COLUMNS

    df = import_ris("ris_sample.ris")

    assert len(df) == 3
    assert list(df.columns) == COLUMNS
    assert df.iloc[0]["record_id"] == "R0001"
    assert df.iloc[0]["title"] == "Artificial Intelligence in Healthcare"
    assert df.iloc[0]["authors"] == "Smith, John; Brown, Alice"
    assert df.iloc[0]["doi"] == "10.1000/example1"
    assert df.iloc[0]["source"] == "RIS"


def test_ris_alternative_tags():
    from review_assistant.importers import import_ris

    df = import_ris("ris_sample.ris")

    assert df.iloc[1]["title"] == "Machine Learning for Disease Prediction"
    assert df.iloc[1]["year"] == "2023"
    assert df.iloc[1]["authors"] == "Wilson, David; Taylor, Sarah"
    assert df.iloc[1]["journal"] == "Medical Informatics Journal"
    assert df.iloc[1]["abstract"] == "This study explores machine learning methods."


def test_ris_multiline_abstract():
    from review_assistant.importers import import_ris

    df = import_ris("ris_sample.ris")

    assert df.iloc[0]["abstract"] == (
        "This study investigates artificial intelligence "
        "applications in healthcare."
    )


def test_ris_missing_fields():
    from review_assistant.importers import import_ris

    df = import_ris("ris_sample.ris")

    assert df.iloc[2]["doi"] == ""
    assert df.iloc[2]["journal"] == ""
    assert df.iloc[2]["pmid"] == ""
    assert df.iloc[2]["abstract"] == ""


def test_ris_empty_file(tmp_path):
    from review_assistant.importers import import_ris, COLUMNS

    filepath = tmp_path / "empty.ris"
    filepath.write_text("", encoding="utf-8")

    df = import_ris(filepath)

    assert df.empty
    assert list(df.columns) == COLUMNS