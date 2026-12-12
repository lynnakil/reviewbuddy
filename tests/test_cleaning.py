
from review_assistant.cleaning import clean_title, clean_doi


def test_clean_title():
    assert clean_title(
        "Artificial Intelligence in Healthcare!"
    ) == "artificial intelligence in healthcare"


def test_clean_doi():
    assert clean_doi(
        "https://doi.org/10.1234/ABC"
    ) == "10.1234/abc"


def test_missing_title():
    assert clean_title(None) == ""


def test_missing_doi():
    assert clean_doi(None) == ""


def test_missing_doi_strings():
    assert clean_doi("nan") == ""
    assert clean_doi("null") == ""
    assert clean_doi("none") == ""
    assert clean_doi("  ") == ""
def test_author_normalization():
    from review_assistant.cleaning import clean_author

    names = [
        "Smith, John",
        "John Smith",
        "Smith J.",
        "Smith, J.",
        "Smith JA",
        "J Smith",
        "Smith J, Brown A",
        "Smith, John; Brown, Alice"
    ]

    for name in names:
        assert clean_author(name) == "smith j"


def test_missing_author():
    from review_assistant.cleaning import clean_author

    for value in [None, "", "nan", "null", "none"]:
        assert clean_author(value) == ""


def test_different_authors():
    from review_assistant.cleaning import clean_author

    assert clean_author("Smith, John") != clean_author("Smith, Alice")
    assert clean_author("Smith, John") != clean_author("Brown, John")


def test_compound_surname():
    from review_assistant.cleaning import clean_author

    assert clean_author("Van der Meer, John") == "van der meer j"
    assert clean_author("Van der Meer J") == "van der meer j"