"""Opens a downloaded file in its default desktop app (PowerPoint, Word, etc.).

Only meaningful when file-genie is running on the same machine as the browser —
i.e. local development. Once deployed as a hosted website, the Streamlit server
runs on a different machine than the visitor's browser, so this has no effect
there; downloading and opening manually is the only option in that case.
"""
from __future__ import annotations

import os
import subprocess
import sys
import tempfile
from pathlib import Path

CACHE_DIR = Path(tempfile.gettempdir()) / "file-genie-open"


def open_bytes_locally(name: str, data: bytes) -> None:
    """Write data to a temp file and launch it with the OS's default app for its type."""
    CACHE_DIR.mkdir(exist_ok=True)
    safe_name = os.path.basename(name) or "file"
    path = CACHE_DIR / safe_name
    path.write_bytes(data)

    if sys.platform == "win32":
        os.startfile(path)  # noqa: S606 - local-only convenience, not exposed when hosted
    elif sys.platform == "darwin":
        subprocess.run(["open", str(path)], check=True)
    else:
        subprocess.run(["xdg-open", str(path)], check=True)
