"""Database SQLite: schema e connessione."""
from __future__ import annotations

import sqlite3
from pathlib import Path

VERSIONE_SCHEMA = 4

SCHEMA = """
CREATE TABLE meta (
    chiave TEXT PRIMARY KEY,
    valore TEXT
);

CREATE TABLE film (
    id               TEXT PRIMARY KEY,
    titolo           TEXT NOT NULL,
    titolo_originale TEXT,
    secondo_titolo   TEXT,
    anno             INTEGER,
    data_uscita      TEXT,            -- testo libero come nell'originale ("29 agosto 2018")
    genere           TEXT,            -- uno o più, separati da ", " (elenco in generi.py)
    genere_originale TEXT,            -- come lo scriveva PerCiGal 2
    durata_min       INTEGER,
    nazione          TEXT,
    distribuzione    TEXT,
    produzione       TEXT,
    trama            TEXT,
    note             TEXT,
    voto             INTEGER CHECK (voto BETWEEN 0 AND 10),
    locandina        TEXT,            -- percorso relativo a immagini/
    progressivo      INTEGER,
    stato            TEXT,
    url              TEXT,
    trailer          TEXT,
    fonte            TEXT,
    fonte_link       TEXT,
    campo1_nome TEXT, campo1_valore TEXT,
    campo2_nome TEXT, campo2_valore TEXT,
    campo3_nome TEXT, campo3_valore TEXT,
    campo4_nome TEXT, campo4_valore TEXT,
    tmdb_id          INTEGER,
    creato_il        TEXT,
    modificato_il    TEXT
);

CREATE TABLE serie (
    id            TEXT PRIMARY KEY,
    titolo        TEXT NOT NULL,
    titolo_originale TEXT,
    note          TEXT,
    voto          INTEGER CHECK (voto BETWEEN 0 AND 10),
    locandina     TEXT,
    logo          TEXT,
    descrizione   TEXT,
    genere        TEXT,
    anno          INTEGER,
    nazione       TEXT,
    produzione    TEXT,
    tmdb_id       INTEGER,
    creato_il     TEXT,
    modificato_il TEXT
);

CREATE TABLE stagione (
    id            TEXT PRIMARY KEY,
    serie_id      TEXT NOT NULL REFERENCES serie(id) ON DELETE CASCADE,
    titolo        TEXT,
    numero        INTEGER,
    anno          INTEGER,
    creato_il     TEXT,
    modificato_il TEXT
);

CREATE TABLE episodio (
    id               TEXT PRIMARY KEY,
    stagione_id      TEXT NOT NULL REFERENCES stagione(id) ON DELETE CASCADE,
    titolo           TEXT,
    titolo_originale TEXT,
    locandina        TEXT,
    trama            TEXT,
    durata_min       INTEGER,
    numero           INTEGER,
    voto             INTEGER
);

CREATE TABLE trasmissione (
    id          TEXT PRIMARY KEY,
    episodio_id TEXT NOT NULL REFERENCES episodio(id) ON DELETE CASCADE,
    nazione     TEXT,
    data        TEXT,
    canale      TEXT
);

CREATE TABLE supporto (
    id              TEXT PRIMARY KEY,
    film_id         TEXT REFERENCES film(id) ON DELETE CASCADE,
    serie_id        TEXT REFERENCES serie(id) ON DELETE CASCADE,
    tipo            TEXT,             -- DVD, CD, Blu-ray, File...
    numero_dischi   INTEGER,
    posizione       TEXT,             -- posizione sullo scaffale ("179")
    copertina       TEXT,
    sottotitoli     TEXT,
    audio           TEXT,
    video_codec     TEXT,
    video_bitrate   TEXT,
    audio_codec     TEXT,
    audio_bitrate   TEXT,
    risoluzione     TEXT,
    frame_rate      TEXT,
    qualita         TEXT,
    file_locale     TEXT,
    dimensione_file TEXT,
    durata          TEXT,
    qualita_audio   INTEGER,
    qualita_video   INTEGER,
    codice_a_barre  TEXT,
    CHECK ((film_id IS NULL) <> (serie_id IS NULL))
);

CREATE TABLE persona (
    id            TEXT PRIMARY KEY,
    nome          TEXT NOT NULL,
    data_nascita  TEXT,               -- testo libero ("23 gennaio 1898")
    luogo_nascita TEXT,
    data_morte    TEXT,               -- testo libero come la nascita; vuota se la persona è viva o non si sa
    biografia     TEXT,
    foto          TEXT,
    tmdb_id       INTEGER,
    origine       TEXT                -- 'cast' (archivio condiviso) o 'personale'
);

CREATE TABLE film_persona (
    film_id     TEXT NOT NULL REFERENCES film(id) ON DELETE CASCADE,
    persona_id  TEXT REFERENCES persona(id) ON DELETE SET NULL,
    nome        TEXT NOT NULL,        -- copia del nome: alcune voci non hanno una scheda persona
    ruolo       TEXT,
    personaggio TEXT,
    ordine      INTEGER
);

CREATE TABLE serie_persona (
    serie_id    TEXT NOT NULL REFERENCES serie(id) ON DELETE CASCADE,
    persona_id  TEXT REFERENCES persona(id) ON DELETE SET NULL,
    nome        TEXT NOT NULL,
    ruolo       TEXT,
    personaggio TEXT,
    ordine      INTEGER
);

CREATE TABLE filmografia (
    id             INTEGER PRIMARY KEY,
    persona_id     TEXT NOT NULL REFERENCES persona(id) ON DELETE CASCADE,
    titolo         TEXT NOT NULL,
    ruolo          TEXT,
    anno           TEXT,
    id_originale   TEXT
);

CREATE TABLE prestito (
    id                TEXT PRIMARY KEY,
    film_id           TEXT REFERENCES film(id) ON DELETE SET NULL,
    serie_id          TEXT REFERENCES serie(id) ON DELETE SET NULL,
    supporto_id       TEXT REFERENCES supporto(id) ON DELETE SET NULL,
    titolo            TEXT,
    nome              TEXT,
    nota              TEXT,
    data_prestito     TEXT,
    data_restituzione TEXT
);

CREATE INDEX ix_supporto_film      ON supporto(film_id);
CREATE INDEX ix_supporto_serie     ON supporto(serie_id);
CREATE INDEX ix_film_persona_film  ON film_persona(film_id);
CREATE INDEX ix_film_persona_pers  ON film_persona(persona_id);
CREATE INDEX ix_serie_persona_s    ON serie_persona(serie_id);
CREATE INDEX ix_stagione_serie     ON stagione(serie_id);
CREATE INDEX ix_episodio_stagione  ON episodio(stagione_id);
CREATE INDEX ix_filmografia_pers   ON filmografia(persona_id);
CREATE INDEX ix_film_titolo        ON film(titolo COLLATE NOCASE);
"""


def connetti(percorso: Path) -> sqlite3.Connection:
    db = sqlite3.connect(percorso, check_same_thread=False)
    db.row_factory = sqlite3.Row
    db.execute("PRAGMA foreign_keys = ON")
    db.execute("PRAGMA journal_mode = WAL")
    return db


def crea_schema(db: sqlite3.Connection) -> None:
    db.executescript(SCHEMA)
    db.execute("INSERT INTO meta VALUES ('versione_schema', ?)", (str(VERSIONE_SCHEMA),))
    db.commit()


def leggi_meta(db: sqlite3.Connection, chiave: str, predefinito: str | None = None) -> str | None:
    r = db.execute("SELECT valore FROM meta WHERE chiave = ?", (chiave,)).fetchone()
    return r[0] if r else predefinito


def scrivi_meta(db: sqlite3.Connection, chiave: str, valore: str) -> None:
    db.execute("INSERT INTO meta VALUES (?, ?) ON CONFLICT(chiave) DO UPDATE SET valore = excluded.valore",
               (chiave, valore))
    db.commit()
