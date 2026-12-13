# User guide

This guide walks through a complete session in Systematic Review Assistant, from loading search results to saving the final report. Each section matches one tab of the app, and the tabs are meant to be used in order from left to right.

## Starting the app

After installing the package (see the README), open a terminal and run:

```bash
python -m review_assistant
```


## 1. Import

Export your search results from each database, then load them here.

| Database | Export format | Button |
|---|---|---|
| PubMed | MEDLINE / `.nbib` (or `.txt`) | **Load PubMed file** |
| Scopus | CSV | **Load Scopus file** |
| Web of Science | Tab-delimited `.txt` | **Load Web of Science file** |
| Any database or reference manager | RIS (`.ris`) | **Load RIS file** |

You can load several files, including more than one from the same database. All records are combined into one table, each record gets an ID (R000001, R000002, ...), and the line above the table shows how many came from each source.

If a file is empty or is not a real export from that database, the app rejects it and tells you why, so a wrong file never ends up in your data. **Clear all** removes everything and lets you start again. Loading new files resets the later steps, since their results would no longer match.

## 2. Duplicates

Before searching you can change the two title-similarity thresholds (0–100) next to the button: **Review threshold** (default 80) and **Likely threshold** (default 95). They are saved and reused the next time you open the app, and recorded in the session report.

Click **Find duplicates**. The search runs in the background with a progress bar, so the window stays responsive even with thousands of records.

The app only compares records that could plausibly match (same DOI or PubMed ID, or similar title words), which keeps large searches fast. It compares DOIs, PubMed IDs, titles, publication years (allowing a difference of one year, for e-pub versus print) and first authors (surname and first initial), and sorts every match into one of these groups:

- **Confirmed duplicate**: removed automatically.
- **Likely duplicate**, **Uncertain** or **Identifier conflict**: shown to you for a decision.

For each pair, the two records appear side by side with their title similarity. Choose **Same paper (remove right)** if they are the same study, or **Different papers (keep both)** if they are not. The next pair appears straight away. When none are left, the summary shows how many records were imported, how many were removed automatically, how many pairs you decided, and how many papers remain.

## 3. Agreement

This tab compares the title and abstract screening of two independent reviewers.

1. Click **Create screening sheet (Excel)**. The app saves a workbook listing the papers left after duplicate removal, with one tab for each reviewer.
2. Send the workbook to both reviewers. Reviewer 1 fills in the *Reviewer 1* tab and Reviewer 2 the *Reviewer 2* tab, writing **include** or **exclude** for every paper. They should not see each other's answers.
3. Click **Load Reviewer 1 file** and **Load Reviewer 2 file** to load the completed workbooks.

As soon as both are loaded, the app shows:

- **Cohen's kappa**, with a plain-language label (for example, *substantial agreement*) and its 95% confidence interval
- **PABAK** and **Gwet's AC1**, two agreement measures that are less misleading than kappa when almost all papers are included or almost all excluded
- the number and percentage of papers they agreed on, and the agreement expected by chance
- a table of the papers they disagreed on, so they can discuss them

The app also accepts the team's one-person screening form (a sheet with a *Record ID* column and a *Your decision* column). Capital letters and extra spaces in the decisions don't matter. If a decision is missing, or the two forms list different papers, the app says exactly which records are affected.

## 4. PRISMA

When you open this tab, the app fills in the numbers it already knows:

| Field | Filled in from |
|---|---|
| Records from each database (for example `PubMed: 10; Scopus: 5`) | the Import tab |
| Records from registers | entered by you (0 by default) |
| Duplicates removed | the Duplicates tab |
| Removed by automation tools, removed for other reasons | entered by you (0 by default) |
| Excluded at title/abstract screening | the papers both reviewers excluded |
| Full texts not retrieved | entered by you |
| Excluded after reading full text, with optional reasons (`Wrong population: 1; Wrong outcome: 2`) | entered by you |

Tick **Add the 'other methods' arm** if you also found studies through websites, organisations or citation searching, and enter those counts.

Adjust any number if needed, for example after the reviewers resolve their disagreements, then click **Draw diagram**. The app works out the remaining counts (records screened, reports sought, reports assessed, studies included), checks that they add up, and draws the diagram inside the window in the layout of the official PRISMA 2020 template, with removed and excluded records in boxes to the side. If the numbers are impossible, such as excluding more papers than were screened, it explains the problem instead of drawing.

**Save diagram (PNG / PDF)** saves the figure for your paper (PNG at 300 dpi). **Fill from this session** restores the automatic values.

## 5. Export

The top of the tab summarises the session. Two buttons save the results:

- **Save clean paper list (CSV)**: the papers left after removing duplicates, ready for screening or for a reference manager.
- **Save session report (JSON)**: a complete record of the session. It includes the files loaded, the settings and random seed, every count, all duplicate pairs and your decisions, the reviewer agreement and screening decisions, the PRISMA counts, and the Python and package versions used. Keep this file with your review so the process can be checked and repeated.

## Settings

Settings, including the random seed, are saved in `~/.systematic_review_assistant/settings.json`, created the first time the app runs. They are reloaded automatically in every session. To start fresh, delete this file and it will be recreated with the defaults.

## Troubleshooting

| Problem | What to do |
|---|---|
| The window doesn't appear | Check the Dock or press Cmd + Tab; it may be behind another window. |
| "Wrong file?" when importing | Make sure you used the button for the right database and the file is an export, not a PDF or a different format. |
| "Forms cannot be compared" | Both reviewers must screen the same list of papers and give a decision for every one. |
| "The numbers don't add up" | Check the PRISMA fields; each stage can't exclude more papers than reached it. |
| The duplicate search takes a while | This is normal for large searches. The progress bar keeps moving, and the window stays usable. |
