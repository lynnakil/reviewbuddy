"""Reviewer agreement, reproducibility settings, and PRISMA flow helpers.

Core functions use pandas; PRISMA rendering imports matplotlib lazily.
"""

from __future__ import annotations

import json
import math
import platform
import random
from datetime import datetime, timezone
from pathlib import Path
from importlib import metadata

import pandas as pd

VALID_DECISIONS = {"include", "exclude"}


def make_reviewer_sheets(records: pd.DataFrame, output: str | Path) -> Path:
    """Write one independent Excel worksheet per reviewer.

    ``records`` must contain stable ``record_id`` values. The workbook keeps
    the same paper identifiers on both sheets and separate decision cells.
    """
    required = {"record_id", "title"}
    missing = required - set(records.columns)
    if missing:
        raise ValueError(f"Missing required record columns: {sorted(missing)}")
    if records["record_id"].isna().any() or records["record_id"].duplicated().any():
        raise ValueError("record_id values must be present and unique")
    columns = [c for c in ["record_id", "title", "authors", "year", "abstract"] if c in records]
    sheet = records[columns].copy()
    sheet["decision (include/exclude)"] = ""
    sheet["notes"] = ""
    path = Path(output)
    path.parent.mkdir(parents=True, exist_ok=True)
    with pd.ExcelWriter(path, engine="openpyxl") as writer:
        sheet.to_excel(writer, sheet_name="Reviewer 1", index=False)
        sheet.to_excel(writer, sheet_name="Reviewer 2", index=False)
    return path


def calculate_agreement(decisions: pd.DataFrame) -> dict:
    """Calculate Cohen's kappa and percent agreement for two reviewers.

    Every record must have exactly one binary include/exclude decision from
    both reviewers. Missing or non-binary decisions are rejected.
    """
    required = {"record_id", "reviewer_1", "reviewer_2"}
    missing = required - set(decisions.columns)
    if missing:
        raise ValueError(f"Missing reviewer columns: {sorted(missing)}")
    if decisions.empty:
        raise ValueError("At least one reviewed record is required")
    if decisions["record_id"].isna().any() or decisions["record_id"].duplicated().any():
        raise ValueError("Each record_id must occur exactly once")
    clean = decisions[["reviewer_1", "reviewer_2"]].apply(
        lambda col: col.astype("string").str.strip().str.lower()
    )
    if clean.isna().any().any() or (clean == "").any().any():
        raise ValueError("Every record needs two completed reviewer decisions")
    invalid = set(clean.stack().tolist()) - VALID_DECISIONS
    if invalid:
        raise ValueError(f"Decisions must be include or exclude; found: {sorted(invalid)}")

    a, b = clean["reviewer_1"], clean["reviewer_2"]
    n = len(clean)
    observed = float((a == b).mean())
    labels = ("include", "exclude")
    expected = sum(float((a == label).mean()) * float((b == label).mean()) for label in labels)
    if expected == 1.0:
        kappa = 1.0 if observed == 1.0 else float("nan")
    else:
        kappa = (observed - expected) / (1.0 - expected)
    disagreements = decisions.loc[a.ne(b), "record_id"].astype(str).tolist()
    ci_low, ci_high = kappa_confidence_interval(observed, expected, n)
    return {
        "records": n,
        "observed_agreement": observed,
        "percent_agreement": observed * 100.0,
        "expected_agreement": expected,
        "cohens_kappa": kappa,
        "kappa_ci_low": ci_low,
        "kappa_ci_high": ci_high,
        "pabak": prevalence_adjusted_kappa(observed),
        "gwet_ac1": gwet_ac1(observed, float((a == "include").mean()), float((b == "include").mean())),
        "disagreement_record_ids": disagreements,
    }


def kappa_confidence_interval(observed: float, expected: float, n: int,
                              z: float = 1.96) -> tuple[float, float]:
    """Approximate 95% confidence interval for Cohen's kappa.

    Uses Cohen's (1960) large-sample standard error
    sqrt(p_o (1 - p_o) / (n (1 - p_e)^2)); the limits are clipped to [-1, 1].
    With few records the interval is wide, which is itself informative.
    """
    if n < 1 or expected >= 1.0:
        return float("nan"), float("nan")
    kappa = (observed - expected) / (1.0 - expected)
    se = math.sqrt(observed * (1.0 - observed) / (n * (1.0 - expected) ** 2))
    return max(-1.0, kappa - z * se), min(1.0, kappa + z * se)


def prevalence_adjusted_kappa(observed: float) -> float:
    """Prevalence- and bias-adjusted kappa (PABAK) for two categories: 2 p_o - 1 (Byrt et al., 1993)."""
    return 2.0 * observed - 1.0


def gwet_ac1(observed: float, include_rate_1: float, include_rate_2: float) -> float:
    """Gwet's AC1 for two reviewers and two categories (Gwet, 2008).

    Chance agreement is 2 q (1 - q), where q is the mean share of 'include'
    decisions. AC1 is less affected than kappa when nearly all records fall
    in one category (the kappa paradox).
    """
    q = (include_rate_1 + include_rate_2) / 2.0
    chance = 2.0 * q * (1.0 - q)
    if chance >= 1.0:
        return float("nan")
    return (observed - chance) / (1.0 - chance)


def save_settings(settings: dict, filepath: str | Path) -> Path:
    """Save run settings as stable, human-readable JSON."""
    path = Path(filepath)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(settings, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    return path


def load_settings(filepath: str | Path) -> dict:
    """Load JSON settings and apply a saved random seed when provided."""
    settings = json.loads(Path(filepath).read_text(encoding="utf-8"))
    seed = settings.get("random_seed")
    if seed is not None:
        random.seed(int(seed))
    return settings


def run_metadata(package_version: str, settings: dict, input_files: list[str]) -> dict:
    """Return provenance to include in the exported session report."""
    dependencies = {}
    for name in ("pandas", "rapidfuzz", "openpyxl", "matplotlib"):
        try:
            dependencies[name] = metadata.version(name)
        except metadata.PackageNotFoundError:
            dependencies[name] = None
    return {
        "package_version": package_version,
        "python_version": platform.python_version(),
        "platform": platform.platform(),
        "dependency_versions": dependencies,
        "random_seed": settings.get("random_seed"),
        "settings": settings,
        "input_files": list(input_files),
        "recorded_at_utc": datetime.now(timezone.utc).isoformat(),
    }


PRISMA_REQUIRED = (
    "identified", "duplicates_removed", "screened", "records_excluded",
    "reports_sought", "reports_not_retrieved", "reports_assessed",
    "full_text_excluded", "studies_included",
)
PRISMA_OPTIONAL_NUMBERS = ("registers", "automation_removed", "other_removed")


def validate_prisma_counts(counts: dict) -> dict:
    """Check the PRISMA 2020 arithmetic and return the normalised counts.

    Required: identified, duplicates_removed, screened, records_excluded,
    reports_sought, reports_not_retrieved, reports_assessed,
    full_text_excluded, studies_included.

    Optional (PRISMA 2020 template):
    - sources: {database name: records}; registers: records from registers.
      When sources are given, identified must equal their sum plus registers.
    - automation_removed, other_removed: records removed before screening
      besides duplicates.
    - full_text_reasons: {reason: reports} that add up to full_text_excluded.
    - other_methods: {"identified", "not_retrieved", "excluded"} for the
      "other methods" arm (websites, organisations, citation searching).
      Studies from this arm are added to studies_included.
    """
    missing = set(PRISMA_REQUIRED) - set(counts)
    if missing:
        raise ValueError(f"Missing PRISMA counts: {sorted(missing)}")
    result = {key: int(counts[key]) for key in PRISMA_REQUIRED}
    for key in PRISMA_OPTIONAL_NUMBERS:
        result[key] = int(counts.get(key) or 0)
    sources = {str(k): int(v) for k, v in (counts.get("sources") or {}).items()}
    reasons = {str(k): int(v) for k, v in (counts.get("full_text_reasons") or {}).items()}
    other = counts.get("other_methods") or None
    numbers = list(result.values()) + list(sources.values()) + list(reasons.values())
    if other:
        other = {key: int(other.get(key) or 0) for key in ("identified", "not_retrieved", "excluded")}
        numbers += list(other.values())
    if any(value < 0 for value in numbers):
        raise ValueError("PRISMA counts cannot be negative")

    if sources and sum(sources.values()) + result["registers"] != result["identified"]:
        raise ValueError("identified must equal the records from all databases plus registers")
    removed = result["duplicates_removed"] + result["automation_removed"] + result["other_removed"]
    if result["screened"] != result["identified"] - removed:
        raise ValueError("screened must equal identified minus the records removed before screening")
    if result["records_excluded"] > result["screened"]:
        raise ValueError("records_excluded cannot exceed screened")
    if result["reports_sought"] != result["screened"] - result["records_excluded"]:
        raise ValueError("reports_sought must equal screened minus records_excluded")
    if result["reports_assessed"] != result["reports_sought"] - result["reports_not_retrieved"]:
        raise ValueError("reports_assessed must equal reports_sought minus reports_not_retrieved")
    if reasons and sum(reasons.values()) != result["full_text_excluded"]:
        raise ValueError("the full-text exclusion reasons must add up to full_text_excluded")

    from_databases = result["reports_assessed"] - result["full_text_excluded"]
    from_other = 0
    if other:
        assessed_other = other["identified"] - other["not_retrieved"]
        if assessed_other < 0 or other["excluded"] > assessed_other:
            raise ValueError("other-methods counts don't add up")
        other["sought"] = other["identified"]
        other["assessed"] = assessed_other
        from_other = assessed_other - other["excluded"]
        other["included"] = from_other
    if result["studies_included"] != from_databases + from_other:
        raise ValueError("studies_included must equal reports_assessed minus full_text_excluded "
                         "(plus studies from other methods)")
    result["sources"] = sources
    result["full_text_reasons"] = reasons
    result["other_methods"] = other
    return result


def _box_lines(*lines: str) -> str:
    return "\n".join(lines)


def make_prisma_figure(counts: dict, figsize: tuple[float, float] | None = None):
    """Build the PRISMA 2020 flow diagram and return it as a matplotlib Figure.

    The layout follows the official PRISMA 2020 template for new systematic
    reviews (Page et al., 2021, Fig. 1): phase labels on the left, the main
    flow in the first column, records removed or excluded in boxes to the
    right, and an optional "other methods" arm. The GUI shows the figure
    inside the app (FigureCanvasTkAgg).
    """
    v = validate_prisma_counts(counts)
    try:
        from matplotlib.figure import Figure
        from matplotlib.patches import Rectangle
    except ImportError as exc:
        raise ImportError("Install matplotlib to render the PRISMA figure") from exc

    other = v["other_methods"]
    width = 20.8 if other else 11.0
    fig = Figure(figsize=figsize or ((15, 9.5) if other else (9.5, 9.5)))
    ax = fig.add_subplot()
    ax.set_xlim(0, width)
    ax.set_ylim(0, 14)
    ax.axis("off")

    edge, phase_fill = "#333333", "#c6d9f1"

    def box(x: float, y: float, w: float, h: float, text: str, fill: str = "white",
            bold: bool = False, align: str = "left") -> None:
        ax.add_patch(Rectangle((x - w / 2, y - h / 2), w, h, facecolor=fill, edgecolor=edge, lw=1))
        tx = x - w / 2 + 0.18 if align == "left" else x
        ax.text(tx, y, text, ha=align, va="center", fontsize=8.2,
                weight="bold" if bold else "normal", linespacing=1.35)

    def arrow(x1: float, y1: float, x2: float, y2: float) -> None:
        ax.annotate("", xy=(x2, y2), xytext=(x1, y1),
                    arrowprops={"arrowstyle": "-|>", "color": edge, "lw": 1, "shrinkA": 0, "shrinkB": 0})

    def phase(y_top: float, y_bottom: float, label: str) -> None:
        ax.add_patch(Rectangle((0.1, y_bottom), 0.6, y_top - y_bottom, facecolor=phase_fill,
                               edgecolor=edge, lw=1))
        ax.text(0.4, (y_top + y_bottom) / 2, label, rotation=90, ha="center", va="center",
                fontsize=9, weight="bold")

    main_x, side_x, w = 3.5, 8.3, 4.5
    y_id, y_scr, y_sought, y_assess, y_incl = 10.9, 8.5, 6.6, 4.5, 1.5

    box((main_x + side_x) / 2, 13.25, side_x - main_x + w,
        0.7, "Identification of studies via databases and registers", fill="#f5c342", bold=True,
        align="center")
    phase(12.75, 9.6, "Identification")
    phase(9.45, 3.05, "Screening")
    phase(2.9, 0.4, "Included")

    database_lines = [f"  {name} (n = {n})" for name, n in v["sources"].items()] or \
                     [f"  Databases (n = {v['identified'] - v['registers']})"]
    box(main_x, y_id, w, 2.6, _box_lines("Records identified from:", *database_lines,
                                         f"  Registers (n = {v['registers']})"))
    box(side_x, y_id, w, 2.6, _box_lines(
        "Records removed before screening:",
        f"  Duplicate records removed (n = {v['duplicates_removed']})",
        f"  Records marked as ineligible by",
        f"  automation tools (n = {v['automation_removed']})",
        f"  Records removed for other reasons (n = {v['other_removed']})"))
    box(main_x, y_scr, w, 0.9, f"Records screened\n(n = {v['screened']})")
    box(side_x, y_scr, w, 0.9, f"Records excluded\n(n = {v['records_excluded']})")
    box(main_x, y_sought, w, 0.9, f"Reports sought for retrieval\n(n = {v['reports_sought']})")
    box(side_x, y_sought, w, 0.9, f"Reports not retrieved\n(n = {v['reports_not_retrieved']})")
    reason_lines = [f"  {reason} (n = {n})" for reason, n in v["full_text_reasons"].items()]
    assess_h = max(0.9, 0.45 + 0.3 * (len(reason_lines) + 1))
    box(main_x, y_assess, w, 0.9, f"Reports assessed for eligibility\n(n = {v['reports_assessed']})")
    box(side_x, y_assess, w, assess_h, _box_lines(
        f"Reports excluded (n = {v['full_text_excluded']})" + (":" if reason_lines else ""),
        *reason_lines))
    box(main_x, y_incl, w, 1.1, _box_lines(f"Studies included in review (n = {v['studies_included']})",
                                           f"Reports of included studies (n = {v['studies_included']})"))

    arrow(main_x, y_id - 1.3, main_x, y_scr + 0.45)
    arrow(main_x, y_scr - 0.45, main_x, y_sought + 0.45)
    arrow(main_x, y_sought - 0.45, main_x, y_assess + 0.45)
    arrow(main_x, y_assess - 0.45, main_x, y_incl + 0.55)
    for y in (y_id, y_scr, y_sought, y_assess):
        arrow(main_x + w / 2, y, side_x - w / 2, y)

    if other:
        o_main, o_side = 13.3, 18.1
        box((o_main + o_side) / 2, 13.25, o_side - o_main + w, 0.7,
            "Identification of studies via other methods", fill="#d9d9d9", bold=True, align="center")
        box(o_main, y_id, w, 2.6, _box_lines("Records identified from:",
                                             "  Websites, organisations,",
                                             "  citation searching, etc.",
                                             f"  (n = {other['identified']})"))
        box(o_main, y_sought, w, 0.9, f"Reports sought for retrieval\n(n = {other['sought']})")
        box(o_side, y_sought, w, 0.9, f"Reports not retrieved\n(n = {other['not_retrieved']})")
        box(o_main, y_assess, w, 0.9, f"Reports assessed for eligibility\n(n = {other['assessed']})")
        box(o_side, y_assess, w, 0.9, f"Reports excluded\n(n = {other['excluded']})")
        arrow(o_main, y_id - 1.3, o_main, y_sought + 0.45)
        arrow(o_main, y_sought - 0.45, o_main, y_assess + 0.45)
        arrow(o_main + w / 2, y_sought, o_side - w / 2, y_sought)
        arrow(o_main + w / 2, y_assess, o_side - w / 2, y_assess)
        ax.plot([o_main, o_main], [y_assess - 0.45, y_incl], color=edge, lw=1)
        arrow(o_main, y_incl, main_x + w / 2, y_incl)

    fig.subplots_adjust(left=0.01, right=0.99, top=0.99, bottom=0.01)
    return fig


def draw_prisma_diagram(counts: dict, filepath: str | Path) -> Path:
    """Save the PRISMA 2020 flow diagram as PNG (300 dpi) or PDF."""
    fig = make_prisma_figure(counts)
    path = Path(filepath)
    path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(path, dpi=300, bbox_inches="tight")
    return path