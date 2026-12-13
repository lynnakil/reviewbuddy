"""Write a session as a Python script that repeats every step without the app."""
from datetime import datetime, timezone

IMPORTERS = {
    "PubMed": "import_pubmed",
    "Scopus": "import_scopus",
    "RIS": "import_ris",
    "Web of Science": "import_wos",
}


def build_session_script(
    imports: list[tuple[str, str]],
    review_decisions: list[dict],
    screening_files: dict[int, str] | None,
    prisma_inputs: dict[str, int] | None,
    settings: dict,
    version: str,
) -> str:
    """Return the text of a Python script that replays the session.

    imports: (database, file path) in the order the files were loaded
    review_decisions: the user's same/different choices on duplicate pairs
    screening_files: reviewer number -> filled screening form, if loaded
    prisma_inputs: the PRISMA numbers entered in the app, if drawn
    """
    if not imports:
        raise ValueError("No files were imported, so there is nothing to export.")
    unknown = sorted({source for source, _ in imports} - set(IMPORTERS))
    if unknown:
        raise ValueError(f"Unknown database: {', '.join(unknown)}")

    stamp = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    used = sorted({IMPORTERS[source] for source, _ in imports})
    lines = [
        f'"""Replay of a Systematic Review Assistant session (version {version}, {stamp}).',
        "",
        "Run it with:  python this_file.py",
        "If the input files have moved, update their paths below.",
        '"""',
        "import random",
        "",
        "import pandas as pd",
        "",
        "from review_assistant.duplicates import (apply_review_decision, detect_duplicates,",
        "                                         remove_confirmed_duplicates)",
        "from review_assistant.exports import export_clean_csv",
        "from review_assistant.file_checks import check_records",
        f"from review_assistant.importers import {', '.join(used)}",
        "from review_assistant.record_ids import assign_unique_ids",
    ]
    if screening_files:
        lines += [
            "from review_assistant.reviewer_tools import calculate_agreement",
            "from review_assistant.screening_forms import combine_reviewers, read_reviewer_decisions",
        ]
    if prisma_inputs:
        lines += [
            "from review_assistant.prisma_counts import complete_prisma_counts",
            "from review_assistant.reviewer_tools import draw_prisma_diagram",
        ]

    lines += ["", f"random.seed({int(settings.get('random_seed', 0))})", "", "files = ["]
    lines += [f"    ({IMPORTERS[source]}, {path!r}, {source!r})," for source, path in imports]
    lines += [
        "]",
        "papers = assign_unique_ids(pd.concat(",
        "    [check_records(importer(path), source) for importer, path, source in files],",
        "    ignore_index=True))",
        "",
        f"settings = {settings!r}",
        "matches = detect_duplicates(papers, settings=settings)",
        "clean, removed = remove_confirmed_duplicates(papers, matches)",
    ]
    if review_decisions:
        lines += ["", "decisions = ["]
        lines += [f"    ({d['paper1']!r}, {d['paper2']!r}, {d['decision']!r})," for d in review_decisions]
        lines += [
            "]",
            "for paper1, paper2, decision in decisions:",
            "    clean = apply_review_decision(clean, paper1, paper2, decision)",
        ]
    lines += [
        "",
        'export_clean_csv(clean, "clean_papers.csv")',
        'print(f"{len(papers)} imported, {removed} removed automatically, {len(clean)} papers left")',
    ]
    if screening_files:
        lines += [
            "",
            "screening = combine_reviewers(",
            f"    read_reviewer_decisions({screening_files[1]!r}, reviewer=1),",
            f"    read_reviewer_decisions({screening_files[2]!r}, reviewer=2))",
            "agreement = calculate_agreement(screening)",
            'print(f"Cohen\'s kappa: {agreement[\'cohens_kappa\']:.2f} '
            '(95% CI {agreement[\'kappa_ci_low\']:.2f} to {agreement[\'kappa_ci_high\']:.2f}), '
            'PABAK {agreement[\'pabak\']:.2f}, Gwet\'s AC1 {agreement[\'gwet_ac1\']:.2f}, '
            '{agreement[\'percent_agreement\']:.0f}% agreement")',
        ]
    if prisma_inputs:
        arguments = ", ".join(f"{key}={value!r}" for key, value in prisma_inputs.items())
        lines += [
            "",
            f"counts = complete_prisma_counts({arguments})",
            'draw_prisma_diagram(counts, "prisma_diagram.png")',
            'print("PRISMA diagram saved to prisma_diagram.png")',
        ]
    return "\n".join(lines) + "\n"