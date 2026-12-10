"""CSV Splitter: grote CSV-bestanden opsplitsen per waarde in een kolom."""

import os
import socket
import sys
import threading
import time
import urllib.request
import webbrowser
from importlib.metadata import version
from pathlib import Path

__version__ = version("csv-splitter")

STARTUP_TIMEOUT_S = 120


def _free_port() -> int:
    with socket.socket() as s:
        s.bind(("localhost", 0))
        return s.getsockname()[1]


def _open_browser_when_ready(url: str) -> None:
    deadline = time.monotonic() + STARTUP_TIMEOUT_S
    while time.monotonic() < deadline:
        try:
            urllib.request.urlopen(f"{url}/_stcore/health", timeout=1)
        except OSError:
            time.sleep(0.5)
            continue
        webbrowser.open(url)
        return


def main() -> None:
    if "--version" in sys.argv[1:]:
        print(__version__)
        return

    from streamlit.web import cli

    from csv_splitter.core import purge_stale_workdirs

    purge_stale_workdirs()
    port = int(os.environ.get("CSV_SPLITTER_PORT") or _free_port())
    url = f"http://localhost:{port}"
    if not os.environ.get("CSV_SPLITTER_NO_BROWSER"):
        threading.Thread(target=_open_browser_when_ready, args=(url,), daemon=True).start()
    print(f"CSV Splitter opent in je browser ({url}). Sluit dit venster om te stoppen.")

    sys.argv = [
        "streamlit",
        "run",
        str(Path(__file__).with_name("app.py")),
        "--server.headless=true",
        "--server.address=localhost",
        f"--server.port={port}",
        "--server.fileWatcherType=none",
        "--browser.gatherUsageStats=false",
        "--global.developmentMode=false",
        "--client.toolbarMode=minimal",
        "--theme.base=light",
    ]
    sys.exit(cli.main())
