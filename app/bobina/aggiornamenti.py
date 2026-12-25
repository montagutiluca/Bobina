"""Porta gli archivi creati da versioni precedenti allo schema attuale, dopo una copia di sicurezza."""
from __future__ import annotations

import sqlite3

from .archivio import copia_di_sicurezza
from .config import Percorsi
from .db import VERSIONE_SCHEMA, leggi_meta
from .generi import decodifica_film


def _v2(db: sqlite3.Connection) -> None:
    """Generi multipli dall'elenco; il testo originale resta in genere_originale."""
    db.execute("ALTER TABLE film ADD COLUMN genere_originale TEXT")
    decodifica_film(db)


def _v3(db: sqlite3.Connection) -> None:
    """Serie TV complete: titolo originale, voto, note, numero e anno delle stagioni."""
    for tabella, colonna in (("serie", "titolo_originale TEXT"), ("serie", "note TEXT"),
                             ("serie", "voto INTEGER CHECK (voto BETWEEN 0 AND 10)"),
                             ("stagione", "numero INTEGER"), ("stagione", "anno INTEGER")):
        db.execute(f"ALTER TABLE {tabella} ADD COLUMN {colonna}")


def _v4(db: sqlite3.Connection) -> None:
    """Data di morte di attori e registi."""
    db.execute("ALTER TABLE persona ADD COLUMN data_morte TEXT")


PASSI = {2: _v2, 3: _v3, 4: _v4}


def aggiorna_archivio(db: sqlite3.Connection, p: Percorsi) -> bool:
    versione = int(leggi_meta(db, "versione_schema", "1"))
    if versione >= VERSIONE_SCHEMA:
        return False
    copia_di_sicurezza(db, p, "prima-di-aggiornare")
    db.execute("BEGIN IMMEDIATE")
    try:
        for v in range(versione + 1, VERSIONE_SCHEMA + 1):
            PASSI[v](db)
        db.execute("UPDATE meta SET valore = ? WHERE chiave = 'versione_schema'", (str(VERSIONE_SCHEMA),))
        db.commit()
    except BaseException:
        db.rollback()
        raise
    return True
