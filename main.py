import os
import sys
from pathlib import Path


def main():
    project_root = Path(__file__).resolve().parent

    # Pastikan direktori root proyek menjadi working directory.
    os.chdir(project_root)

    # Gunakan virtual environment proyek jika tersedia.
    venv_python = project_root / ".venv" / (
        "Scripts/python.exe" if os.name == "nt" else "bin/python"
    )

    if sys.prefix == sys.base_prefix and venv_python.is_file():
        os.execv(
            str(venv_python),
            [str(venv_python), str(Path(__file__).resolve()), *sys.argv[1:]],
        )

    import uvicorn

    uvicorn.run(
        "app.main:app",
        host="127.0.0.1",
        port=8000,
        reload=True,
    )


if __name__ == "__main__":
    main()
