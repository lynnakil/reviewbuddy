"""Import tab: load PubMed, Scopus and Web of Science exports."""
from pathlib import Path
from tkinter import filedialog, messagebox, ttk

import customtkinter as ctk
import pandas as pd

from review_assistant.file_checks import InvalidFileError, check_records
from review_assistant.importers import import_pubmed, import_scopus, import_wos, import_ris
from review_assistant.record_ids import assign_unique_ids
IMPORTERS = {
    "PubMed": (import_pubmed, [("PubMed export", ("*.nbib", "*.txt"))]),
    "Scopus": (import_scopus, [("Scopus export", "*.csv")]),
    "RIS": (import_ris, [("RIS export", "*.ris")]),
    "Web of Science": (import_wos, [("Web of Science export", "*.txt")]),
}

PREVIEW_COLUMNS = {"record_id": 80, "source": 110, "year": 60, "title": 480, "authors": 220}


class ImportTab:
    """Lets the user load database exports and preview the records."""

    def __init__(self, parent: ctk.CTkFrame, session) -> None:
        self.session = session
        self.loaded: dict[str, pd.DataFrame] = {}  
        self.sources: dict[str, str] = {}          
        bar = ctk.CTkFrame(parent, fg_color="transparent")
        bar.pack(fill="x", padx=10, pady=(10, 5))
        for source in IMPORTERS:
            ctk.CTkButton(bar, text=f"Load {source} file",
                          command=lambda s=source: self.load_file(s)).pack(side="left", padx=5)
        ctk.CTkButton(bar, text="Clear all", fg_color="gray40",
                      command=self.clear).pack(side="right", padx=5)

        self.status = ctk.CTkLabel(parent, text="No files loaded yet.", anchor="w")
        self.status.pack(fill="x", padx=15, pady=5)

        frame = ctk.CTkFrame(parent)
        frame.pack(fill="both", expand=True, padx=10, pady=(0, 10))
        self.table = ttk.Treeview(frame, columns=list(PREVIEW_COLUMNS), show="headings")
        for column, width in PREVIEW_COLUMNS.items():
            self.table.heading(column, text=column.replace("_", " ").title())
            self.table.column(column, width=width, anchor="w")
        scrollbar = ttk.Scrollbar(frame, orient="vertical", command=self.table.yview)
        self.table.configure(yscrollcommand=scrollbar.set)
        self.table.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")

    def load_file(self, source: str) -> None:
        """Ask for a file, import it with Member 1's function, and refresh the table."""
        importer, filetypes = IMPORTERS[source]
        path = filedialog.askopenfilename(title=f"Choose a {source} export",
                                          filetypes=filetypes + [("All files", "*.*")])
        if not path: 
            return

        try:
            records = check_records(importer(path), source)
        except InvalidFileError as problem:  
            messagebox.showerror("Wrong file?", f"{Path(path).name}\n\n{problem}")
            return
        except Exception as error:  
            messagebox.showerror("Could not read file",
                                 f"This file could not be read as a {source} export.\n\nDetails: {error}")
            return

        self.loaded[path] = records
        self.sources[path] = source
        self.update_session()

    def update_session(self) -> None:
        """Combine all loaded files, give each record a unique ID, and save it in the session."""
        papers = assign_unique_ids(pd.concat(self.loaded.values(), ignore_index=True))
        self.session.papers = papers
        self.session.files_loaded = list(self.loaded)
        self.session.file_sources = dict(self.sources)
        self.session.matches = None
        self.session.clean_papers = None
        self.show(papers)

    def show(self, papers: pd.DataFrame) -> None:
        """Fill the preview table and update the status line."""
        self.table.delete(*self.table.get_children())
        for _, row in papers[list(PREVIEW_COLUMNS)].iterrows():
            self.table.insert("", "end", values=list(row))

        per_source = papers["source"].value_counts()
        detail = " · ".join(f"{source}: {count}" for source, count in per_source.items())
        self.status.configure(
            text=f"{len(papers):,} records loaded from {len(self.loaded)} file(s)   ({detail})")

    def clear(self) -> None:
        """Remove all loaded files."""
        self.loaded.clear()
        self.sources.clear()
        self.session.file_sources = {}
        self.session.papers = None
        self.session.files_loaded = []
        self.session.matches = None
        self.session.clean_papers = None
        self.table.delete(*self.table.get_children())
        self.status.configure(text="No files loaded yet.")