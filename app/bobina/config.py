"""Percorsi dell'applicazione."""
from __future__ import annotations

import ctypes
import os
import sys
from pathlib import Path

# Cartella dell'interfaccia (anche dentro l'eseguibile PyInstaller)
_BASE = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent.parent))
CARTELLA_UI = _BASE / "ui"


def _documenti() -> Path:
    """Cartella Documenti dell'utente, anche se spostata su un altro disco."""
    if os.name == "nt":
        # FOLDERID_Documents
        guid = (ctypes.c_byte * 16)(*bytes.fromhex("d0 9a d3 fd 8f 23 af 46 ad b4 6c 85 48 03 69 c7"))
        percorso = ctypes.c_wchar_p()
        if ctypes.windll.shell32.SHGetKnownFolderPath(guid, 0, None, ctypes.byref(percorso)) == 0:
            try:
                return Path(percorso.value)
            finally:
                ctypes.windll.ole32.CoTaskMemFree(percorso)
    return Path.home() / "Documents"


def cartella_dati() -> Path:
    """Dove stanno database, immagini e backup. BOBINA_DATI la sostituisce (sviluppo e test)."""
    forzata = os.environ.get("BOBINA_DATI")
    return Path(forzata) if forzata else _documenti() / "Bobina"


class Percorsi:
    def __init__(self, base: Path | None = None) -> None:
        self.base = Path(base) if base else cartella_dati()
        self.database = self.base / "bobina.sqlite"
        self.immagini = self.base / "immagini"
        self.cache = self.base / "cache"
        self.backup = self.base / "backup"
        self.finestra = self.base / "finestra.json"      # posizione della finestra

    def crea(self) -> None:
        for p in (self.base, self.immagini, self.cache, self.backup):
            p.mkdir(parents=True, exist_ok=True)

