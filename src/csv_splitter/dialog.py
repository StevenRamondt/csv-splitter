"""Toont het Windows-kiesvenster in een eigen proces en print het gekozen pad.

Een eigen proces is nodig omdat Streamlit scripts niet in de hoofdthread draait,
en Tk alleen betrouwbaar werkt in de hoofdthread.
"""

import os
import subprocess
import sys


def choose_file() -> str | None:
    """Open het kiesvenster; geeft het pad terug, of None als er niets gekozen is."""
    flags = subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0
    result = subprocess.run(
        [sys.executable, "-m", "csv_splitter.dialog"],
        capture_output=True,
        text=True,
        encoding="utf-8",
        creationflags=flags,
    )
    if result.returncode != 0:
        raise RuntimeError(result.stderr.strip())
    return result.stdout.strip() or None


def _show_dialog() -> None:
    import tkinter as tk
    from tkinter import filedialog

    root = tk.Tk()
    root.withdraw()
    root.attributes("-topmost", True)
    path = filedialog.askopenfilename(
        title="Kies een CSV-bestand",
        filetypes=[("CSV- en tekstbestanden", "*.csv *.txt *.tsv"), ("Alle bestanden", "*.*")],
    )
    root.destroy()
    sys.stdout.reconfigure(encoding="utf-8")
    print(path or "")


if __name__ == "__main__":
    _show_dialog()
