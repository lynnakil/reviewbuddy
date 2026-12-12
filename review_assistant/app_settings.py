"""Settings that are saved between sessions, plus the global random seed."""
from pathlib import Path

from review_assistant.reviewer_tools import load_settings, save_settings

DEFAULT_SETTINGS = {
    "random_seed": 2026,
    "title_similarity_review": 80,
    "title_similarity_likely": 95,
}


def default_settings_path() -> Path:
    """Where the app keeps its settings file: a folder in the user's home."""
    return Path.home() / ".systematic_review_assistant" / "settings.json"


def load_app_settings(path: Path | None = None) -> dict:
    """Load saved settings (and apply the seed); create the file with defaults if missing.

    Any setting missing from an older file is filled in from the defaults.
    """
    path = path or default_settings_path()
    settings = dict(DEFAULT_SETTINGS)
    if path.exists():
        settings.update(load_settings(path))   
    else:
        save_settings(settings, path)
        load_settings(path)
    return settings


def save_app_settings(settings: dict, path: Path | None = None) -> None:
    """Save the settings so they are remembered the next time the app starts."""
    save_settings(settings, path or default_settings_path())


def parse_thresholds(review_text: str, likely_text: str) -> tuple[int, int]:
    """Turn the two threshold boxes into numbers, or raise ValueError with a clear message."""
    try:
        review, likely = int(review_text.strip()), int(likely_text.strip())
    except ValueError:
        raise ValueError("Both thresholds must be whole numbers between 0 and 100.") from None
    if not 0 <= review <= likely <= 100:
        raise ValueError("Use numbers between 0 and 100, with the review threshold "
                         "not higher than the likely threshold.")
    return review, likely