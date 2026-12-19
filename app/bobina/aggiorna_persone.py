"""Aggiornamento da TMDb di tutte le persone insieme: foto, data di nascita e filmografia.

Il luogo di nascita non c'è apposta: TMDb lo scrive in inglese.

Lavora in un thread suo, così nel frattempo Bobina si può usare. Il database si tocca solo con il lock
dell'Api e per una persona alla volta. Prima di cominciare si fa una copia di sicurezza; finché il
programma resta aperto le modifiche si possono anche annullare.
"""
from __future__ import annotations

import re
import sqlite3
import threading
import unicodedata
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from . import persone
from .archivio import _scrivi_immagine, copia_di_sicurezza
from .config import Percorsi
from .tmdb import ErroreTmdb, Tmdb

SINGOLI = ("foto", "data_nascita")
CAMPI = (*SINGOLI, "filmografia")
INSIEME = 6          # richieste contemporanee
ERRORI_DI_FILA = 8   # poi si smette: la connessione non c'è


def _ridotto(testo: str | None) -> list[str]:
    """«06 luglio 1946» e «6 luglio 1946» sono lo stesso dato."""
    t = unicodedata.normalize("NFKD", (testo or "").casefold())
    return [x.lstrip("0") for x in re.findall(r"\w+", "".join(c for c in t if not unicodedata.combining(c)))]


def _valori(db: sqlite3.Connection, g: dict) -> dict:
    """I dati attuali, letti come nella scheda: prima la scheda principale, poi le sue doppie."""
    segni = ",".join("?" * len(g["ids"]))
    righe = db.execute(f"SELECT id, foto, data_nascita FROM persona WHERE id IN ({segni})", g["ids"]).fetchall()
    righe.sort(key=lambda r: r["id"] != g["id"])
    return {k: next((r[k] for r in righe if r[k]), None) for k in SINGOLI}


def mancanti(db: sqlite3.Connection) -> dict:
    """Quante persone ci sono e a quante manca ogni dato."""
    per_id = {r["id"]: r for r in db.execute("SELECT id, foto, data_nascita FROM persona")}
    gruppi = [g for g in persone.gruppi(db) if g["id"]]
    return {"totale": len(gruppi)} | {
        k: sum(not any(per_id[i][k] for i in g["ids"]) for g in gruppi) for k in SINGOLI}


class AggiornaPersone:
    def __init__(self, db: sqlite3.Connection, lock, p: Percorsi, tmdb: Tmdb, campi: list[str], sostituisci: bool) -> None:
        self._db, self._lock, self._p, self._tmdb = db, lock, p, tmdb
        self._campi = [c for c in CAMPI if c in campi]
        self._sostituisci = sostituisci
        self._ferma = threading.Event()
        self._conti = threading.Lock()
        self._di_fila = 0
        self._prima: list[tuple[str, str, object, object]] = []      # (persona, campo, valore di prima, valore nuovo)
        self._filmografie: dict[str, tuple[list[str], list[tuple]]] = {}
        self._stato = {"attivo": True, "fatti": 0, "totale": 0, "cambiate": 0, "campi": dict.fromkeys(self._campi, 0),
                       "non_trovate": 0, "saltate": 0, "errore": None, "chiave": False, "fermato": False, "annullato": False}
        self._thread = threading.Thread(target=self._lavora, name="aggiorna-persone", daemon=True)
        with lock:
            self._gruppi = [g for g in persone.gruppi(db) if g["id"]]
            self._codici = {t: {r["id"]: r["tmdb_id"] for r in db.execute(f"SELECT id, tmdb_id FROM {t} WHERE tmdb_id IS NOT NULL")}
                            for t in ("film", "serie")}
            copia_di_sicurezza(db, p, "prima-delle-persone")
        self._stato["totale"] = len(self._gruppi)

    # --- comandi ------------------------------------------------------------------------
    def avvia(self) -> "AggiornaPersone":
        self._thread.start()
        return self

    def ferma(self) -> None:
        if self.attivo:
            self._stato["fermato"] = True
        self._ferma.set()

    def attendi(self, secondi: float | None = None) -> None:
        self._thread.join(secondi)

    @property
    def attivo(self) -> bool:
        return self._stato["attivo"]

    def stato(self) -> dict:
        with self._conti:
            return self._stato | {"campi": dict(self._stato["campi"]),
                                  "annullabile": not self.attivo and bool(self._prima or self._filmografie)}

    def annulla(self) -> bool:
        """Rimette i dati di prima. Quello che è stato corretto a mano nel frattempo non si tocca."""
        if self.attivo or not (self._prima or self._filmografie):
            return False
        with self._lock, self._db:
            for pid, campo, prima, nuovo in self._prima:
                self._db.execute(f"UPDATE persona SET {campo} = ? WHERE id = ? AND {campo} IS ?", (prima, pid, nuovo))
            for ids, righe in self._filmografie.values():
                self._db.execute(f"DELETE FROM filmografia WHERE persona_id IN ({','.join('?' * len(ids))})", ids)
                self._db.executemany("INSERT INTO filmografia (id, persona_id, titolo, ruolo, anno, id_originale)"
                                     " VALUES (?, ?, ?, ?, ?, ?)", righe)
        self._prima, self._filmografie = [], {}
        self._stato["annullato"] = True
        return True

    # --- lavoro -------------------------------------------------------------------------
    def _lavora(self) -> None:
        try:
            with ThreadPoolExecutor(INSIEME) as pool:
                list(pool.map(self._una, self._gruppi))
        except Exception:  # noqa: BLE001 - un errore imprevisto non deve lasciare il lavoro "in corso" per sempre
            self._stato["errore"] = "L'aggiornamento si è interrotto per un problema imprevisto."
        finally:
            self._stato["attivo"] = False

    def _una(self, g: dict) -> None:
        if self._ferma.is_set():
            return
        try:
            esito = self._aggiorna(g)
        except ErroreTmdb as e:
            self._errore(e)
            return
        except Exception:
            self._ferma.set()
            raise
        with self._conti:
            self._di_fila = 0
            if esito is None and self._ferma.is_set():
                return
            self._stato["fatti"] += 1
            if esito is None:
                self._stato["non_trovate"] += 1
            elif esito:
                self._stato["cambiate"] += 1
                for c in esito:
                    self._stato["campi"][c] += 1

    def _errore(self, e: ErroreTmdb) -> None:
        with self._conti:
            if e.codice == 404:
                self._di_fila = 0
                self._stato["non_trovate"] += 1
                self._stato["fatti"] += 1
                return
            self._di_fila += 1
            self._stato["saltate"] += 1
            self._stato["fatti"] += 1
            if (e.chiave or self._di_fila >= ERRORI_DI_FILA) and not self._ferma.is_set():
                self._stato["errore"], self._stato["chiave"] = str(e), e.chiave
                self._ferma.set()

    def _scarica(self, g: dict) -> dict | None:
        codici = [{self._codici[t][i] for i in g[t] if i in self._codici[t]} for t in ("film", "serie")]
        for attesa in (2, 5, 10, None):
            try:
                return self._tmdb.persona(g["nome"], g["tmdb_id"], *codici)
            except ErroreTmdb as e:
                if e.codice != 429 or attesa is None or self._ferma.wait(attesa):     # troppe richieste: si aspetta
                    raise
        return None

    def _da_prendere(self, campo: str, attuale: dict) -> bool:
        return campo in self._campi and (campo == "filmografia" or self._sostituisci or not attuale[campo])

    def _aggiorna(self, g: dict) -> list[str] | None:
        """I campi cambiati; None se TMDb non conosce la persona."""
        with self._lock:
            if self._ferma.is_set():
                return None
            attuale = _valori(self._db, g)
        if not any(self._da_prendere(c, attuale) for c in self._campi):
            return []
        t = self._scarica(g)
        if t is None:
            return None
        jpeg = None
        if t["foto_tmdb"] and self._da_prendere("foto", attuale):
            jpeg = self._tmdb.scarica({t["foto_tmdb"]: "h632"}).get(t["foto_tmdb"])
            vecchia = self._p.immagini / attuale["foto"] if attuale["foto"] else None
            if jpeg and vecchia and vecchia.is_file() and vecchia.read_bytes() == jpeg:
                jpeg = None      # è già quella
        with self._lock:
            if self._ferma.is_set():
                return None
            return self._scrivi(g, t, jpeg)

    def _scrivi(self, g: dict, t: dict, jpeg: bytes | None) -> list[str]:
        db, pid, scritte = self._db, g["id"], []
        riga = db.execute("SELECT * FROM persona WHERE id = ?", (pid,)).fetchone()
        if riga is None:
            return []
        attuale = _valori(db, g)      # riletti: nel frattempo la scheda può essere stata modificata a mano
        nuovi, data = {}, t["data_nascita"]
        if data and self._da_prendere("data_nascita", attuale) and _ridotto(data) != _ridotto(attuale["data_nascita"]):
            nuovi["data_nascita"] = data
        film = None
        if "filmografia" in self._campi and t["filmografia"]:
            segni = ",".join("?" * len(g["ids"]))
            vecchie = [tuple(r) for r in db.execute("SELECT id, persona_id, titolo, ruolo, anno, id_originale FROM filmografia"
                                                    f" WHERE persona_id IN ({segni}) ORDER BY id", g["ids"])]
            voci = [(f["titolo"], f["ruolo"], f["anno"]) for f in t["filmografia"]]
            if {v[2:5] for v in vecchie} != set(voci):
                film = vecchie, voci
        try:
            if jpeg and self._da_prendere("foto", attuale):
                nuovi["foto"] = _scrivi_immagine(self._p, "persone", pid, jpeg, scritte)
            with db:
                for c, v in (nuovi | ({} if riga["tmdb_id"] else {"tmdb_id": t["tmdb_id"]})).items():
                    db.execute(f"UPDATE persona SET {c} = ? WHERE id = ?", (v, pid))
                if film:
                    db.execute(f"DELETE FROM filmografia WHERE persona_id IN ({segni})", g["ids"])
                    db.executemany("INSERT INTO filmografia (persona_id, titolo, ruolo, anno) VALUES (?, ?, ?, ?)",
                                   [(pid, *v) for v in film[1]])
        except BaseException:
            for f in scritte:
                Path(f).unlink(missing_ok=True)
            raise
        self._prima += [(pid, c, riga[c], v) for c, v in nuovi.items()]
        if film:
            self._filmografie[pid] = g["ids"], film[0]
        return [*nuovi, *(["filmografia"] if film else [])]
