# Case Study 1 — Duplicate Detection Evaluation

## Objective
Evaluate the Systematic Review Assistant's ability to identify
duplicate research publications across PubMed and OpenAlex.

## Dataset
- PubMed records: 10
- OpenAlex records: 49
- Total unique input records: 59
- Labeled candidate pairs: 49

## Methodology
Ten PubMed publications were used to search OpenAlex by title.
Candidate pairs were verified using publication identifiers
and manual inspection of publication metadata.

Ground-truth labels:
- Duplicate pairs: 10
- Nonduplicate pairs: 39

The duplicate detection algorithm was evaluated against these
labels using precision, recall, and F1-score.

## Results
- True positives: 10
- False positives: 0
- False negatives: 0
- True negatives: 39
- Precision: 100.00%
- Recall: 100.00%
- F1-score: 100.00%

## Interpretation
The detector correctly identified all 10 duplicate pairs and
did not flag any of the 39 reviewed nonduplicate pairs.

These results demonstrate successful duplicate detection
on the selected evaluation dataset.

## Limitations
- Candidates were selected through title-based searches,
  rather than random sampling.
- All positive pairs shared matching DOI and PMID identifiers.
- Nonduplicate labels were established through metadata review,
  without full-text verification.
- OpenAlex evaluation records lacked author and year metadata.
- Performance on unseen datasets and difficult duplicate
  cases remains untested.

## Conclusion
The Systematic Review Assistant achieved 100% precision,
100% recall, and 100% F1-score on the selected 49-pair
evaluation dataset. Further evaluation with more diverse
records is recommended.
