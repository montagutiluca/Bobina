"""Migrazione dall'esportazione di PerCiGal 2 (export/percigal.sqlite) al nuovo schema.

Uso:
    python -m bobina.migrazione --export ..\\export [--dati <cartella>] [--sovrascrivi]

Regole:
- Gli ID originali vengono mantenuti.
- I testi sono ripuliti solo da spazi iniziali/finali; i campi vuoti diventano NULL.
- Anno, durata, voto e numeri diventano interi quando sono numeri, altrimenti NULL
  (nessun valore numerico dell'originale va perso: sono stati verificati tutti).
- I generi vengono decodificati (generi.py) e il testo originale resta in genere_originale.
- Ruoli e date testuali restano come scritti dall'utente.
- Il database nuovo viene scritto in un file temporaneo e rinominato solo a fine
  lavoro, così una migrazione interrotta non lascia mezzo database.
"""
from __future__ import annotations

import argparse
import shutil
import sqlite3
import sys
from datetime import datetime
from pathlib import Path

from .config import Percorsi
from .db import crea_schema, connetti, scrivi_meta
from .generi import decodifica_film


def testo(v):
    if v is None:
        return None
    s = str(v).strip()
    return s or None


def intero(v):
    s = testo(v)
    if s is None:
        return None
    try:
        return int(s)
    except ValueError:
        return None


class Migrazione:
    def __init__(self, export: Path, percorsi: Percorsi) -> None:
        self.export = Path(export)
        self.p = percorsi
        self.sorgente = sqlite3.connect(f"file:{self.export / 'percigal.sqlite'}?mode=ro", uri=True)
        self.sorgente.row_factory = sqlite3.Row
        self.immagini_copiate = 0
        self.immagini_mancanti: list[str] = []

    # --- immagini -------------------------------------------------------------
    def _img(self, rel: str | None, cartella: str, nome: str) -> str | None:
        if not rel:
            return None
        src = self.export / rel
        if not src.is_file():
            self.immagini_mancanti.append(rel)
            return None
        dest_rel = f"{cartella}/{nome}{src.suffix.lower()}"
        dest = self.p.immagini / dest_rel
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(src, dest)
        self.immagini_copiate += 1
        return dest_rel

    def _righe(self, sql: str):
        return self.sorgente.execute(sql).fetchall()

    # --- tabelle ----------------------------------------------------------------
    def _film(self, db):
        for r in self._righe("SELECT * FROM Table_Film"):
            db.execute(
                """INSERT INTO film (id, titolo, titolo_originale, secondo_titolo, anno, data_uscita, genere,
                     durata_min, nazione, distribuzione, produzione, trama, note, voto, locandina, progressivo,
                     stato, url, trailer, fonte, fonte_link,
                     campo1_nome, campo1_valore, campo2_nome, campo2_valore,
                     campo3_nome, campo3_valore, campo4_nome, campo4_valore,
                     creato_il, modificato_il)
                   VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
                (r["IDFilm"], testo(r["Titolo"]) or "(senza titolo)", testo(r["TitoloOriginale"]),
                 testo(r["SecondoTitolo"]), intero(r["Anno"]), testo(r["Data"]), testo(r["Genere"]),
                 intero(r["Durata"]), testo(r["Nazione"]), testo(r["Distribuzione"]), testo(r["Produzione"]),
                 testo(r["Trama"]), testo(r["Note"]), r["Voto"],
                 self._img(r["Locandina_File"], "locandine", r["IDFilm"]),
                 r["Progressivo"], testo(r["Stato"]), testo(r["Url"]), testo(r["Trailer"]),
                 testo(r["Fonte"]), testo(r["FonteLink"]),
                 testo(r["DescPersonale1"]), testo(r["ValPersonale1"]),
                 testo(r["DescPersonale2"]), testo(r["ValPersonale2"]),
                 testo(r["DescPersonale3"]), testo(r["ValPersonale3"]),
                 testo(r["DescPersonale4"]), testo(r["ValPersonale4"]),
                 r["DataCreazione"], r["DataUltimaModifica"]))

    def _serie(self, db):
        for r in self._righe("SELECT * FROM Table_Telefilm"):
            db.execute(
                """INSERT INTO serie (id, titolo, locandina, logo, descrizione, genere, anno, nazione, produzione,
                     creato_il, modificato_il) VALUES (?,?,?,?,?,?,?,?,?,?,?)""",
                (r["IDTelefilm"], testo(r["Titolo"]) or "(senza titolo)",
                 self._img(r["Locandina_File"], "serie", r["IDTelefilm"]),
                 self._img(r["Logo_File"], "serie_loghi", r["IDTelefilm"]),
                 testo(r["Descrizione"]), testo(r["Genere"]), intero(r["Anno"]), testo(r["Nazione"]),
                 testo(r["Produzione"]), r["DataCreazione"], r["DataUltimaModifica"]))
        for r in self._righe("SELECT * FROM Table_Stagione"):
            db.execute("INSERT INTO stagione (id, serie_id, titolo, creato_il, modificato_il) VALUES (?,?,?,?,?)",
                       (r["IDStagione"], r["IDTelefilm"], testo(r["Titolo"]), r["DataCreazione"],
                        r["DataUltimaModifica"]))
        for r in self._righe("SELECT * FROM Table_Episodi"):
            db.execute("INSERT INTO episodio VALUES (?,?,?,?,?,?,?,?,?)",
                       (r["IDEpisodio"], r["IDStagione"], testo(r["Titolo"]), testo(r["TitoloOriginale"]),
                        self._img(r["Locandina_File"], "episodi", r["IDEpisodio"]), testo(r["Trama"]),
                        intero(r["Durata"]), intero(r["Numero"]), r["Voto"]))
        for r in self._righe("SELECT * FROM Table_TrasmissioniTV"):
            db.execute("INSERT INTO trasmissione VALUES (?,?,?,?,?)",
                       (r["IDTrasmissione"], r["IDEpisodio"], testo(r["Nazione"]), testo(r["Data"]),
                        testo(r["Canale"])))

    def _supporti(self, db):
        for tabella, chiave, colonna in (("Table_FilmSupporto", "IDFilm", "film_id"),
                                         ("Table_TelefilmSupporto", "IDTelefilm", "serie_id")):
            for r in self._righe(f"SELECT * FROM {tabella}"):
                db.execute(
                    f"""INSERT INTO supporto (id, {colonna}, tipo, numero_dischi, posizione, copertina, sottotitoli,
                          audio, video_codec, video_bitrate, audio_codec, audio_bitrate, risoluzione, frame_rate,
                          qualita, file_locale, dimensione_file, durata, qualita_audio, qualita_video, codice_a_barre)
                        VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
                    (r["IDSupporto"], r[chiave], testo(r["TipoSupporto"]), r["Numero"], testo(r["Locazione"]),
                     self._img(r["Cover_File"], "copertine", r["IDSupporto"]), testo(r["Sottotitoli"]),
                     testo(r["Audio"]), testo(r["VideoCodec"]), testo(r["VideoBitrate"]), testo(r["AudioCodec"]),
                     testo(r["AudioBitrate"]), testo(r["Risoluzione"]), testo(r["FrameRate"]), testo(r["Qualita"]),
                     testo(r["FileLocale"]), testo(r["DimensioneFile"]), testo(r["Durata"]),
                     intero(r["QualitaAudio"]), intero(r["QualitaVideo"]),
                     testo(r["CodiceaBarre"]) if "CodiceaBarre" in r.keys() else None))

    def _persone(self, db):
        for tabella, origine in (("Table_Cast", "cast"), ("Table_CastPersonal", "personale")):
            for r in self._righe(f"SELECT * FROM {tabella}"):
                db.execute("INSERT INTO persona (id, nome, data_nascita, luogo_nascita, biografia, foto, origine)"
                           " VALUES (?,?,?,?,?,?,?)",
                           (r["IDCast"], testo(r["Nome"]) or "(senza nome)", testo(r["Data"]), testo(r["Nato"]),
                            testo(r["Biografia"]), self._img(r["Foto_File"], "persone", r["IDCast"]), origine))
        for tabella, persone in (("Table_CastFilmografia", "Table_Cast"),
                                 ("Table_CastFilmografiaPersonal", "Table_CastPersonal")):
            for r in self._righe(f"SELECT * FROM {tabella}"):
                db.execute("INSERT INTO filmografia (persona_id, titolo, ruolo, anno, id_originale)"
                           " VALUES (?,?,?,?,?)",
                           (r["IDCast"], testo(r["Titolo"]) or "", testo(r["Ruolo"]), testo(r["Anno"]),
                            r["IDFilmografia"]))

    def _cast(self, db):
        esistenti = {r[0] for r in db.execute("SELECT id FROM persona")}
        for tabella, chiave, dest in (("Table_FilmCast", "IDFilm", "film_persona"),
                                      ("Table_TelefilmCast", "IDTelefilm", "serie_persona")):
            # rowid conserva l'ordine di inserimento dell'originale
            for ordine, r in enumerate(self._righe(f"SELECT rowid, * FROM {tabella} ORDER BY {chiave}, rowid")):
                pid = r["IDCast"] if r["IDCast"] in esistenti else None
                db.execute(f"INSERT INTO {dest} VALUES (?,?,?,?,?,?)",
                           (r[chiave], pid, testo(r["Nome"]) or "(senza nome)", testo(r["Ruolo"]),
                            testo(r["Personaggio"]), ordine))

    def _prestiti(self, db):
        for r in self._righe("SELECT * FROM Table_Prestiti"):
            db.execute("INSERT INTO prestito VALUES (?,?,?,?,?,?,?,?,?)",
                       (r["IDPrestito"], testo(r["IDFilm"]), testo(r["IDTelefilm"]), testo(r["IDSupporto"]),
                        testo(r["Titolo"]), testo(r["Nome"]), testo(r["Nota"]), testo(r["GiornoPrestito"]),
                        testo(r["GiornoRestituzione"])))

    # --- esecuzione -------------------------------------------------------------
    def esegui(self, sovrascrivi: bool = False) -> dict:
        if self.p.database.exists() and not sovrascrivi:
            raise FileExistsError(f"Esiste già un database in {self.p.database}")
        self.p.crea()
        if sovrascrivi and self.p.immagini.exists():
            shutil.rmtree(self.p.immagini)
            self.p.immagini.mkdir()
        tmp = self.p.database.with_suffix(".migrazione.tmp")
        tmp.unlink(missing_ok=True)
        db = connetti(tmp)
        db.execute("PRAGMA journal_mode = DELETE")
        try:
            crea_schema(db)
            with db:
                self._film(db)
                decodifica_film(db)
                self._serie(db)
                self._supporti(db)
                self._persone(db)
                self._cast(db)
                self._prestiti(db)
            scrivi_meta(db, "migrato_da", "PerCiGal 2 v2.1.2011.4 (export/percigal.sqlite)")
            scrivi_meta(db, "migrato_il", datetime.now().isoformat(timespec="seconds"))
            problemi = db.execute("PRAGMA foreign_key_check").fetchall()
            if problemi:
                raise RuntimeError(f"Riferimenti non validi: {problemi[:5]}")
            rapporto = conteggi(db)
        finally:
            db.close()
        if self.p.database.exists():
            self.p.database.unlink()
        tmp.rename(self.p.database)
        rapporto["immagini_copiate"] = self.immagini_copiate
        rapporto["immagini_mancanti"] = len(self.immagini_mancanti)
        return rapporto


def conteggi(db: sqlite3.Connection) -> dict:
    tabelle = ["film", "supporto", "serie", "stagione", "episodio", "persona", "film_persona",
               "serie_persona", "filmografia", "prestito"]
    return {t: db.execute(f"SELECT COUNT(*) FROM {t}").fetchone()[0] for t in tabelle}


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--export", type=Path, required=True, help="cartella con percigal.sqlite e immagini/")
    ap.add_argument("--dati", type=Path, help="cartella dati di destinazione (predefinita: Documenti\\Bobina)")
    ap.add_argument("--sovrascrivi", action="store_true", help="sostituisce un database già presente")
    a = ap.parse_args(argv)
    try:
        r = Migrazione(a.export, Percorsi(a.dati)).esegui(a.sovrascrivi)
    except FileExistsError as e:
        print(f"{e}. Usa --sovrascrivi per sostituirlo.", file=sys.stderr)
        return 1
    for k, v in r.items():
        print(f"{k:20} {v}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
