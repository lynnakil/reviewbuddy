# Changelog

## 1.1.0 - 2026-12-13

- Renamed to **ReviewBuddy** (previously Systematic Review Assistant). Install with `pip install reviewbuddy` and start with `reviewbuddy`. The Python package is still imported as `review_assistant`.
- RIS import.
- Faster duplicate detection: records are compared only within candidate blocks (DOI, PMID, title tokens) instead of all pairs.
- Year tolerance of one year and author matching by surname and first initial.
- Similarity thresholds can be changed in the Duplicates tab and are saved with the settings.
- Reviewer agreement adds a 95% confidence interval for kappa, PABAK and Gwet's AC1.
- PRISMA diagram redrawn in the official PRISMA 2020 layout: records per database and register, records removed before screening by reason, full-text exclusion reasons, and an optional "other methods" arm.
- Tests run on Windows, Linux and macOS.
- Case study 1 re-run on the public ASySD benchmark datasets; user study extended to 17 participants.

## 1.0.0 - 2026-12-08

- Desktop app with five tabs: Import, Duplicates, Agreement, PRISMA and Export.
- Duplicate search runs in the background; uncertain pairs are reviewed side by side.
- Screening sheets for two reviewers, form reader, Cohen's kappa and disagreement list.
- PRISMA 2020 diagram drawn inside the app and saved as PNG or PDF.
- Session report (JSON) with settings, seed, package versions, agreement and PRISMA counts.
- Session export as a Python script that replays every step.
- Saved settings and global random seed.
- File checks that reject empty or wrong exports.
- `systematic-review-assistant` command to start the app; standalone builds for Windows and macOS.
- README, user guide and case studies.

## 0.2.0 - 2026-12-02

- Add independent reviewer sheet generation and two-reviewer Cohen's kappa.
- Add reproducible settings and run provenance helpers.
- Add validated PRISMA flow counts and optional diagram rendering.
- Add release metadata, citation metadata, CI workflow, and Member 2 study materials.

## 0.1.0

- Initial package for publication import, duplicate detection, and exports.
