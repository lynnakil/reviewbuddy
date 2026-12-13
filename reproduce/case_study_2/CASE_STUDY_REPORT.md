# Case Study 2: Two-reviewer pilot screening and partial full-text assessment

## Scope

This is a pilot screening exercise using the small record set supplied with Member 1's duplicate-detection demonstration. It is not a completed systematic review of two independently searched databases. The example contained 10 PubMed records and 5 simulated Scopus-like records derived from PubMed metadata; five duplicates were removed, leaving 10 unique records.

## Screening question and rules

Among the supplied records, which are original clinical-health studies that use or evaluate artificial intelligence, machine learning, deep learning, or natural-language processing (NLP) for detection, diagnosis, prediction, or monitoring?

- **Include:** original empirical research using human or clinical-health data and an explicit AI/ML/DL/NLP method for a healthcare detection, diagnosis, prediction, or monitoring task.
- **Exclude:** review articles; records without an explicit AI/ML/DL/NLP method; or work outside clinical health.
- **If unclear at title/abstract stage:** retain for full-text screening and record the reason.

These rules were selected for this software pilot from the supplied sample records. They are not a prespecified systematic-review protocol.

## Title/abstract screening and agreement

Two completed forms were compared by record ID. The reviewers assessed titles and abstracts independently.

| Measure | Result |
|---|---:|
| Records screened | 10 |
| Reviewer 1: include / exclude | 8 / 2 |
| Reviewer 2: include / exclude | 9 / 1 |
| Matching decisions | 9 of 10 (90%) |
| Expected agreement by chance | 0.74 |
| Cohen's kappa | 0.615 |
| Different decisions | P0010 |

Both reviewers excluded P0006 as a review article. They disagreed on P0010. Reviewer 1 excluded it because machine learning identified attributes rather than directly detecting or predicting cancer; Reviewer 2 retained it for full-text checking. Their original decisions are preserved in the workbook and paired screening table.

## Full-text work completed

I located and assessed the full text for P0001, P0002, P0003, P0007, P0008, and P0010. Five provisionally meet the pilot inclusion rule: P0001, P0002, P0003, P0007, and P0008.

After reading P0010, I provisionally adjudicated it as **exclude** under the pilot rule. Its full text uses machine learning to select cancer-associated genes and microorganisms and examine their correlations. It does not develop or evaluate a clinical detection, diagnosis, prediction, or monitoring model. This resolves the title/abstract disagreement for this pilot. The independent reviewer choices remain unchanged and visible in the original screening record.

Full texts could not be retrieved for P0004, P0005, or P0009. Their available abstracts describe potentially relevant clinical prediction or detection studies, so they remain **pending**, not final inclusions. The record-by-record decisions and reasons are in `full_text_assessment.csv`; online links and access notes are in `FULL_TEXT_LINKS.md`.

## Interim flow counts

| Stage | Count | Status |
|---|---:|---|
| Records identified | 15 | 10 PubMed + 5 simulated Scopus-like rows |
| Duplicates removed | 5 | From Member 1's controlled demo |
| Records screened at title/abstract | 10 | Unique records |
| Title/abstract exclusions | 1 | P0006 excluded by both reviewers |
| Reports sought for full text | 9 | Eight shared includes plus P0010 carried forward to resolve disagreement |
| Reports not retrieved | 3 | P0004, P0005, P0009 |
| Full-text reports assessed | 6 | P0001, P0002, P0003, P0007, P0008, P0010 |
| Full-text exclusions | 1 | P0010: no clinical detection/diagnosis/prediction/monitoring model under the pilot rule |
| Provisionally eligible full texts | 5 | P0001, P0002, P0003, P0007, P0008 |
| Final included studies | Pending | Three full texts remain unavailable and could change the count |

The updated flow diagram is still interim, not a final PRISMA flow, because three papers were not retrieved and their full-text eligibility is unknown. The source sample is also a software test set rather than a real systematic database search.

## Limitations

- The records were selected for a software demonstration, not retrieved through a documented systematic search.
- Five duplicate-source records were simulated rather than exported from a second database.
- The pilot screening rules were not prespecified from a finalized review protocol.
- Three potentially relevant reports were unavailable as full text; their eligibility is pending.
- This exercise measures agreement on this 10-record pilot sample only. It does not establish general reviewer agreement or software effectiveness.
