"""Funzioni chiamate dall'interfaccia (window.pywebview.api.*).

Ogni metodo pubblico restituisce dati semplici (dict/list) convertibili in JSON.
pywebview chiama i metodi da thread diversi: l'accesso al database è serializzato.
"""
from __future__ import annotations

import os
import sqlite3
import tempfile
import threading
from datetime import date
from pathlib import Path

from . import __version__, archivio, copie, esporta, persone
from .aggiorna_persone import AggiornaPersone, mancanti
from .aggiornamenti import aggiorna_archivio
from .config import Percorsi
from .db import connetti, crea_schema, leggi_meta, scrivi_meta
from .generi import GENERI
from .immagini import ServerImmagini
from .migrazione import conteggi
from .tmdb import ErroreTmdb, Tmdb, chiave_plausibile

PREFERENZE = {
    "tema": ("scuro", "chiaro"),
    "testo": ("normale", "grande", "molto"),
    "copertine": ("grandi", "piccole", "elenco"),
    "ordine": ("titolo", "anno", "posizione", "recenti", "voto"),
}

# Ruoli di regia come li scriveva PerCiGal 2 ("Regia", "Regista", "regia attore")
_REGIA = "lower(trim(fp.ruolo)) LIKE '%regi%'"


class Api:
    def __init__(self, percorsi: Percorsi, immagini: ServerImmagini,
                 tmdb_url: tuple[str, str] | None = None) -> None:
        self._tmdb_url = tmdb_url or ()  # (api, immagini): solo per le prove con un TMDb finto
        self._p = percorsi
        self._img = immagini
        self._lock = threading.Lock()
        self._chiedi_file = None      # la finestra mette qui "Salva con nome"
        self._chiedi_dove_copiare = None
        self._chiedi_copia = None
        self._esportato: Path | None = None
        self._copia: dict | None = None      # copia completa o ripristino in corso: {fatti, totale, ferma}
        self._massivo: AggiornaPersone | None = None
        self._avvio = threading.Lock()
        self._chiuso = False
        self._db = connetti(percorsi.database) if percorsi.database.exists() else None
        if self._db is not None:
            aggiorna_archivio(self._db, percorsi)

    # --- stato -----------------------------------------------------------------
    def info(self) -> dict:
        base = {"versione": __version__, "cartella_dati": str(self._p.base), "url_immagini": self._img.url_base,
                "generi": [{"nome": g, "tmdb": c is not None} for g, c in GENERI.items()]}
        if self._db is None:
            return base | {"stato": "vuoto"}
        with self._lock:
            c = conteggi(self._db) | {"persona": len(persone.gruppi(self._db))}
            per_tipo = {r["tipo"] or "Altro": r["n"] for r in self._db.execute(
                "SELECT tipo, COUNT(*) n FROM supporto WHERE film_id IS NOT NULL GROUP BY tipo ORDER BY n DESC")}
            img = self._db.execute(
                "SELECT (SELECT COUNT(locandina) FROM film) + (SELECT COUNT(copertina) FROM supporto)"
                " + (SELECT COUNT(foto) FROM persona)").fetchone()[0]
            migrato = leggi_meta(self._db, "migrato_il")
            ha_chiave = bool(self._chiave())
            copiato = leggi_meta(self._db, "ultima_copia_completa")
        return base | {"stato": "pronto", "conteggi": c, "supporti_per_tipo": per_tipo,
                       "immagini": img, "migrato_il": migrato, "chiave_tmdb": ha_chiave, "ultima_copia_completa": copiato}

    def ultimi_film(self, quanti: int = 12) -> list[dict]:
        if self._db is None:
            return []
        quanti = max(1, min(int(quanti), 50))
        with self._lock:
            righe = self._db.execute(
                """SELECT f.id, f.titolo, f.anno, f.genere, f.locandina,
                          (SELECT s.posizione FROM supporto s WHERE s.film_id = f.id ORDER BY s.posizione LIMIT 1) posizione,
                          (SELECT s.tipo FROM supporto s WHERE s.film_id = f.id ORDER BY s.posizione LIMIT 1) tipo
                   FROM film f ORDER BY f.creato_il DESC LIMIT ?""", (quanti,)).fetchall()
        return [dict(r) for r in righe]

    # --- film -------------------------------------------------------------------------
    def elenco_film(self) -> list[dict]:
        """Tutti i film, con quanto serve a griglia, filtri, ordinamento e ricerca."""
        if self._db is None:
            return []
        with self._lock:
            righe = self._db.execute(
                f"""SELECT f.id, f.titolo, f.titolo_originale, f.anno, f.genere, f.voto, f.locandina, f.creato_il, f.tmdb_id,
                          s.posizione, s.tipo,
                          (SELECT group_concat(fp.nome, '|') FROM film_persona fp WHERE fp.film_id = f.id) persone,
                          (SELECT group_concat(fp.nome, ', ') FROM film_persona fp WHERE fp.film_id = f.id AND {_REGIA}) regia
                   FROM film f
                   LEFT JOIN supporto s ON s.id = (SELECT s2.id FROM supporto s2 WHERE s2.film_id = f.id
                                                    ORDER BY CAST(s2.posizione AS INTEGER) LIMIT 1)""").fetchall()
        return [dict(r) for r in righe]

    def scheda_film(self, film_id: str) -> dict | None:
        if self._db is None:
            return None
        with self._lock:
            f = self._db.execute("SELECT * FROM film WHERE id = ?", (film_id,)).fetchone()
            if f is None:
                return None
            comuni = self._supporti_e_persone("film", film_id)
        return dict(f) | comuni

    def _supporti_e_persone(self, tipo: str, titolo_id: str) -> dict:
        """Da chiamare con il lock già preso."""
        supporti = self._db.execute(
            f"SELECT * FROM supporto WHERE {tipo}_id = ? ORDER BY CAST(posizione AS INTEGER)", (titolo_id,)).fetchall()
        righe = [dict(r) for r in self._db.execute(
            f"""SELECT fp.persona_id, fp.nome, fp.ruolo, fp.personaggio, p.foto, ({_REGIA}) regia
                FROM {tipo}_persona fp LEFT JOIN persona p ON p.id = fp.persona_id
                WHERE fp.{tipo}_id = ? ORDER BY fp.ordine, fp.rowid""", (titolo_id,))]
        return {
            "supporti": [dict(s) for s in supporti],
            "persone": righe,   # tutte, nell'ordine salvato
            "regia": [r for r in righe if r["regia"]],
            "cast": [r for r in righe if not r["regia"]],
        }

    def posizione_suggerita(self) -> str:
        with self._lock:
            return archivio.posizione_suggerita(self._db)

    def salva_film(self, film_id: str | None, dati: dict) -> dict:
        return self._salva("film", film_id, dati)

    def _salva(self, tipo: str, titolo_id: str | None, dati: dict) -> dict:
        """{ok, id, avviso} oppure {ok: False, errori: {campo: messaggio}}."""
        if self._db is None:
            return {"ok": False, "errori": {"": "Non c'è nessun archivio aperto."}}
        # Prima la rete (lenta), poi il database: così la lettura dell'archivio non resta bloccata
        richieste = {r["foto_tmdb"]: "w185" for r in dati.get("persone") or [] if r.get("foto_tmdb")}
        if dati.get("locandina_tmdb"):
            richieste[dati["locandina_tmdb"]] = "w780"
        scaricate = self._tmdb().scarica(richieste)
        try:
            with self._lock:
                fid = archivio.salva_titolo(self._db, self._p, tipo, titolo_id, dati, scaricate)
        except archivio.DatiNonValidi as e:
            return {"ok": False, "errori": e.errori}
        except KeyError:
            return {"ok": False, "errori": {"": "Questo titolo non è più in archivio."}}
        mancanti = len(richieste) - len(scaricate)
        avviso = None
        if dati.get("locandina_tmdb") and dati["locandina_tmdb"] not in scaricate:
            avviso = "Salvato, ma non sono riuscito a scaricare la locandina."
        elif mancanti:
            avviso = "Salvato, ma alcune foto degli attori non sono state scaricate."
        return {"ok": True, "id": fid, "avviso": avviso}

    def elimina_film(self, film_id: str) -> bool:
        if self._db is None:
            return False
        with self._lock:
            return archivio.elimina_film(self._db, self._p, film_id)

    # --- serie TV -----------------------------------------------------------------------
    def elenco_serie(self) -> list[dict]:
        if self._db is None:
            return []
        with self._lock:
            righe = self._db.execute(
                f"""SELECT s.id, s.titolo, s.titolo_originale, s.anno, s.genere, s.voto, s.locandina, s.tmdb_id, s.creato_il,
                          d.posizione, d.tipo,
                          (SELECT COUNT(*) FROM stagione st WHERE st.serie_id = s.id) stagioni,
                          (SELECT COUNT(*) FROM episodio e JOIN stagione st ON st.id = e.stagione_id WHERE st.serie_id = s.id) episodi,
                          (SELECT group_concat(fp.nome, '|') FROM serie_persona fp WHERE fp.serie_id = s.id) persone
                   FROM serie s
                   LEFT JOIN supporto d ON d.id = (SELECT d2.id FROM supporto d2 WHERE d2.serie_id = s.id
                                                    ORDER BY CAST(d2.posizione AS INTEGER) LIMIT 1)""").fetchall()
        return [dict(r) for r in righe]

    def scheda_serie(self, serie_id: str) -> dict | None:
        if self._db is None:
            return None
        with self._lock:
            s = self._db.execute("SELECT * FROM serie WHERE id = ?", (serie_id,)).fetchone()
            if s is None:
                return None
            comuni = self._supporti_e_persone("serie", serie_id)
            stagioni = [dict(r) | {"episodi": []} for r in self._db.execute(
                "SELECT * FROM stagione WHERE serie_id = ? ORDER BY numero, rowid", (serie_id,))]
            per_id = {st["id"]: st for st in stagioni}
            for e in self._db.execute("SELECT e.* FROM episodio e JOIN stagione st ON st.id = e.stagione_id"
                                      " WHERE st.serie_id = ? ORDER BY e.numero, e.rowid", (serie_id,)):
                per_id[e["stagione_id"]]["episodi"].append(dict(e))
        s = dict(s)
        return s | {"trama": s.pop("descrizione")} | comuni | {"stagioni": stagioni}

    def salva_serie(self, serie_id: str | None, dati: dict) -> dict:
        return self._salva("serie", serie_id, dati)

    def elimina_serie(self, serie_id: str) -> bool:
        if self._db is None:
            return False
        with self._lock:
            return archivio.elimina_titolo(self._db, self._p, "serie", serie_id)

    # --- persone ------------------------------------------------------------------------
    def elenco_persone(self) -> list[dict]:
        if self._db is None:
            return []
        with self._lock:
            tutti = persone.gruppi(self._db)
        return [{k: g[k] for k in ("id", "nome", "foto", "regia", "attore")}
                | {"film": len(g["film"]), "serie": len(g["serie"])} for g in tutti]

    def scheda_persona(self, persona_id: str | None, nome: str | None = None) -> dict | None:
        if self._db is None:
            return None
        with self._lock:
            return persone.scheda(self._db, persona_id, nome)

    def salva_persona(self, persona_id: str | None, nome: str | None, dati: dict) -> dict:
        if self._db is None:
            return {"ok": False, "errori": {"": "Non c'è nessun archivio aperto."}}
        scaricate = self._tmdb().scarica({dati["foto_tmdb"]: "h632"}) if dati.get("foto_tmdb") else {}
        try:
            with self._lock:
                r = persone.salva(self._db, self._p, persona_id, nome, dati, scaricate)
        except archivio.DatiNonValidi as e:
            return {"ok": False, "errori": e.errori}
        except KeyError:
            return {"ok": False, "errori": {"": "Questa persona non è più in archivio."}}
        avviso = "Salvato, ma non sono riuscito a scaricare la foto." if dati.get("foto_tmdb") and not scaricate else None
        return {"ok": True, **r, "avviso": avviso}

    def persona_tmdb(self, persona_id: str | None, nome: str | None = None) -> dict:
        """Dati da TMDb, o dati None se non si riconosce la persona con certezza."""
        with self._lock:
            g = persone.trova(self._db, persona_id, nome)
            if g is None:
                return {"ok": False, "errore": "Questa persona non è più in archivio.", "chiave": False}
            codici = {}
            for tipo in ("film", "serie"):
                tutti = {r["id"]: r["tmdb_id"] for r in self._db.execute(f"SELECT id, tmdb_id FROM {tipo} WHERE tmdb_id IS NOT NULL")}
                codici[tipo] = {tutti[i] for i in g[tipo] if i in tutti}
        return self._chiedi(lambda t: t.persona(g["nome"], g["tmdb_id"], codici["film"], codici["serie"]))

    # --- persone: aggiornamento di tutte insieme --------------------------------------------
    def persone_da_completare(self) -> dict:
        if self._db is None:
            return {"totale": 0, "foto": 0, "data_nascita": 0, "data_morte": 0}
        with self._lock:
            return mancanti(self._db)

    def aggiorna_persone_avvia(self, campi: list[str], sostituisci: bool = False) -> dict:
        """Parte in un thread e torna subito; l'avanzamento si legge con aggiorna_persone_stato."""
        if self._db is None:
            return {"ok": False, "errore": "Non c'è nessun archivio aperto.", "chiave": False}
        with self._avvio:
            if self._massivo and self._massivo.attivo:
                return {"ok": False, "errore": "Un aggiornamento è già in corso.", "chiave": False}
            if self._copia:
                return {"ok": False, "errore": "Una copia di sicurezza è in corso: aspetta che finisca.", "chiave": False}
            r = self._chiedi(lambda t: t.verifica())      # chiave e collegamento, prima di cominciare
            if not r["ok"]:
                return r
            self._massivo = AggiornaPersone(self._db, self._lock, self._p, self._tmdb(), campi, bool(sostituisci)).avvia()
        return {"ok": True}

    def aggiorna_persone_stato(self) -> dict | None:
        return self._massivo.stato() if self._massivo else None

    def aggiorna_persone_ferma(self) -> bool:
        if self._massivo:
            self._massivo.ferma()
        return True

    def aggiorna_persone_annulla(self) -> bool:
        return bool(self._massivo and self._massivo.annulla())

    def aggiorna_persone_chiudi(self) -> bool:
        """Il riepilogo è stato letto: da qui in poi non si può più annullare."""
        if self._massivo and not self._massivo.attivo:
            self._massivo = None
        return True

    # --- stampa ed esportazione ------------------------------------------------------------
    def dati_stampa(self) -> list[dict]:
        if self._db is None:
            return []
        with self._lock:
            return esporta.per_stampa(self._db)

    def esporta_excel(self) -> dict:
        if self._db is None:
            return {"ok": False, "errore": "Non c'è nessun archivio aperto."}
        nome = f"Bobina {date.today().isoformat()}.xlsx"
        if self._chiedi_file:
            scelto = self._chiedi_file(nome)
            if not scelto:
                return {"ok": False, "annullato": True}
            dest = Path(scelto)
            if dest.suffix.lower() != ".xlsx":
                dest = dest.with_name(dest.name + ".xlsx")
        else:                                # nel browser di sviluppo non c'è la finestra "Salva con nome"
            dest = self._p.base / "esportazioni" / nome
            dest.parent.mkdir(exist_ok=True)
        with self._lock:
            wb = esporta.crea_excel(self._db)
        try:
            esporta.salva_excel(wb, dest)
        except PermissionError:
            return {"ok": False, "errore": "Non posso scrivere il file. Se è aperto in Excel chiudilo e riprova, oppure scegli un'altra cartella."}
        except OSError:
            return {"ok": False, "errore": "Non sono riuscito a salvare il file. Prova con un'altra cartella."}
        self._esportato = dest
        return {"ok": True, "percorso": str(dest)}

    def apri_esportazione(self) -> bool:
        """Apre l'ultimo file esportato, e solo quello."""
        if self._esportato is None or not self._esportato.exists():
            return False
        try:
            os.startfile(self._esportato)
        except OSError:
            return False
        return True

    # --- primo avvio ------------------------------------------------------------------------
    def crea_archivio(self) -> bool:
        """Comincia una collezione vuota. Se un archivio c'è già non fa nulla."""
        with self._lock:
            if self._db is not None or self._chiuso or self._copia or self._p.database.exists():
                return False
            self._p.crea()
            db = connetti(self._p.database)
            try:
                crea_schema(db)
            except BaseException:
                db.close()
                self._p.database.unlink(missing_ok=True)
                raise
            self._db = db
        return True

    # --- copie di sicurezza ---------------------------------------------------------------
    def copie_di_sicurezza(self) -> list[dict]:
        return copie.elenco(self._p)

    def apri_cartella_dati(self) -> bool:
        try:
            os.startfile(self._p.base)
        except OSError:
            return False
        return True

    def copia_stato(self) -> dict | None:
        """Avanzamento della copia completa o del ripristino da file, in byte."""
        c = self._copia
        return {k: c[k] for k in ("fatti", "totale")} if c else None

    def copia_ferma(self) -> bool:
        if self._copia:
            self._copia["ferma"] = True
        return True

    def _avanza(self, fatti: int, totale: int) -> bool:
        self._copia.update(fatti=fatti, totale=totale)
        return not self._copia["ferma"]

    def _lavoro_copia(self, funzione) -> dict:
        """Una copia o un ripristino alla volta, con gli errori già tradotti per l'interfaccia."""
        with self._avvio:
            if self._copia:
                return {"ok": False, "errore": "Una copia è già in corso."}
            if self._massivo and self._massivo.attivo:
                return {"ok": False, "errore": "Sto aggiornando attori e registi: aspetta che finisca, oppure fermalo."}
            self._copia = {"fatti": 0, "totale": 0, "ferma": False}
        try:
            return {"ok": True} | (funzione() or {})
        except copie.Fermata:
            return {"ok": False, "annullato": True}
        except copie.CopiaNonValida as e:
            return {"ok": False, "errore": str(e)}
        except (OSError, sqlite3.Error):
            return {"ok": False, "errore": "Non ci sono riuscito. Controlla che il disco sia collegato e che ci sia abbastanza spazio."}
        finally:
            self._copia = None

    def copia_completa(self) -> dict:
        """Database e immagini in un solo file .7z, dove sceglie l'utente."""
        if self._db is None:
            return {"ok": False, "errore": "Non c'è nessun archivio aperto."}
        nome = f"Collezione di Bobina {date.today().isoformat()}.7z"
        if self._chiedi_dove_copiare:
            scelto = self._chiedi_dove_copiare(nome)
            if not scelto:
                return {"ok": False, "annullato": True}
            dest = Path(scelto)
            if dest.suffix.lower() != ".7z":
                dest = dest.with_name(dest.name + ".7z")
        else:
            dest = self._p.base / "esportazioni" / nome
            dest.parent.mkdir(exist_ok=True)

        def copia():
            with tempfile.TemporaryDirectory(dir=self._p.base, prefix="copia-") as t:
                foto = Path(t) / "bobina.sqlite"
                with self._lock:
                    if self._db is None:
                        raise copie.Fermata
                    copie.fotografa(self._db, foto)
                copie.crea_completa(foto, self._p, dest, self._avanza)
            with self._lock:
                if self._db is not None:
                    scrivi_meta(self._db, "ultima_copia_completa", date.today().isoformat())
            return {"percorso": str(dest)}

        return self._lavoro_copia(copia)

    def ripristina_copia(self, nome: str) -> dict:
        """Torna a una delle copie automatiche."""
        if self._db is None:
            return {"ok": False, "errore": "Non c'è nessun archivio aperto."}

        def torna():
            with self._lock:
                copie.ripristina(self._db, self._p, str(nome))
            self._massivo = None         # «Annulla le modifiche» si riferiva all'archivio di prima

        return self._lavoro_copia(torna)

    def ripristina_da_file(self) -> dict:
        """Torna a una copia completa scelta dall'utente. Funziona anche senza un archivio (programma appena installato)."""
        if not self._chiedi_copia:
            return {"ok": False, "errore": "Si può fare solo dalla finestra di Bobina."}
        scelto = self._chiedi_copia()
        if not scelto:
            return {"ok": False, "annullato": True}

        def torna():
            nuovo = copie.apri_completa(Path(scelto), self._p, self._avanza)
            with self._lock:
                if self._db is None:
                    if self._chiuso:
                        nuovo.close()
                        raise copie.Fermata
                    db = connetti(self._p.database)
                    try:
                        copie.rimetti_completa(db, self._p, nuovo)
                    except BaseException:
                        db.close()
                        self._p.database.unlink(missing_ok=True)
                        raise
                    self._db = db
                else:
                    copie.rimetti_completa(self._db, self._p, nuovo)
            self._massivo = None

        return self._lavoro_copia(torna)

    # --- TMDb -------------------------------------------------------------------------
    def _chiave(self) -> str:
        """Da chiamare con il lock già preso."""
        return leggi_meta(self._db, "tmdb_chiave", "") if self._db is not None else ""

    def _tmdb(self, chiave: str | None = None) -> Tmdb:
        if chiave is None:
            with self._lock:
                chiave = self._chiave()
        return Tmdb(chiave, *self._tmdb_url)

    def _chiedi(self, funzione, chiave: str | None = None) -> dict:
        try:
            t = self._tmdb(chiave)
            if not t.ha_chiave:
                raise ErroreTmdb("Manca la chiave di TMDb: inseriscila in Impostazioni.", chiave=True)
            return {"ok": True, "dati": funzione(t)}
        except ErroreTmdb as e:
            return {"ok": False, "errore": str(e), "chiave": e.chiave}

    def imposta_chiave_tmdb(self, chiave: str) -> dict:
        """Controlla la chiave con TMDb e la salva. Vuota = la toglie. Non viene mai riletta dall'interfaccia."""
        chiave = (chiave or "").strip()
        if self._db is None:
            return {"ok": False, "errore": "Non c'è nessun archivio aperto.", "chiave": True}
        if chiave:
            if not chiave_plausibile(chiave):
                return {"ok": False, "chiave": True,
                        "errore": "Questa non sembra una chiave di TMDb. Copiala per intero, senza spazi."}
            r = self._chiedi(lambda t: t.verifica(), chiave)
            if not r["ok"]:
                return r
        with self._lock:
            scrivi_meta(self._db, "tmdb_chiave", chiave)
        return {"ok": True}

    def cerca_tmdb(self, titolo: str, anno: int | None = None, tipo: str = "film") -> dict:
        return self._chiedi(lambda t: t.cerca(str(titolo).strip(), anno, tipo))

    def film_tmdb(self, tmdb_id: int) -> dict:
        return self._chiedi(lambda t: t.film(tmdb_id))

    def serie_tmdb(self, tmdb_id: int) -> dict:
        return self._chiedi(lambda t: t.serie(tmdb_id))

    # --- preferenze ---------------------------------------------------------------
    def preferenze(self) -> dict:
        valori = {k: v[0] for k, v in PREFERENZE.items()}
        if self._db is not None:
            with self._lock:
                for k in PREFERENZE:
                    valori[k] = leggi_meta(self._db, f"pref_{k}", valori[k])
        return valori

    def imposta_preferenza(self, chiave: str, valore: str) -> bool:
        if chiave not in PREFERENZE or valore not in PREFERENZE[chiave] or self._db is None:
            return False
        with self._lock:
            scrivi_meta(self._db, f"pref_{chiave}", valore)
        return True

    def chiudi(self) -> None:
        self._chiuso = True
        self.copia_ferma()
        if self._massivo:
            self._massivo.ferma()
        if self._db is not None:
            with self._lock:
                self._db.close()
                self._db = None
