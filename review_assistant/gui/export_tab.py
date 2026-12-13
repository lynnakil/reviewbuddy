"""Export tab: save the clean paper list and the session report."""
from importlib import metadata
from pathlib import Path
from tkinter import filedialog, messagebox

import customtkinter as ctk

from review_assistant.exports import export_clean_csv, export_session_json
from review_assistant.review_queue import pairs_needing_review
from review_assistant.reviewer_tools import run_metadata
from review_assistant.script_export import build_session_script
from review_assistant.session_summary import report_extras, summarize_session


def package_version() -> str:
    """Installed version of our package, e.g. '1.1.0'."""
    try:
        return metadata.version("reviewbuddy")
    except metadata.PackageNotFoundError:
        from review_assistant import __version__
        return __version__


class ExportTab:
    """Shows a summary of the session and saves the results to files."""

    def __init__(self, parent: ctk.CTkFrame, session) -> None:
        self.session = session

        self.summary = ctk.CTkLabel(parent, text="", anchor="w", justify="left")
        self.summary.pack(fill="x", padx=15, pady=(15, 10))

        buttons = ctk.CTkFrame(parent, fg_color="transparent")
        buttons.pack(fill="x", padx=10, pady=5)
        ctk.CTkButton(buttons, text="Save clean paper list (CSV)",
                      command=self.save_csv).pack(side="left", padx=5)
        ctk.CTkButton(buttons, text="Save session report (JSON)",
                      command=self.save_report).pack(side="left", padx=5)
        ctk.CTkButton(buttons, text="Save as Python script",
                      command=self.save_script).pack(side="left", padx=5)

        self.message = ctk.CTkLabel(parent, text="", anchor="w", text_color=("gray35", "gray70"))
        self.message.pack(fill="x", padx=15, pady=10)

        self.refresh()

    def ready(self) -> bool:
        """True once duplicates have been searched; shows a message otherwise."""
        if self.session.clean_papers is None:
            messagebox.showinfo("Nothing to export yet",
                                "Load files in the Import tab and click Find duplicates first.")
            return False
        return True

    def counts(self) -> dict[str, int]:
        return summarize_session(self.session.papers, self.session.clean_papers,
                                 self.session.duplicates_removed, self.session.review_decisions)

    def refresh(self) -> None:
        """Update the summary. Called each time the user opens this tab."""
        self.message.configure(text="")
        if self.session.clean_papers is None:
            self.summary.configure(text="Nothing to export yet.\n"
                                        "Load files in the Import tab, then run Find duplicates.")
            return
        c = self.counts()
        self.summary.configure(text=(
            f"{c['imported']:,} imported  ·  {c['removed_automatically']} removed automatically  ·  "
            f"{c['pairs_decided_by_user']} pair{'' if c['pairs_decided_by_user'] == 1 else 's'} decided by you ({c['removed_by_user']} removed)  ·  "
            f"{c['papers_left']:,} papers left"))

    def save_csv(self) -> None:
        """Save the papers left after duplicate removal."""
        if not self.ready():
            return
        path = filedialog.asksaveasfilename(title="Save clean paper list", defaultextension=".csv",
                                            initialfile="clean_papers.csv",
                                            filetypes=[("CSV file", "*.csv")])
        if not path:
            return
        try:
            export_clean_csv(self.session.clean_papers, path)
        except OSError as error:
            messagebox.showerror("Could not save file", str(error))
            return
        self.message.configure(text=f"Saved {len(self.session.clean_papers):,} papers to {Path(path).name}")

    def save_report(self) -> None:
        """Save a JSON record of everything done in this session."""
        if not self.ready():
            return
        path = filedialog.asksaveasfilename(title="Save session report", defaultextension=".json",
                                            initialfile="session_report.json",
                                            filetypes=[("JSON file", "*.json")])
        if not path:
            return

        decided = {(d["paper1"], d["paper2"]) for d in self.session.review_decisions}
        pending = pairs_needing_review(self.session.matches, self.session.clean_papers, decided)
        file_names = [Path(f).name for f in self.session.files_loaded]  # no personal folder paths
        run_info = run_metadata(package_version(), self.session.settings, file_names)
        extras = report_extras(self.session.agreement, self.session.screening_decisions,
                               self.session.prisma_counts, run_info)
        try:
            export_session_json(
                filepath=path,
                files_loaded=file_names,
                settings=self.session.settings,
                counts=self.counts(),
                duplicate_matches=self.session.matches,
                pending_review=pending.to_dict(orient="records"),
                review_decisions=self.session.review_decisions,
                extra=extras,
            )
        except OSError as error:
            messagebox.showerror("Could not save file", str(error))
            return

        note = f"  ({len(pending)} pairs still not reviewed)" if len(pending) else ""
        self.message.configure(text=f"Saved session report to {Path(path).name}{note}")

    def save_script(self) -> None:
        """Save a Python script that repeats this session's steps without the app."""
        if not self.ready():
            return
        imports = [(self.session.file_sources[path], path) for path in self.session.files_loaded]
        both_forms = len(self.session.screening_files) == 2 and self.session.agreement is not None
        script = build_session_script(
            imports=imports,
            review_decisions=self.session.review_decisions,
            screening_files=self.session.screening_files if both_forms else None,
            prisma_inputs=self.session.prisma_inputs,
            settings=self.session.settings,
            version=package_version(),
        )
        path = filedialog.asksaveasfilename(title="Save session as a Python script", defaultextension=".py",
                                            initialfile="replay_session.py",
                                            filetypes=[("Python script", "*.py")])
        if not path:
            return
        try:
            Path(path).write_text(script, encoding="utf-8")
        except OSError as error:
            messagebox.showerror("Could not save file", str(error))
            return
        self.message.configure(text=f"Saved {Path(path).name}. Run it with: python {Path(path).name}")