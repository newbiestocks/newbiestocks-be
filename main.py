"""Jalankan server API lokal dari direktori backend."""

import os
from pathlib import Path
import sys


if __name__ == "__main__":
    # Gunakan environment proyek saat Python sistem dipanggil secara langsung.
    venv_python = Path(__file__).resolve().parent / ".venv" / (
        "Scripts/python.exe" if os.name == "nt" else "bin/python"
    )
    if sys.prefix == sys.base_prefix and venv_python.is_file():
        os.execv(str(venv_python), [str(venv_python), str(Path(__file__).resolve()), *sys.argv[1:]])

    import uvicorn

    uvicorn.run("app.main:app", host="127.0.0.1", port=8011, reload=True)
