# Case Study 1: Independent Deduplication Evaluation Using ASySD Datasets

## 1. Objective

This case study evaluates the accuracy and computational scalability of the Systematic Review Assistant using publicly available bibliographic datasets from the Automated Systematic Search Deduplicator (ASySD) evaluation repository.

## 2. Datasets

Two publicly available datasets were obtained from the ASySD OSF repository:

| Dataset | Number of records | Purpose |
|---|---:|---|
| Diabetes | 1,845 | Deduplication accuracy evaluation |
| Depression | 79,880 | Runtime and scalability evaluation |

The Diabetes dataset contains 584 unique publication groups and 1,261 redundant copies.

## 3. Methodology

The bibliographic records were converted into the application's standardized format. Titles, authors, publication years and DOIs were extracted and normalized before duplicate detection.

The updated deduplication algorithm incorporates:

- Candidate filtering using identifiers, author-year indexing and title similarity bounds.
- Author comparison using surname and first initial.
- Publication year tolerance of ±1 year.
- Configurable similarity thresholds of 80% and 95%.
- Automatic removal restricted to confirmed duplicates.
- Manual review of likely duplicates, uncertain duplicates and identifier conflicts.

Accuracy was evaluated using the group-based approach, which assesses the number of records retained within each reference publication group rather than requiring algorithms to retain the same individual copy.

ASySD's recorded predictions and the original human reviewer decisions were evaluated using the same approach.

## 4. Accuracy Results

The Systematic Review Assistant identified 3,143 candidate pairs:

| Classification | Number of pairs |
|---|---:|
| Confirmed duplicate | 1,586 |
| Likely duplicate | 838 |
| Identifier conflict – review | 664 |
| Uncertain | 55 |

Automatic deduplication removed 859 records, leaving 986 records.

### Performance Comparison

| Metric | Systematic Review Assistant | ASySD | Human reviewers |
|---|---:|---:|---:|
| True positives | 859 | 1,259 | 893 |
| False positives | 0 | 0 | 3 |
| False negatives | 402 | 2 | 368 |
| True negatives | 584 | 584 | 581 |
| Precision | 1.0000 | 1.0000 | 0.9967 |
| Recall | 0.6812 | 0.9984 | 0.7082 |
| Specificity | 1.0000 | 1.0000 | 0.9949 |
| F1-score | 0.8104 | 0.9992 | 0.8280 |

The Systematic Review Assistant achieved 100% precision and specificity under the group-based evaluation, preserving at least one record from every reference publication group. However, its recall was substantially lower than that of ASySD.

The conservative automatic removal policy contributes to this trade-off, as potentially ambiguous matches are reserved for manual review. The potential improvement following manual review was not measured.

## 5. Runtime and Scalability

The Depression dataset was randomly ordered using a fixed random seed of 2026. Nested subsets of 1,000, 5,000 and 20,000 records were selected for runtime benchmarking.

Execution time was measured using Python's `time.perf_counter()`.

### Experimental Environment

All runtime experiments were conducted locally using
the following hardware and software configuration:

- Processor: 13th Gen Intel Core i7-13700H
- Physical CPU cores: 14
- Logical processors: 20
- RAM: 16 GB (15.72 GB reported)
- Operating system: Windows
- Python version: 3.13.3
- pandas version: 3.1.2
- RapidFuzz version: 3.14.7
- Environment: Python virtual environment (.venv)

| Records | Candidate pairs | Records removed | Detection time (s) | Total runtime (s) |
|---:|---:|---:|---:|---:|
| 1,000 | 1 | 0 | 0.5095 | 0.5134 |
| 5,000 | 22 | 10 | 15.6108 | 15.6196 |
| 20,000 | 327 | 159 | 209.4146 | 209.4498 |

The algorithm successfully processed 20,000 bibliographic records in approximately 3.49 minutes.

Although candidate filtering reduces unnecessary similarity calculations, the observed runtime growth indicates that further optimization is needed for substantially larger datasets.

## 6. Limitations

- Accuracy was evaluated on one public dataset, while scalability was evaluated using a second dataset.
- ASySD's recorded predictions were used rather than independently executing its implementation.
- A direct runtime comparison against ASySD was not conducted.
- Each runtime measurement was performed once.
- Random record sampling may separate duplicate copies into different subsets.
- Missing metadata and inconsistent author formatting may affect duplicate detection.
- The accuracy results represent automatic deduplication before manual review.
- Candidate filtering retains approximately quadratic worst-case computational complexity.

## 7. Conclusion

The independent evaluation demonstrates that the Systematic Review Assistant provides conservative automatic deduplication while preserving unique publications in the evaluated Diabetes dataset.

Compared with ASySD, the application achieved equivalent precision but considerably lower recall. The scalability experiments also demonstrated successful processing of up to 20,000 real bibliographic records, while identifying opportunities for further computational optimization.

Future improvements should focus on increasing recall without compromising publication preservation and improving performance on larger bibliographic datasets.

## 8. Reproducibility

The evaluation and benchmarking scripts are provided in the project repository:

- `evaluate_asysd.py`
- `benchmark_asysd.py`
- `asysd_evaluation_results.csv`
- `benchmark_results.csv`

The original datasets can be obtained from the public ASySD evaluation repository and placed in the `case_study_1/asysd_data/` directory.

Dataset source: https://osf.io/2b8uq/
