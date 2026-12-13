# Reproducing the paper

Everything behind the numbers in the paper is in this folder. Run the commands from the repository folder after `pip install -e .`.

| Folder | What it contains | Command |
|---|---|---|
| `case_study_1/` | Deduplication benchmark on the ASySD datasets: accuracy, review- and likely-threshold sweeps, run time. The earlier 49-pair PubMed/OpenAlex identifier check is in `independent_evaluation/`. | `python reproduce/case_study_1/evaluate_asysd.py`<br>`python reproduce/case_study_1/threshold_sweep.py`<br>`python reproduce/case_study_1/likely_threshold_sweep.py`<br>`python reproduce/case_study_1/benchmark_asysd.py` |
| `case_study_2/` | Two-reviewer screening, agreement statistics and the PRISMA 2020 diagram | `python reproduce/reproduce_case_studies.py` |
| `user_study/` | Usability study results (participant codes only) and analysis | `python reproduce/user_study/analyze_study.py` |

The ASySD datasets are not stored here. Download them from the ASySD Open Science Framework project (https://osf.io/2b8uq/) and put the CSV files in `case_study_1/asysd_data/`.

`reproduce_case_studies.py` recomputes case study 2 and the identifier check without any download.
