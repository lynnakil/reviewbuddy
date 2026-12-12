import pytest

from review_assistant.app_settings import load_app_settings, parse_thresholds, save_app_settings


def test_parse_thresholds_accepts_valid_numbers():
    assert parse_thresholds("80", " 95 ") == (80, 95)


@pytest.mark.parametrize("review, likely", [("abc", "95"), ("96", "95"), ("-1", "95"), ("80", "101")])
def test_parse_thresholds_rejects_bad_values(review, likely):
    with pytest.raises(ValueError):
        parse_thresholds(review, likely)


def test_saved_thresholds_are_loaded_again(tmp_path):
    path = tmp_path / "settings.json"
    settings = load_app_settings(path)
    settings["title_similarity_review"] = 70
    save_app_settings(settings, path)
    assert load_app_settings(path)["title_similarity_review"] == 70