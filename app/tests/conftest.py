"""Percorsi comuni e una Bobina di prova con tre film e tre artisti (demo/crea.py).

tests/collezione contiene le prove su una collezione vera, privata: non è nel repository.
"""
import sys
import threading
from pathlib import Path

import pytest

QUI = Path(__file__).resolve().parent
sys.path[:0] = [str(QUI), str(QUI / "collezione"), str(QUI.parents[1] / "demo")]

import crea as demo  # noqa: E402
import finto_tmdb  # noqa: E402
from bobina.api import Api  # noqa: E402
from bobina.config import Percorsi  # noqa: E402
from bobina.immagini import ServerImmagini  # noqa: E402


@pytest.fixture(scope="session")
def finto():
    s = finto_tmdb.avvia()
    threading.Thread(target=s.serve_forever, daemon=True).start()
    base = f"http://127.0.0.1:{s.server_port}"
    yield f"{base}/3", f"{base}/t/p"
    s.shutdown()
    s.server_close()


@pytest.fixture
def nuova(tmp_path, finto):
    """Fabbrica di Bobine appena installate, ognuna nella sua cartella."""
    aperte = []

    def crea(nome: str = "pc") -> Api:
        p = Percorsi(tmp_path / nome)
        p.crea()
        s = ServerImmagini(p.immagini, p.cache).avvia()
        aperte.append((Api(p, s, tmdb_url=finto), s))
        return aperte[-1][0]

    yield crea
    for a, s in aperte:
        a.chiudi()
        s.ferma()


@pytest.fixture
def prova(nuova) -> Api:
    a = nuova()
    assert a.crea_archivio()
    demo.riempi(a)
    return a
