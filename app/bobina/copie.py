"""Copie di sicurezza: elenco di quelle automatiche, ripristino, copia completa in un solo file.

- Le copie automatiche (cartella backup) contengono solo il database. Bastano, perché Bobina
  non sovrascrive e non cancella mai le immagini dei titoli: ogni immagine nuova ha un nome nuovo.
- La copia completa è un file .7z con database e immagini, da tenere su un altro disco.
"""
from __future__ import annotations

import lzma
import os
import re
import sqlite3
import struct
import tempfile
from datetime import datetime
from pathlib import Path

import py7zr
from py7zr.io import NullIO, Py7zIO, WriterFactory

from .aggiornamenti import aggiorna_archivio
from .archivio import copia_di_sicurezza
from .config import Percorsi
from .db import VERSIONE_SCHEMA, leggi_meta, scrivi_meta

_NOME = re.compile(r"bobina_([a-z-]+)_(\d{4}-\d\d-\d\d)(?:_(\d{6})\d*)?\.sqlite")
_IMMAGINE = re.compile(r"immagini/(?:[\w-][\w .()-]*/)*[\w-][\w .()-]*\.(?:jpe?g|png|gif|bmp|webp)", re.I)
DATABASE = "bobina.sqlite"
TABELLE = {"meta", "film", "serie", "supporto", "persona", "film_persona", "serie_persona", "stagione", "episodio", "filmografia"}


class CopiaNonValida(Exception):
    """Il file scelto non è una copia di Bobina, o è rovinato."""


class Fermata(Exception):
    """L'utente ha fermato la copia."""


def elenco(p: Percorsi) -> list[dict]:
    """Le copie automatiche, dalla più recente."""
    tutte = []
    for f in p.backup.glob("bobina_*.sqlite"):
        m = _NOME.fullmatch(f.name)
        if not m:
            continue
        motivo, giorno, ora = m.groups()
        try:
            quando = datetime.strptime(giorno + ora, "%Y-%m-%d%H%M%S") if ora else datetime.fromtimestamp(f.stat().st_mtime)
        except (ValueError, OSError):
            continue
        tutte.append({"nome": f.name, "motivo": motivo, "quando": quando.isoformat(timespec="seconds")})
    return sorted(tutte, key=lambda c: c["quando"], reverse=True)


def _carica(file: Path) -> sqlite3.Connection:
    """La copia in memoria, controllata: l'originale non viene toccato."""
    memoria = sqlite3.connect(":memory:", check_same_thread=False)
    memoria.row_factory = sqlite3.Row
    try:
        origine = sqlite3.connect(f"{file.resolve().as_uri()}?mode=ro&immutable=1", uri=True)
        try:
            origine.backup(memoria)
        finally:
            origine.close()
        if memoria.execute("PRAGMA integrity_check").fetchone()[0] != "ok":
            raise CopiaNonValida("Questa copia è rovinata: scegline un'altra.")
        if not TABELLE <= {r[0] for r in memoria.execute("SELECT name FROM sqlite_master WHERE type = 'table'")}:
            raise CopiaNonValida("Questo file non è una copia di Bobina.")
        if int(leggi_meta(memoria, "versione_schema", "1")) > VERSIONE_SCHEMA:
            raise CopiaNonValida("Questa copia è stata fatta con una versione più nuova di Bobina: aggiorna prima il programma.")
    except (sqlite3.Error, ValueError) as e:
        memoria.close()
        raise CopiaNonValida("Questo file è rovinato, oppure non è una copia di Bobina.") from e
    except CopiaNonValida:
        memoria.close()
        raise
    return memoria


def _rimetti(db: sqlite3.Connection, p: Percorsi, nuovo: sqlite3.Connection) -> None:
    """Sostituisce il contenuto di `db` in un colpo solo. Chiave e preferenze restano quelle di oggi."""
    aggiorna_archivio(nuovo, p)
    if db.execute("SELECT 1 FROM sqlite_master WHERE name = 'meta'").fetchone():
        copia_di_sicurezza(db, p, "prima-di-ripristinare")
        for chiave, valore in db.execute("SELECT chiave, valore FROM meta WHERE chiave LIKE 'pref\\_%' ESCAPE '\\'"
                                         " OR (chiave = 'tmdb_chiave' AND valore <> '') OR chiave = 'ultima_copia_completa'").fetchall():
            scrivi_meta(nuovo, chiave, valore)
    nuovo.backup(db)


def ripristina(db: sqlite3.Connection, p: Percorsi, nome: str) -> None:
    """Torna a una copia automatica. `nome` deve essere fra quelli di elenco()."""
    if not _NOME.fullmatch(nome) or not (p.backup / nome).is_file():
        raise CopiaNonValida("Questa copia non c'è più.")
    nuovo = _carica(p.backup / nome)
    try:
        _rimetti(db, p, nuovo)
    finally:
        nuovo.close()


# --- copia completa ----------------------------------------------------------------------

def fotografa(db: sqlite3.Connection, dest: Path) -> None:
    """Copia coerente del database in un file nuovo."""
    copia = sqlite3.connect(dest)
    try:
        db.backup(copia)
        copia.execute("PRAGMA journal_mode = DELETE")      # un file solo, senza -wal accanto
    finally:
        copia.close()


def crea_completa(database: Path, p: Percorsi, dest: Path, avanza=lambda fatti, totale: True) -> None:
    """Scrive il file .7z. `avanza` riceve i byte e restituisce False per fermare: in quel caso non resta nulla.

    Il database viene compresso; le immagini, che sono già JPEG, entrano come sono: comprimerle
    richiederebbe quindici volte tanto per risparmiare il 2% dello spazio.
    L'ordine conta: py7zr 1.1 scrive male un secondo gruppo con più di un file, quindi il database
    va per ultimo. In ogni caso il file viene riletto per intero prima di darlo per buono.
    """
    immagini = []
    for f in sorted(p.immagini.rglob("*")):
        nome = "immagini/" + f.relative_to(p.immagini).as_posix()
        if f.is_file() and _IMMAGINE.fullmatch(nome):
            immagini.append((f, nome, f.stat().st_size))
    gruppi = [(immagini, [{"id": py7zr.FILTER_COPY}]),
              ([(database, DATABASE, database.stat().st_size)], [{"id": py7zr.FILTER_LZMA2, "preset": 6}])]
    totale, fatti = sum(g for file, _ in gruppi for *_, g in file), 0
    tmp = dest.with_name(dest.name + ".parziale")
    tmp.unlink(missing_ok=True)
    try:
        for file, filtri in gruppi:
            if not file:
                continue
            with py7zr.SevenZipFile(tmp, "a" if tmp.exists() else "w", filters=filtri) as z:
                for f, nome, grande in file:
                    if not avanza(fatti, totale):
                        raise Fermata
                    z.write(f, nome)
                    fatti += grande
        _verifica(tmp, {nome: grande for file, _ in gruppi for _, nome, grande in file}, lambda: avanza(totale, totale))
        tmp.replace(dest)
    except BaseException:
        tmp.unlink(missing_ok=True)
        raise


class _Nulla(WriterFactory):
    """Legge senza scrivere: py7zr controlla comunque il CRC di ogni file."""

    def __init__(self, continua) -> None:
        self._continua = continua

    def create(self, filename: str) -> Py7zIO:
        if not self._continua():
            raise Fermata
        return NullIO()


def _verifica(file: Path, attesi: dict[str, int], continua) -> None:
    try:
        with file.open("rb") as aperto, py7zr.SevenZipFile(aperto) as z:
            dentro = {f.filename: f.uncompressed for f in z.list()}
            z.reset()
            z.extract(path=file.parent, factory=_Nulla(continua))
    except py7zr.exceptions.ArchiveError as e:
        raise OSError("il file scritto non si rilegge") from e
    if dentro != attesi:
        raise OSError("nel file scritto manca qualcosa")


class _Uscita(Py7zIO):
    """Un file estratto: conta i byte e si ferma quando lo chiede l'utente."""

    def __init__(self, dest: Path, conta) -> None:
        dest.parent.mkdir(parents=True, exist_ok=True)
        self._file, self._conta = dest.open("w+b"), conta

    def write(self, s) -> int:
        self._conta(len(s))
        return self._file.write(s)

    def read(self, size=None) -> bytes:
        return self._file.read(-1 if size is None else size)

    def seek(self, offset: int, whence: int = 0) -> int:
        return self._file.seek(offset, whence)

    def flush(self) -> None:
        self._file.flush()

    def size(self) -> int:
        return self._file.seek(0, os.SEEK_END)

    def close(self) -> None:
        self._file.close()


class _Uscite(WriterFactory):
    def __init__(self, conta) -> None:
        self._conta, self._aperte = conta, []

    def create(self, filename: str) -> Py7zIO:
        self._aperte.append(_Uscita(Path(filename), self._conta))
        return self._aperte[-1]

    def chiudi(self) -> None:          # dopo un errore py7zr non chiude l'ultimo file
        for u in self._aperte:
            u.close()


def _estrai(origine: Path, dove: Path, nomi: list[str], conta) -> None:
    uscite = _Uscite(conta)
    try:
        with origine.open("rb") as aperto, py7zr.SevenZipFile(aperto) as z:   # aperto da noi: si chiude anche dopo un errore
            z.extract(path=dove, targets=nomi, factory=uscite)
    finally:
        uscite.chiudi()


def apri_completa(origine: Path, p: Percorsi, avanza=lambda fatti, totale: True) -> sqlite3.Connection:
    """Controlla il file .7z, aggiunge le immagini che mancano e restituisce il database in memoria.

    Fin qui l'archivio aperto non è cambiato: le immagini in più non danno fastidio.
    """
    p.crea()
    with tempfile.TemporaryDirectory(dir=p.base, prefix="ripristino-") as t:
        t = Path(t).resolve()
        try:
            with origine.open("rb") as aperto, py7zr.SevenZipFile(aperto) as z:
                dentro = {f.filename: f.uncompressed for f in z.list() if f.is_file and not f.is_symlink}
            if DATABASE not in dentro:
                raise CopiaNonValida("Questo file non è una collezione di Bobina.")
            nomi = [n for n in dentro if _IMMAGINE.fullmatch(n) and not (p.base / n).exists()]
            totale, fatti = dentro[DATABASE] + sum(dentro[n] for n in nomi), 0

            def conta(byte: int) -> None:
                nonlocal fatti
                fatti += byte
                if not avanza(min(fatti, totale), totale):
                    raise Fermata

            _estrai(origine, t, [DATABASE], conta)
            nuovo = _carica(t / DATABASE)
            try:
                if nomi:
                    _estrai(origine, t, nomi, conta)
                for n in nomi:
                    if (t / n).is_file():
                        (p.base / n).parent.mkdir(parents=True, exist_ok=True)
                        os.replace(t / n, p.base / n)
            except BaseException:
                nuovo.close()
                raise
            return nuovo
        except (py7zr.exceptions.ArchiveError, py7zr.exceptions.PasswordRequired, lzma.LZMAError,
                EOFError, ValueError, KeyError, IndexError, struct.error) as e:
            raise CopiaNonValida("Questo file è rovinato, oppure non è una collezione di Bobina.") from e


def rimetti_completa(db: sqlite3.Connection, p: Percorsi, nuovo: sqlite3.Connection) -> None:
    try:
        _rimetti(db, p, nuovo)
    finally:
        nuovo.close()
