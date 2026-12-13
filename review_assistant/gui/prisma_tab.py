"""PRISMA tab: enter the counts and show the PRISMA 2020 flow diagram inside the app."""
from tkinter import filedialog, messagebox

import customtkinter as ctk
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg

from review_assistant.prisma_counts import (
    complete_prisma_counts,
    format_named_counts,
    parse_named_counts,
    prefill_from_session,
)
from review_assistant.reviewer_tools import make_prisma_figure, validate_prisma_counts

NUMBER_FIELDS = {
    "registers": "Records from registers",
    "duplicates_removed": "Duplicates removed",
    "automation_removed": "Removed by automation tools",
    "other_removed": "Removed before screening for other reasons",
    "records_excluded": "Excluded at title/abstract screening",
    "reports_not_retrieved": "Full texts not retrieved",
    "full_text_excluded": "Excluded after reading full text",
}
OTHER_FIELDS = {
    "identified": "Other methods: records identified",
    "not_retrieved": "Other methods: reports not retrieved",
    "excluded": "Other methods: reports excluded",
}


class PrismaTab:
    """Lets the user check the PRISMA numbers, draws the diagram, and saves it."""

    def __init__(self, parent: ctk.CTkFrame, session) -> None:
        self.session = session
        self.figure = None
        self.canvas: FigureCanvasTkAgg | None = None
        self.entries: dict[str, ctk.CTkEntry] = {}
        self.other_entries: dict[str, ctk.CTkEntry] = {}

        left = ctk.CTkScrollableFrame(parent, width=330)
        left.pack(side="left", fill="y", padx=(10, 5), pady=10)
        ctk.CTkLabel(left, text="PRISMA numbers", font=ctk.CTkFont(size=15, weight="bold")
                     ).pack(anchor="w", padx=12, pady=(12, 8))

        ctk.CTkLabel(left, text="Records from each database", anchor="w").pack(fill="x", padx=12)
        self.sources_entry = ctk.CTkEntry(left, width=290, placeholder_text="PubMed: 10; Scopus: 5")
        self.sources_entry.pack(anchor="w", padx=12, pady=(0, 8))

        for key, label in NUMBER_FIELDS.items():
            self.entries[key] = self._number_entry(left, label)

        ctk.CTkLabel(left, text="Full-text exclusion reasons (optional)", anchor="w").pack(fill="x", padx=12)
        self.reasons_entry = ctk.CTkEntry(left, width=290, placeholder_text="Wrong population: 1; Wrong outcome: 2")
        self.reasons_entry.pack(anchor="w", padx=12, pady=(0, 8))

        self.other_switch = ctk.CTkCheckBox(left, text="Add the 'other methods' arm\n(websites, citation searching)",
                                            command=self.toggle_other)
        self.other_switch.pack(anchor="w", padx=12, pady=(4, 6))
        self.other_frame = ctk.CTkFrame(left, fg_color="transparent")
        for key, label in OTHER_FIELDS.items():
            self.other_entries[key] = self._number_entry(self.other_frame, label)

        self.help = ctk.CTkLabel(left, text=("Excluded at screening is filled with the papers both reviewers "
                                             "excluded. Change it after you discuss disagreements."),
                                 wraplength=290, justify="left", text_color="gray55",
                                 font=ctk.CTkFont(size=11))
        self.help.pack(fill="x", padx=12, pady=(0, 10))

        self.buttons = ctk.CTkFrame(left, fg_color="transparent")
        self.buttons.pack(fill="x")
        ctk.CTkButton(self.buttons, text="Fill from this session", fg_color="gray40",
                      command=self.prefill).pack(fill="x", padx=12, pady=4)
        ctk.CTkButton(self.buttons, text="Draw diagram", command=self.draw).pack(fill="x", padx=12, pady=4)
        ctk.CTkButton(self.buttons, text="Save diagram (PNG / PDF)",
                      command=self.save).pack(fill="x", padx=12, pady=4)

        self.right = ctk.CTkFrame(parent)
        self.right.pack(side="left", fill="both", expand=True, padx=(5, 10), pady=10)
        self.placeholder = ctk.CTkLabel(self.right, text="Click Draw diagram to see the PRISMA flow here.",
                                        text_color="gray60")
        self.placeholder.pack(expand=True)

    @staticmethod
    def _number_entry(frame, label: str) -> ctk.CTkEntry:
        ctk.CTkLabel(frame, text=label, anchor="w").pack(fill="x", padx=12)
        entry = ctk.CTkEntry(frame, width=120)
        entry.pack(anchor="w", padx=12, pady=(0, 8))
        return entry

    def toggle_other(self) -> None:
        """Show or hide the three 'other methods' boxes."""
        if self.other_switch.get():
            self.other_frame.pack(fill="x", before=self.help)
        else:
            self.other_frame.pack_forget()

    def on_open(self) -> None:
        """Called when the user opens this tab: fill the numbers the first time."""
        if not self.sources_entry.get() and all(not entry.get() for entry in self.entries.values()):
            self.prefill()

    def prefill(self) -> None:
        """Put the numbers the app already knows into the boxes."""
        values = prefill_from_session(self.session.papers, self.session.clean_papers,
                                      self.session.screening_decisions)
        self.sources_entry.delete(0, "end")
        self.sources_entry.insert(0, format_named_counts(values["sources"]))
        for key in NUMBER_FIELDS:
            self.entries[key].delete(0, "end")
            self.entries[key].insert(0, str(values.get(key, 0)))
        self.reasons_entry.delete(0, "end")

    def read_counts(self) -> dict | None:
        """Read the boxes, work out the other counts and check they add up."""
        try:
            sources = parse_named_counts(self.sources_entry.get())
            reasons = parse_named_counts(self.reasons_entry.get())
        except ValueError as problem:
            messagebox.showerror("Check the names and numbers", str(problem))
            return None
        if not sources:
            messagebox.showerror("Check the numbers", "Enter the records from at least one database, "
                                                      "for example 'PubMed: 10'.")
            return None

        numbers = {}
        for key, label in NUMBER_FIELDS.items():
            text = self.entries[key].get().strip() or "0"
            if not text.isdigit():
                messagebox.showerror("Check the numbers", f"'{label}' must be a whole number (0 or more).")
                return None
            numbers[key] = int(text)

        other = None
        if self.other_switch.get():
            other = {}
            for key, label in OTHER_FIELDS.items():
                text = self.other_entries[key].get().strip() or "0"
                if not text.isdigit():
                    messagebox.showerror("Check the numbers", f"'{label}' must be a whole number (0 or more).")
                    return None
                other[key] = int(text)

        inputs = {
            "identified": sum(sources.values()) + numbers["registers"],
            **numbers,
            "sources": sources,
            "full_text_reasons": reasons,
            "other_methods": other,
        }
        self.session.prisma_inputs = inputs
        counts = complete_prisma_counts(**inputs)
        try:
            return validate_prisma_counts(counts)
        except ValueError as problem:
            messagebox.showerror("The numbers don't add up",
                                 f"{problem}.\n\nFor example, you can't exclude more papers than were screened.")
            return None

    def draw(self) -> None:
        """Draw the PRISMA 2020 diagram inside the app."""
        counts = self.read_counts()
        if counts is None:
            return
        self.session.prisma_counts = counts
        self.figure = make_prisma_figure(counts)

        self.placeholder.pack_forget()
        if self.canvas is not None:
            self.canvas.get_tk_widget().destroy()
        self.canvas = FigureCanvasTkAgg(self.figure, master=self.right)
        self.canvas.draw()
        self.canvas.get_tk_widget().pack(fill="both", expand=True)

    def save(self) -> None:
        """Save the current diagram as a PNG (300 dpi) or PDF file."""
        if self.figure is None:
            messagebox.showinfo("No diagram yet", "Click Draw diagram first.")
            return
        path = filedialog.asksaveasfilename(title="Save PRISMA diagram", defaultextension=".png",
                                            initialfile="prisma_diagram.png",
                                            filetypes=[("PNG image", "*.png"), ("PDF file", "*.pdf")])
        if not path:
            return
        try:
            self.figure.savefig(path, dpi=300, bbox_inches="tight")
        except OSError as error:
            messagebox.showerror("Could not save", str(error))
            return
        messagebox.showinfo("Saved", f"PRISMA diagram saved to:\n{path}")
