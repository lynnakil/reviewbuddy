
"""Read PubMed, Scopus, Web of Science and RIS exports into one standard table."""
import re
from pathlib import Path

import pandas as pd

COLUMNS = [
    "record_id", "title", "authors", "year",
    "journal", "doi", "pmid", "abstract", "source"
]



def import_scopus(filepath: str | Path) -> pd.DataFrame:
    """Read a Scopus CSV export and return it with the standard columns."""
    df = pd.read_csv(filepath, dtype=str, encoding="utf-8-sig")

    df.columns = df.columns.str.strip()

    df = df.rename(columns={
        "Title": "title",
        "Authors": "authors",
        "Year": "year",
        "Source title": "journal",
        "Source Title": "journal",
        "DOI": "doi",
        "Abstract": "abstract"
    })

    for col in COLUMNS:
        if col not in df.columns:
            df[col] = ""

    # Replace missing values with empty strings
    df = df.fillna("")

    df["source"] = "Scopus"
    df["record_id"] = [
        f"S{i:04d}" for i in range(1, len(df) + 1)
    ]

    return df[COLUMNS]


def import_pubmed(filepath: str | Path) -> pd.DataFrame:
    """Read a PubMed MEDLINE/NBIB text export and return the standard columns."""
    with open(filepath, "r", encoding="utf-8") as file:
        content = file.read()

    records = re.split(
        r"(?=^PMID-\s)",
        content,
        flags=re.MULTILINE
    )

    papers = []

    for record in records:
        if not record.strip():
            continue

        fields = {}
        current_field = None

        for line in record.splitlines():
            match = re.match(r"^([A-Z0-9]{2,4})\s*-\s*(.*)", line)

            if match:
                current_field = match.group(1)
                value = match.group(2)

                fields.setdefault(current_field, []).append(value)

            elif line.startswith(" ") and current_field:
                fields[current_field][-1] += " " + line.strip()

        def get_field(name: str) -> str:
            return fields.get(name, [""])[0]

        doi = ""

        for value in fields.get("LID", []) + fields.get("AID", []):
            if "[doi]" in value.lower():
                doi = re.sub(r"\s*\[doi\].*", "", value, flags=re.I)
                break

        papers.append({
            "record_id": f"P{len(papers) + 1:04d}",
            "title": get_field("TI"),
            "authors": ", ".join(fields.get("AU", [])),
            "year": get_field("DP")[:4],
            "journal": get_field("JT"),
            "doi": doi,
            "pmid": get_field("PMID"),
            "abstract": get_field("AB"),
            "source": "PubMed"
        })

    return pd.DataFrame(papers, columns=COLUMNS)



def import_wos(filepath: str | Path) -> pd.DataFrame:
    """Read a Web of Science tab-delimited export and return the standard columns."""
    # Detect optional Web of Science header lines
    with open(filepath, "r", encoding="utf-8-sig") as file:
        lines = file.readlines()

    header_index = 0

    for i, line in enumerate(lines):
        if line.startswith("FN ") or line.startswith("VR "):
            continue
        if line.startswith("PT\t") or line.startswith("TI\t"):
            header_index = i
            break

    df = pd.read_csv(
        filepath,
        sep="\t",
        skiprows=header_index,
        encoding="utf-8-sig",
        dtype=str
    )

    df = df.rename(columns={
        "Article Title": "title",
        "TI": "title",
        "Authors": "authors",
        "AU": "authors",
        "Publication Year": "year",
        "PY": "year",
        "Source Title": "journal",
        "SO": "journal",
        "DOI": "doi",
        "DI": "doi",
        "Abstract": "abstract",
        "AB": "abstract"
    })

    for col in COLUMNS:
        if col not in df.columns:
            df[col] = ""

    df["source"] = "Web of Science"
    df["record_id"] = [
        f"W{i:04d}" for i in range(1, len(df) + 1)
    ]

    return df[COLUMNS]
def import_ris(filepath: str | Path) -> pd.DataFrame:
    """Read a RIS bibliographic export and return the standard columns."""
    with open(filepath, "r", encoding="utf-8-sig") as file:
        content = file.read()

    papers = []
    fields = {}
    current_field = None

    def get_field(*names: str) -> str:
        for name in names:
            for value in fields.get(name, []):
                if value.strip():
                    return value.strip()
        return ""

    def save_record():
        if not fields:
            return

        year_value = get_field("PY", "Y1", "DA")
        year_match = re.search(r"\b\d{4}\b", year_value)

        authors = fields.get("AU") or fields.get("A1") or []

        papers.append({
            "record_id": f"R{len(papers) + 1:04d}",
            "title": get_field("TI", "T1", "CT"),
            "authors": "; ".join(authors),
            "year": year_match.group() if year_match else "",
            "journal": get_field("JO", "JF", "T2", "JA"),
            "doi": get_field("DO"),
            "pmid": get_field("PM"),
            "abstract": get_field("AB", "N2"),
            "source": "RIS"
        })

    for line in content.splitlines():
        match = re.match(r"^([A-Z0-9]{2})\s{2}-\s?(.*)$", line)

        if match:
            tag, value = match.groups()

            if tag == "TY":
                if fields:
                    save_record()
                    fields = {}

            elif tag == "ER":
                save_record()
                fields = {}
                current_field = None
                continue

            current_field = tag
            fields.setdefault(tag, []).append(value.strip())

        elif line.strip() and current_field:
            fields[current_field][-1] += " " + line.strip()

    if fields:
        save_record()

    return pd.DataFrame(papers, columns=COLUMNS)