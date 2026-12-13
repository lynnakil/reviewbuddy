"""Agreement tab: compare two reviewers' screening forms with Cohen's kappa."""
from pathlib import Path
from tkinter import filedialog, messagebox, ttk

import customtkinter as ctk

from review_assistant.reviewer_tools import calculate_agreement, make_reviewer_sheets
from review_assistant.screening_forms import (
    combine_reviewers,
    interpret_kappa,
    read_reviewer_decisions,
)

EXCEL_TYPES = [("Excel file", "*.xlsx")]


class AgreementTab:
    """Creates screening sheets, loads two filled forms and shows their agreement."""

    def __init__(self, parent: ctk.CTkFrame, session) -> None:
        self.session = session
        self.forms = {1: None, 2: None}   
        self.form_labels = {}

        step1 = ctk.CTkFrame(parent, fg_color="transparent")
        step1.pack(fill="x", padx=10, pady=(10, 0))
        ctk.CTkLabel(step1, text="1. Give each reviewer the screening sheet:",
                     font=ctk.CTkFont(weight="bold")).pack(side="left", padx=5)
        ctk.CTkButton(step1, text="Create screening sheet (Excel)",
                      command=self.create_sheet).pack(side="left", padx=10)

        step2 = ctk.CTkFrame(parent, fg_color="transparent")
        step2.pack(fill="x", padx=10, pady=(12, 0))
        ctk.CTkLabel(step2, text="2. Load the filled forms:",
                     font=ctk.CTkFont(weight="bold")).pack(side="left", padx=5)
        for reviewer in (1, 2):
            ctk.CTkButton(step2, text=f"Load Reviewer {reviewer} file",
                          command=lambda r=reviewer: self.load_form(r)).pack(side="left", padx=(10, 4))
            label = ctk.CTkLabel(step2, text="not loaded", text_color="gray60")
            label.pack(side="left", padx=(0, 10))
            self.form_labels[reviewer] = label

        self.result = ctk.CTkLabel(parent, text="", anchor="w", justify="left",
                                   font=ctk.CTkFont(size=15))
        self.result.pack(fill="x", padx=15, pady=(18, 6))

        ctk.CTkLabel(parent, text="Papers the reviewers disagreed on (discuss these):",
                     anchor="w").pack(fill="x", padx=15)
        frame = ctk.CTkFrame(parent)
        frame.pack(fill="both", expand=True, padx=10, pady=(4, 10))
        columns = {"record_id": 90, "title": 560, "reviewer_1": 110, "reviewer_2": 110}
        self.table = ttk.Treeview(frame, columns=list(columns), show="headings", height=8)
        for column, width in columns.items():
            self.table.heading(column, text=column.replace("_", " ").title())
            self.table.column(column, width=width, anchor="w")
        self.table.pack(fill="both", expand=True)

    def create_sheet(self) -> None:
        """Save a workbook with one tab per reviewer, listing the papers left after duplicates."""
        papers = self.session.clean_papers
        if papers is None:
            messagebox.showinfo("No papers yet", "Run Find duplicates in the Duplicates tab first.")
            return
        path = filedialog.asksaveasfilename(title="Save screening sheet", defaultextension=".xlsx",
                                            initialfile="screening_sheet.xlsx", filetypes=EXCEL_TYPES)
        if not path:
            return
        try:
            make_reviewer_sheets(papers, path)
        except (OSError, ValueError) as error:
            messagebox.showerror("Could not create sheet", str(error))
            return
        messagebox.showinfo("Sheet created",
                            f"Saved {len(papers)} papers to {Path(path).name}.\n\n"
                            "Send it to both reviewers. Reviewer 1 fills the 'Reviewer 1' tab and "
                            "Reviewer 2 the 'Reviewer 2' tab, without looking at each other's answers.")

    def load_form(self, reviewer: int) -> None:
        """Read one reviewer's filled form."""
        path = filedialog.askopenfilename(title=f"Choose Reviewer {reviewer}'s filled form",
                                          filetypes=EXCEL_TYPES)
        if not path:
            return
        try:
            self.forms[reviewer] = read_reviewer_decisions(path, reviewer=reviewer)
        except Exception as error:
            messagebox.showerror("Could not read form", f"{Path(path).name}\n\n{error}")
            return
        self.session.screening_files[reviewer] = path
        count = len(self.forms[reviewer])
        self.form_labels[reviewer].configure(text=f"{Path(path).name} ({count} papers)",
                                               text_color=("gray20", "gray85"))
        if self.forms[1] is not None and self.forms[2] is not None:
            self.calculate()

    def calculate(self) -> None:
        """Combine both forms and show kappa with Member 2's calculate_agreement."""
        try:
            combined = combine_reviewers(self.forms[1], self.forms[2])
            result = calculate_agreement(combined)
        except ValueError as problem:
            messagebox.showerror("Forms cannot be compared", str(problem))
            self.result.configure(text="")
            return

        self.session.screening_decisions = combined
        self.session.agreement = result

        agreed = result["records"] - len(result["disagreement_record_ids"])
        self.result.configure(text=(
            f"Cohen's kappa: {result['cohens_kappa']:.2f}  ({interpret_kappa(result['cohens_kappa'])})  ·  "
            f"95% CI {result['kappa_ci_low']:.2f} to {result['kappa_ci_high']:.2f}\n"
            f"PABAK: {result['pabak']:.2f}  ·  Gwet's AC1: {result['gwet_ac1']:.2f}\n"
            f"Agreed on {agreed} of {result['records']} papers ({result['percent_agreement']:.0f}%)  ·  "
            f"agreement expected by chance: {result['expected_agreement'] * 100:.0f}%"))

        self.table.delete(*self.table.get_children())
        disagreements = combined[combined["record_id"].isin(result["disagreement_record_ids"])]
        for _, row in disagreements.iterrows():
            self.table.insert("", "end", values=[row["record_id"], row["title"],
                                                 row["reviewer_1"], row["reviewer_2"]])