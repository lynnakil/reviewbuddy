"""Counts that describe what happened in a session (used by the Export tab and PRISMA)."""
import pandas as pd


def summarize_session(
    papers: pd.DataFrame,
    clean_papers: pd.DataFrame,
    duplicates_removed: int,
    review_decisions: list[dict],
) -> dict[str, int]:
    """Return the main counts of the session.

    papers: all imported records
    clean_papers: records left after removing duplicates
    duplicates_removed: sure duplicates removed automatically
    review_decisions: the user's same/different choices
    """
    removed_by_user = sum(1 for d in review_decisions if d["decision"] == "same")
    return {
        "imported": len(papers),
        "removed_automatically": duplicates_removed,
        "pairs_decided_by_user": len(review_decisions),
        "removed_by_user": removed_by_user,
        "papers_left": len(clean_papers),
    }


def report_extras(
    agreement: dict | None,
    screening_decisions: pd.DataFrame | None,
    prisma_counts: dict | None,
    run_info: dict,
) -> dict:
    """Extra sections for the session report: agreement, PRISMA and software details."""
    extras: dict = {"run_information": run_info}
    if agreement is not None:
        extras["reviewer_agreement"] = {
            key: (None if pd.isna(value) else round(float(value), 4))
            if isinstance(value, float) else value
            for key, value in agreement.items()
        }
    if screening_decisions is not None:
        extras["screening_decisions"] = screening_decisions[
            ["record_id", "reviewer_1", "reviewer_2"]].to_dict(orient="records")
    if prisma_counts is not None:
        extras["prisma_counts"] = prisma_counts
    return extras