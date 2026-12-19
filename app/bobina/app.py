"""Avvio della finestra Bobina."""
from __future__ import annotations

import ctypes
import os
import sys
import traceback
from datetime import datetime

import webview

from .api import Api
from .config import CARTELLA_UI, Percorsi
from .finestra import gia_aperta, porta_davanti, ricorda
from .immagini import ServerImmagini


def main() -> None:
    # Senza un nome proprio, sulla barra delle applicazioni Windows mostra l'icona di Python
    ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("Bobina")
    percorsi = Percorsi()
    try:
        percorsi.crea()
        if gia_aperta(percorsi.base) and porta_davanti():
            return
        _apri(percorsi)
    except Exception:
        if not getattr(sys, "frozen", False):
            raise
        # Nel programma installato non c'è una console: l'errore va in un file e in un messaggio
        registro = percorsi.base / "errori.txt"
        try:
            with registro.open("a", encoding="utf-8") as f:
                f.write(f"--- {datetime.now():%Y-%m-%d %H:%M:%S}\n{traceback.format_exc()}\n")
        except OSError:
            pass
        ctypes.windll.user32.MessageBoxW(None, "Bobina non riesce ad aprirsi.\n\nI tuoi dati non sono stati toccati."
                                         f"\n\nIl motivo è scritto in:\n{registro}", "Bobina", 0x10)
        sys.exit(1)


def _apri(percorsi: Percorsi) -> None:
    immagini = ServerImmagini(percorsi.immagini, percorsi.cache).avvia()
    api = Api(percorsi, immagini)

    finestra = webview.create_window(
        "Bobina",
        url=str(CARTELLA_UI / "index.html"),
        js_api=api,
        width=1400,
        height=900,
        min_size=(1024, 700),
        background_color="#121316",
        text_select=True,
    )
    ricorda(finestra, percorsi.finestra)

    def dialogo(tipo, filtro: str, **altro) -> str | None:
        scelto = finestra.create_file_dialog(tipo, file_types=(filtro,), **altro)
        return (scelto if isinstance(scelto, str) else scelto[0]) if scelto else None

    copia = "Collezione di Bobina (*.7z)"
    api._chiedi_file = lambda nome: dialogo(webview.FileDialog.SAVE, "File di Excel (*.xlsx)", save_filename=nome)
    api._chiedi_dove_copiare = lambda nome: dialogo(webview.FileDialog.SAVE, copia, save_filename=nome)
    api._chiedi_copia = lambda: dialogo(webview.FileDialog.OPEN, copia)
    try:
        webview.start(
            gui="edgechromium",
            icon=str(CARTELLA_UI / "assets" / "bobina.ico"),
            http_server=True,                  # serve ui/ via HTTP: servono gli ES modules
            debug=os.environ.get("BOBINA_DEBUG") == "1",
            private_mode=True,
        )
    finally:
        api.chiudi()
        immagini.ferma()


if __name__ == "__main__":
    main()
