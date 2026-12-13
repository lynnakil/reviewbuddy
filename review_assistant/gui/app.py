"""Main window of ReviewBuddy."""
from dataclasses import dataclass, field

import customtkinter as ctk
import pandas as pd

from review_assistant.app_settings import load_app_settings
from review_assistant.gui.agreement_tab import AgreementTab
from review_assistant.gui.duplicates_tab import DuplicatesTab
from review_assistant.gui.export_tab import ExportTab
from review_assistant.gui.import_tab import ImportTab
from review_assistant.gui.prisma_tab import PrismaTab

TAB_NAMES = ["Import", "Duplicates", "Agreement", "PRISMA", "Export"]


@dataclass
class SessionState:
    """Data shared by all tabs during one session."""

    papers: pd.DataFrame | None = None        
    matches: pd.DataFrame | None = None       
    clean_papers: pd.DataFrame | None = None  
    files_loaded: list[str] = field(default_factory=list)
    duplicates_removed: int = 0                
    review_decisions: list[dict] = field(default_factory=list)  
    screening_decisions: pd.DataFrame | None = None  
    agreement: dict | None = None                    
    prisma_counts: dict | None = None                
    settings: dict = field(default_factory=dict)     
    file_sources: dict[str, str] = field(default_factory=dict)   
    screening_files: dict[int, str] = field(default_factory=dict)  
    prisma_inputs: dict | None = None               


class App(ctk.CTk):
    """The main application window, with one tab per step."""

    def __init__(self) -> None:
        super().__init__()
        self.title("ReviewBuddy")
        self.geometry("1000x650")
        self.session = SessionState(settings=load_app_settings())  

        self.tabs = ctk.CTkTabview(self, command=self.on_tab_change)
        self.tabs.pack(fill="both", expand=True, padx=12, pady=12)

        for name in TAB_NAMES:
            self.tabs.add(name)

        self.import_tab = ImportTab(self.tabs.tab("Import"), self.session)
        self.duplicates_tab = DuplicatesTab(self.tabs.tab("Duplicates"), self.session)
        self.agreement_tab = AgreementTab(self.tabs.tab("Agreement"), self.session)
        self.prisma_tab = PrismaTab(self.tabs.tab("PRISMA"), self.session)
        self.export_tab = ExportTab(self.tabs.tab("Export"), self.session)

        self.lift()
        self.attributes("-topmost", True)
        self.after(500, lambda: self.attributes("-topmost", False))

    def on_tab_change(self) -> None:
        """Refresh a tab's summary when the user opens it."""
        if self.tabs.get() == "Export":
            self.export_tab.refresh()
        elif self.tabs.get() == "PRISMA":
            self.prisma_tab.on_open()


def main() -> None:
    """Start the app."""
    app = App()
    app.mainloop()


if __name__ == "__main__":
    main()