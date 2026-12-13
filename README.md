# ReviewBuddy

ReviewBuddy is a desktop application that takes care of the repetitive groundwork of a systematic review. It merges search results from PubMed, Scopus, Web of Science and any RIS export, removes duplicate records, measures how well two screeners agree, and produces a PRISMA 2020 flow diagram. It runs entirely offline, so no data ever leaves your computer, and it requires no programming.

![Duplicates tab](docs/screenshots/02_duplicates.png)

## What it does

- **Imports** exports from PubMed (`.nbib`), Scopus (`.csv`), Web of Science (`.txt`) and RIS (`.ris`) into a single table.
- **Finds duplicates** across databases, fast enough for tens of thousands of records. Exact matches are removed automatically, uncertain pairs are shown side by side so you can decide, and the similarity thresholds can be adjusted.
- **Measures reviewer agreement** with Cohen's kappa (with a 95% confidence interval), PABAK and Gwet's AC1, and lists the papers two screeners disagreed on.
- **Draws the PRISMA 2020 diagram** in the official template layout, filling in most of the counts from your session.
- **Exports** the final paper list and a complete session report, so every result can be traced and reproduced.

## Installation

You need Python 3.10 or later with Tkinter, which is included in the standard python.org and Anaconda installers.

```bash
pip install reviewbuddy
```

Standalone apps for Windows and macOS (no Python needed) are attached to each [GitHub release](https://github.com/lynnakil/reviewbuddy/releases). On macOS the app is not signed, so the first time, right-click it and choose **Open**.

If you want to work on the code itself:

```bash
git clone https://github.com/lynnakil/reviewbuddy.git
cd reviewbuddy
pip install -e ".[dev]"
```

## Using the app

Start the application with:

```bash
reviewbuddy
```

(`python -m review_assistant` also works; `review_assistant` is the name of the Python package inside ReviewBuddy.)

The window is organised in five tabs that follow the order of a review:

| Tab | What happens there |
|---|---|
| **Import** | Load one or more database exports. Files that are empty or in the wrong format are rejected with a clear message. |
| **Duplicates** | Run the duplicate search. Certain duplicates are removed for you, and each uncertain pair is shown for a *Same* or *Different* decision. |
| **Agreement** | Create a screening sheet for two reviewers, then load their completed forms to see Cohen's kappa and their disagreements. |
| **PRISMA** | Review the counts, add the full-text figures, and draw the diagram. It can be saved as PNG or PDF. |
| **Export** | Save the deduplicated paper list (CSV) and the session report (JSON). |

| Import | Agreement | PRISMA |
|---|---|---|
| ![Import tab](docs/screenshots/01_import.png) | ![Agreement tab](docs/screenshots/03_agreement.png) | ![PRISMA tab](docs/screenshots/04_prisma.png) |

## Using it from Python

Every step is also available as a Python function. The example below uses the sample files included in this repository. For the agreement step, replace `reviewer_1.xlsx` and `reviewer_2.xlsx` with two completed screening forms.

```python
import pandas as pd

from review_assistant.importers import import_pubmed, import_scopus
from review_assistant.record_ids import assign_unique_ids
from review_assistant.duplicates import detect_duplicates, remove_confirmed_duplicates
from review_assistant.exports import export_clean_csv
from review_assistant.screening_forms import read_reviewer_decisions, combine_reviewers
from review_assistant.reviewer_tools import calculate_agreement, draw_prisma_diagram
from review_assistant.prisma_counts import complete_prisma_counts

papers = assign_unique_ids(pd.concat(
    [import_pubmed("real_pubmed.nbib"), import_scopus("simulated_scopus.csv")],
    ignore_index=True))
matches = detect_duplicates(papers)
clean, removed = remove_confirmed_duplicates(papers, matches)
export_clean_csv(clean, "clean_papers.csv")

decisions = combine_reviewers(read_reviewer_decisions("reviewer_1.xlsx"),
                              read_reviewer_decisions("reviewer_2.xlsx"))
agreement = calculate_agreement(decisions)
print(round(agreement["cohens_kappa"], 2))

counts = complete_prisma_counts(identified=len(papers), duplicates_removed=removed,
                                records_excluded=1, reports_not_retrieved=3,
                                full_text_excluded=1)
draw_prisma_diagram(counts, "prisma.png")
```

With the sample files, this imports 15 records, removes 5 duplicates and leaves 10 papers for screening.

## Reproducibility

Your settings, including the random seed (2026 by default), are stored in `~/.reviewbuddy/settings.json` and reloaded every time the app starts. The session report records the files that were loaded, the settings, every count, all duplicate pairs and decisions, the reviewer agreement, the PRISMA counts, and the exact Python and package versions used. Everything needed to reproduce the paper is in the `reproduce/` folder: both case studies and the usability study, with their data, scripts and outputs. To recompute the numbers reported in the paper, run:

```bash
python reproduce/reproduce_case_studies.py
```

## Sample data

- `real_pubmed.nbib` contains 10 real PubMed records.
- `simulated_scopus.csv` contains 5 Scopus-style copies of those records, created to test duplicate detection.
- `pubmed_sample.nbib`, `scopus_sample.csv` and `wos_sample.txt` are very small made-up files for trying each importer.

PubMed records are courtesy of the U.S. National Library of Medicine and are shared under the [NLM terms and conditions](https://www.nlm.nih.gov/databases/download/terms_and_conditions.html); their abstracts remain the copyright of the original publishers. OpenAlex records in case study 1 are released under [CC0](https://help.openalex.org/hc/en-us/articles/24396686889751). The simulated and made-up files were created by the authors and are covered by the MIT License.

## Tests

```bash
python -m pytest tests
```

The test suite also runs automatically on Windows and Linux for every push to the repository.

## Project structure

```
review_assistant/              core functions, independent of the interface
review_assistant/gui/          the desktop application, one file per tab
tests/                         automated tests
reproduce/                     case studies, usability study and scripts that reproduce the paper
paper/                         SoftwareX manuscript (LaTeX source and PDF)
```

## Citation

Archived on Zenodo: version 1.1.0 [10.5281/zenodo.25157876](https://doi.org/10.5281/zenodo.25157876); version 1.0.0 [10.5281/zenodo.24985254](https://doi.org/10.5281/zenodo.24985254). Citation details are in `CITATION.cff`.

## License

Released under the MIT License. See `LICENSE`.

## Authors

Lynn Akil, Angelina El Zaghir and Ghida El Bizri, Lebanese American University.
