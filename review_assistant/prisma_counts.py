"""Turn the numbers a user knows into the full set of PRISMA 2020 counts."""
import pandas as pd


def complete_prisma_counts(
    identified: int,
    duplicates_removed: int,
    records_excluded: int,
    reports_not_retrieved: int,
    full_text_excluded: int,
    *,
    sources: dict[str, int] | None = None,
    registers: int = 0,
    automation_removed: int = 0,
    other_removed: int = 0,
    full_text_reasons: dict[str, int] | None = None,
    other_methods: dict[str, int] | None = None,
) -> dict:
    """Work out the remaining PRISMA counts from the ones the user enters.

    screened = identified - records removed before screening
               (duplicates + automation tools + other reasons)
    reports sought = screened - records excluded
    reports assessed = reports sought - reports not retrieved
    studies included = reports assessed - full-text reports excluded
                       (+ studies found through other methods, if any)
    """
    screened = identified - duplicates_removed - automation_removed - other_removed
    reports_sought = screened - records_excluded
    reports_assessed = reports_sought - reports_not_retrieved
    included = reports_assessed - full_text_excluded

    other = None
    if other_methods:
        other = {key: int(other_methods.get(key) or 0)
                 for key in ("identified", "not_retrieved", "excluded")}
        assessed_other = other["identified"] - other["not_retrieved"]
        other.update(sought=other["identified"], assessed=assessed_other,
                     included=assessed_other - other["excluded"])
        included += other["included"]

    return {
        "identified": identified,
        "duplicates_removed": duplicates_removed,
        "screened": screened,
        "records_excluded": records_excluded,
        "reports_sought": reports_sought,
        "reports_not_retrieved": reports_not_retrieved,
        "reports_assessed": reports_assessed,
        "full_text_excluded": full_text_excluded,
        "studies_included": included,
        "registers": registers,
        "automation_removed": automation_removed,
        "other_removed": other_removed,
        "sources": dict(sources or {}),
        "full_text_reasons": dict(full_text_reasons or {}),
        "other_methods": other,
    }


def parse_named_counts(text: str) -> dict[str, int]:
    """Read 'PubMed: 10; Scopus: 5' (or one per line) into {'PubMed': 10, 'Scopus': 5}.

    An empty text gives an empty dict. Raises ValueError with a clear message
    if a part is not 'name: number'.
    """
    counts: dict[str, int] = {}
    for part in text.replace("\n", ";").split(";"):
        part = part.strip()
        if not part:
            continue
        name, separator, number = part.rpartition(":")
        if not separator or not name.strip() or not number.strip().isdigit():
            raise ValueError(f"'{part}' should look like 'name: number'.")
        counts[name.strip()] = counts.get(name.strip(), 0) + int(number.strip())
    return counts


def format_named_counts(counts: dict[str, int]) -> str:
    """The reverse of parse_named_counts: {'PubMed': 10} -> 'PubMed: 10'."""
    return "; ".join(f"{name}: {number}" for name, number in counts.items())


def prefill_from_session(
    papers: pd.DataFrame | None,
    clean_papers: pd.DataFrame | None,
    screening_decisions: pd.DataFrame | None,
) -> dict:
    """Suggest starting values from what the app already knows.

    Records per database come from the imported files. Records excluded is
    suggested as the papers both reviewers excluded; the user should adjust
    it after discussing disagreements.
    """
    identified = 0 if papers is None else len(papers)
    remaining = identified if clean_papers is None else len(clean_papers)
    sources: dict[str, int] = {}
    if papers is not None and "source" in papers:
        sources = {str(k): int(v) for k, v in papers["source"].value_counts(sort=False).items()}
    excluded = 0
    if screening_decisions is not None:
        both_exclude = (screening_decisions["reviewer_1"] == "exclude") & \
                       (screening_decisions["reviewer_2"] == "exclude")
        excluded = int(both_exclude.sum())
    return {
        "identified": identified,
        "sources": sources,
        "registers": 0,
        "duplicates_removed": identified - remaining,
        "automation_removed": 0,
        "other_removed": 0,
        "records_excluded": excluded,
        "reports_not_retrieved": 0,
        "full_text_excluded": 0,
        "full_text_reasons": {},
    }
