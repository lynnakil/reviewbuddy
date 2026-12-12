
"""Normalise titles, identifiers and author names so records can be compared."""
import re

import pandas as pd


def clean_title(title: object) -> str:
    """Lower-case a title and remove punctuation and extra spaces."""
    if pd.isna(title):
        return ""

    title = str(title).lower()
    title = re.sub(r"[^\w\s]", "", title)

    return " ".join(title.split())



def clean_doi(doi: object) -> str:
    """Lower-case a DOI and strip URL or 'doi:' prefixes."""
    if pd.isna(doi):
        return ""

    doi = str(doi).strip().lower()

    if doi in ["", "nan", "none", "null"]:
        return ""

    doi = re.sub(
        r"^(https?://(dx\.)?doi\.org/|doi:\s*)",
        "",
        doi
    )

    return doi.strip()


def clean_identifier(value: object) -> str:
    """Return an identifier such as a PMID as text, or '' if it is missing."""
    if pd.isna(value):
        return ""

    value = str(value).strip()

    if value.lower() in ["nan", "none", "null"]:
        return ""

    return value
def clean_author(authors: object) -> str:
    """Normalise the first author to surname and first initial."""
    if pd.isna(authors):
        return ""

    authors = str(authors).strip()

    if authors.lower() in ["", "nan", "none", "null"]:
        return ""

    # Extract the first author from semicolon-separated lists
    author = authors.split(";")[0].strip()

    # Handle surname-first formats containing commas
    if "," in author:
        parts = [part.strip() for part in author.split(",")]
        surname = parts[0]
        given_names = parts[1] if len(parts) > 1 else ""

        # Handle PubMed-style lists such as "Smith J, Brown A"
        if re.search(r"\s[A-Z]{1,3}\.?$", surname):
            author = surname
        else:
            surname = re.sub(r"[^\w\s]", "", surname.lower())
            initial = re.search(r"[^\W\d_]", given_names)

            if not initial:
                return ""

            return f"{surname.strip()} {initial.group().lower()}"

    # Remove punctuation and split the name
    author = re.sub(r"[^\w\s]", "", author)
    parts = author.split()

    if len(parts) < 2:
        return ""

    # Surname followed by initials: Smith J or Smith JA
    if len(parts[-1]) == 1 or (
        len(parts[-1]) <= 3 and parts[-1].isupper()
    ):
        surname = " ".join(parts[:-1])
        initial = parts[-1][0]

    # Initial followed by surname: J Smith
    elif len(parts[0]) == 1:
        surname = " ".join(parts[1:])
        initial = parts[0][0]

    # Given name followed by surname: John Smith
    else:
        surname = parts[-1]
        initial = parts[0][0]

    return f"{surname.lower()} {initial.lower()}"