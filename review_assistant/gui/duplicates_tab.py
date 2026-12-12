"""Duplicates tab: find duplicate papers and let the user decide uncertain pairs."""
import threading
import time
from tkinter import messagebox

import customtkinter as ctk
import pandas as pd

from review_assistant.duplicates import (
    apply_review_decision,
    detect_duplicates,
    remove_confirmed_duplicates,
)
from review_assistant.app_settings import parse_thresholds, save_app_settings
from review_assistant.review_queue import pairs_needing_review

def plural(count: int, word: str) -> str:
    """'1 pair', '2 pairs'."""
    return f"{count} {word}" + ("" if count == 1 else "s")


DETAIL_FIELDS = ["title", "authors", "year", "journal", "doi", "pmid", "source", "record_id"]


class DuplicatesTab:
    """Runs duplicate detection in the background, then shows pairs to review."""

    def __init__(self, parent: ctk.CTkFrame, session) -> None:
        self.session = session
        self.parent = parent
        self.thread: threading.Thread | None = None
        self.result: tuple | None = None
        self.error: Exception | None = None
        self.started_at = 0.0
        self.decided: set[tuple[str, str]] = set()
        self.current_pair: tuple[str, str] | None = None

        bar = ctk.CTkFrame(parent, fg_color="transparent")
        bar.pack(fill="x", padx=10, pady=(10, 5))
        settings = self.session.settings
        ctk.CTkLabel(bar, text="Review threshold:").pack(side="left", padx=(5, 2))
        self.review_entry = ctk.CTkEntry(bar, width=50)
        self.review_entry.insert(0, str(settings["title_similarity_review"]))
        self.review_entry.pack(side="left", padx=(0, 10))
        ctk.CTkLabel(bar, text="Likely threshold:").pack(side="left", padx=(5, 2))
        self.likely_entry = ctk.CTkEntry(bar, width=50)
        self.likely_entry.insert(0, str(settings["title_similarity_likely"]))
        self.likely_entry.pack(side="left", padx=(0, 10))
        self.find_button = ctk.CTkButton(bar, text="Find duplicates", command=self.start_search)
        self.find_button.pack(side="left", padx=5)
        self.progress = ctk.CTkProgressBar(bar, mode="indeterminate", width=250)
        self.progress.pack(side="left", padx=15)
        self.progress.set(0)
        self.status = ctk.CTkLabel(parent, text="Load files in the Import tab, then click Find duplicates.",
                                   anchor="w", justify="left")
        self.status.pack(fill="x", padx=15, pady=5)

        self.pair_label = ctk.CTkLabel(parent, text="", font=ctk.CTkFont(weight="bold"), anchor="w")
        self.pair_label.pack(fill="x", padx=15, pady=(10, 0))
        cards = ctk.CTkFrame(parent, fg_color="transparent")
        cards.pack(fill="both", expand=True, padx=10, pady=5)
        self.left_card = ctk.CTkTextbox(cards, wrap="word")
        self.right_card = ctk.CTkTextbox(cards, wrap="word")
        self.left_card.pack(side="left", fill="both", expand=True, padx=5)
        self.right_card.pack(side="left", fill="both", expand=True, padx=5)

        buttons = ctk.CTkFrame(parent, fg_color="transparent")
        buttons.pack(fill="x", padx=10, pady=(0, 10))
        self.same_button = ctk.CTkButton(buttons, text="Same paper (remove right)",
                                         command=lambda: self.decide("same"))
        self.different_button = ctk.CTkButton(buttons, text="Different papers (keep both)",
                                              command=lambda: self.decide("different"))
        self.same_button.pack(side="left", padx=5)
        self.different_button.pack(side="left", padx=5)
        self.set_review_buttons(False)

    def start_search(self) -> None:
        """Start duplicate detection without freezing the window."""
        if self.session.papers is None:
            messagebox.showinfo("No papers yet", "Load at least one file in the Import tab first.")
            return

        try:
            review, likely = parse_thresholds(self.review_entry.get(), self.likely_entry.get())
        except ValueError as error:
            messagebox.showerror("Check the thresholds", str(error))
            return
        self.session.settings["title_similarity_review"] = review
        self.session.settings["title_similarity_likely"] = likely
        save_app_settings(self.session.settings)

        self.find_button.configure(state="disabled")
        self.set_review_buttons(False)
        self.clear_cards()
        self.result, self.error = None, None
        self.started_at = time.time()
        self.progress.configure(mode="indeterminate")
        self.progress.start()

        papers = self.session.papers.copy()
        self.thread = threading.Thread(target=self.run_detection, args=(papers,), daemon=True)
        self.thread.start()
        self.parent.after(200, self.check_progress)

    def run_detection(self, papers: pd.DataFrame) -> None:
        """Runs in the background thread. Never touch the window from here."""
        try:
            matches = detect_duplicates(
                papers, settings=self.session.settings
            )
            clean_papers, removed = remove_confirmed_duplicates(papers, matches)
            self.result = (matches, clean_papers, removed)
        except Exception as error:
            self.error = error

    def check_progress(self) -> None:
        """Called every 200 ms by the window to see if the background work is done."""
        if self.thread is not None and self.thread.is_alive():
            seconds = int(time.time() - self.started_at)
            self.status.configure(text=f"Searching for duplicates… {seconds} s")
            self.parent.after(200, self.check_progress)
            return

        self.progress.stop()
        self.progress.configure(mode="determinate")
        self.progress.set(1)
        self.find_button.configure(state="normal")

        if self.error is not None:
            messagebox.showerror("Duplicate search failed", str(self.error))
            self.status.configure(text="Duplicate search failed.")
            return

        matches, clean_papers, removed = self.result
        self.session.matches = matches
        self.session.clean_papers = clean_papers
        self.session.duplicates_removed = removed
        self.session.review_decisions = []
        self.decided = set()
        self.show_next_pair()

    def show_next_pair(self) -> None:
        """Show the next pair that needs a decision, or a summary if none are left."""
        pending = pairs_needing_review(self.session.matches, self.session.clean_papers, self.decided)
        total_papers = len(self.session.papers)
        remaining = len(self.session.clean_papers)
        summary = (f"{total_papers:,} papers · {self.session.duplicates_removed} sure duplicates removed "
                   f"automatically · {plural(len(self.session.review_decisions), 'pair')} decided by you · "
                   f"{remaining:,} papers left")

        if pending.empty:
            self.status.configure(text=summary + "\nAll pairs are reviewed. You can go to the next tab.")
            self.pair_label.configure(text="")
            self.clear_cards()
            self.set_review_buttons(False)
            self.current_pair = None
            return

        pair = pending.iloc[0]
        self.current_pair = (pair["paper1"], pair["paper2"])
        self.status.configure(text=summary + f"\n{plural(len(pending), 'pair')} still need your decision.")
        self.pair_label.configure(
            text=f"{pair['status']}  ·  title similarity {pair['similarity']}%")
        self.fill_card(self.left_card, pair["paper1"])
        self.fill_card(self.right_card, pair["paper2"])
        self.set_review_buttons(True)

    def decide(self, decision: str) -> None:
        """Apply the user's decision with Member 1's function, then move on."""
        if self.current_pair is None:
            return
        if self.session.matches is None: 
            messagebox.showinfo("Files changed", "The loaded files changed. Click Find duplicates again.")
            self.current_pair = None
            self.clear_cards()
            self.set_review_buttons(False)
            return
        paper1, paper2 = self.current_pair
        try:
            self.session.clean_papers = apply_review_decision(
                self.session.clean_papers, paper1, paper2, decision)
        except ValueError as problem:
            messagebox.showerror("Could not apply decision", str(problem))
        self.decided.add(self.current_pair)
        self.session.review_decisions.append(
            {"paper1": paper1, "paper2": paper2, "decision": decision})
        self.show_next_pair()

    def fill_card(self, card: ctk.CTkTextbox, record_id: str) -> None:
        """Write one paper's details into a text box."""
        paper = self.session.papers.set_index("record_id").loc[record_id]
        lines = [f"{field.upper()}: {record_id if field == 'record_id' else paper.get(field, '')}"
                 for field in DETAIL_FIELDS]
        card.configure(state="normal")
        card.delete("1.0", "end")
        card.insert("1.0", "\n\n".join(lines))
        card.configure(state="disabled")

    def clear_cards(self) -> None:
        for card in (self.left_card, self.right_card):
            card.configure(state="normal")
            card.delete("1.0", "end")
            card.configure(state="disabled")

    def set_review_buttons(self, enabled: bool) -> None:
        state = "normal" if enabled else "disabled"
        self.same_button.configure(state=state)
        self.different_button.configure(state=state)