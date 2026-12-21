"""Après installation : indique à la DLL où sont le Python embarqué et l'auxiliaire (build/preview.ini, UTF-16).

Une mise à jour garde les autres sections, dont [limits] réglée par l'utilisateur.
"""
from pathlib import Path

HERE = Path(__file__).resolve().parent
APP = HERE.parents[1]
INI = HERE / "build" / "preview.ini"


def kept_sections() -> str:
    try:
        lines = INI.read_text(encoding="utf-16").splitlines()
    except (OSError, UnicodeError):
        return ""
    kept, helper = [], False
    for line in lines:
        if line.strip().startswith("["):
            helper = line.strip().lower() == "[helper]"
        if not helper:
            kept.append(line)
    text = "\n".join(kept).strip()
    return "\n" + text + "\n" if text else ""


INI.parent.mkdir(exist_ok=True)
INI.write_text(
    "[helper]\npython=" + str(APP / "python" / "pythonw.exe")
    + "\nscript=" + str(APP / "explorer_preview" / "shell_preview.py") + "\n" + kept_sections(),
    encoding="utf-16",
)
