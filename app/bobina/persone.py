"""Archivio delle persone (attori e registi).

PerCiGal 2 ha più schede per la stessa persona (Robert De Niro ne ha 4) e voci del cast
senza scheda. Qui le schede con lo stesso nome vengono lette come una persona sola, senza
unirle nel database; restano separate se TMDb dice che sono persone diverse.
"""
from __future__ import annotations

import sqlite3
from pathlib import Path

from .archivio import (DatiNonValidi, _applica_immagine, _immagine, _inserisci, _testo, copia_di_sicurezza, nuovo_id)
from .config import Percorsi

TESTI = ("nome", "data_nascita", "luogo_nascita", "data_morte", "biografia")


def gruppi(db: sqlite3.Connection) -> list[dict]:
    per_nome: dict[str, list] = {}
    for r in db.execute("SELECT id, nome, foto, tmdb_id, length(COALESCE(biografia, '')) lunga FROM persona"):
        per_nome.setdefault(r["nome"].casefold(), []).append(r)
    fuori, di_id, di_nome = [], {}, {}
    for chiave, righe in per_nome.items():
        if len({r["tmdb_id"] for r in righe if r["tmdb_id"]}) > 1:
            insiemi: dict = {}
            for r in righe:
                insiemi.setdefault(r["tmdb_id"] or r["id"], []).append(r)
            insiemi = list(insiemi.values())
        else:
            insiemi = [righe]
        for insieme in insiemi:
            meglio = max(insieme, key=lambda r: (bool(r["foto"]), r["lunga"]))
            g = {"id": meglio["id"], "nome": meglio["nome"], "foto": meglio["foto"],
                 "tmdb_id": next((r["tmdb_id"] for r in insieme if r["tmdb_id"]), None),
                 "ids": [r["id"] for r in insieme], "film": set(), "serie": set(), "regia": False, "attore": False}
            fuori.append(g)
            di_id.update(dict.fromkeys(g["ids"], g))
            di_nome.setdefault(chiave, g)
    for tipo in ("film", "serie"):
        for r in db.execute(f"SELECT {tipo}_id titolo, persona_id, nome, lower(COALESCE(ruolo, '')) ruolo FROM {tipo}_persona"):
            g = di_id.get(r["persona_id"]) or di_nome.get(r["nome"].casefold())
            if g is None:
                g = {"id": None, "nome": r["nome"], "foto": None, "tmdb_id": None, "ids": [],
                     "film": set(), "serie": set(), "regia": False, "attore": False}
                fuori.append(g)
                di_nome[r["nome"].casefold()] = g
            g[tipo].add(r["titolo"])
            g["regia"] |= "regi" in r["ruolo"]
            g["attore"] |= "att" in r["ruolo"]
    return fuori


def trova(db: sqlite3.Connection, persona_id: str | None, nome: str | None) -> dict | None:
    tutti = gruppi(db)
    if persona_id:
        g = next((g for g in tutti if persona_id in g["ids"]), None)
        if g:
            return g
    chiave = (nome or "").casefold()
    return next((g for g in tutti if g["nome"].casefold() == chiave), None) if chiave else None


def scheda(db: sqlite3.Connection, persona_id: str | None, nome: str | None) -> dict | None:
    g = trova(db, persona_id, nome)
    if g is None:
        return None
    segni = ",".join("?" * len(g["ids"]))
    righe = db.execute(f"SELECT * FROM persona WHERE id IN ({segni})", g["ids"]).fetchall()
    righe.sort(key=lambda r: r["id"] != g["id"])     # prima la scheda più completa
    primo = lambda campo: next((r[campo] for r in righe if r[campo]), None)  # noqa: E731
    titoli = {}
    for tipo in ("film", "serie"):
        titoli[tipo] = []
        for r in db.execute(
                f"""SELECT t.id, t.titolo, t.anno, t.genere, t.locandina, x.persona_id, x.nome, x.ruolo, x.personaggio,
                           (SELECT s.posizione FROM supporto s WHERE s.{tipo}_id = t.id
                            ORDER BY CAST(s.posizione AS INTEGER) LIMIT 1) posizione,
                           (SELECT s.tipo FROM supporto s WHERE s.{tipo}_id = t.id
                            ORDER BY CAST(s.posizione AS INTEGER) LIMIT 1) tipo
                    FROM {tipo}_persona x JOIN {tipo} t ON t.id = x.{tipo}_id ORDER BY x.ordine"""):
            if r["id"] not in g[tipo] or not (r["persona_id"] in g["ids"] or (
                    r["nome"].casefold() == g["nome"].casefold() and r["persona_id"] is None)):
                continue
            parte = r["personaggio"] or r["ruolo"] or ""
            gia = next((t for t in titoli[tipo] if t["id"] == r["id"]), None)
            if gia is None:
                titoli[tipo].append({k: r[k] for k in ("id", "titolo", "anno", "genere", "locandina", "posizione", "tipo")}
                                    | {"parte": parte})
            elif parte and parte not in gia["parte"].split(", "):
                gia["parte"] = ", ".join(x for x in (gia["parte"], parte) if x)
        titoli[tipo].sort(key=lambda t: (-(t["anno"] or 0), t["titolo"]))
    viste, filmografia = set(), []
    for r in db.execute(f"SELECT titolo, ruolo, anno FROM filmografia WHERE persona_id IN ({segni}) ORDER BY id", g["ids"]):
        k = (r["titolo"].casefold(), r["anno"], r["ruolo"])
        if r["titolo"] and k not in viste:
            viste.add(k)
            filmografia.append(dict(r))
    filmografia.sort(key=lambda r: r["anno"] or "", reverse=True)
    return {"id": g["id"], "nome": g["nome"], "foto": g["foto"], "tmdb_id": g["tmdb_id"],
            "regia": g["regia"], "attore": g["attore"],
            **{k: primo(k) for k in TESTI[1:]}, **titoli, "filmografia": filmografia}


def salva(db: sqlite3.Connection, p: Percorsi, persona_id: str | None, nome: str | None, dati: dict,
          scaricate: dict[str, bytes] | None = None) -> dict:
    """Aggiorna la persona (creando la scheda se manca). Il nome cambia anche nel cast dei film."""
    g = trova(db, persona_id, nome)
    if g is None:
        raise KeyError(nome)
    valori = {k: _testo(dati[k]) for k in TESTI if k in dati}
    errori: dict[str, str] = {}
    if "nome" in valori and not valori["nome"]:
        errori["nome"] = "Il nome è obbligatorio."
    foto = (scaricate or {}).get(dati["foto_tmdb"]) if dati.get("foto_tmdb") else _immagine(dati, "foto", errori, "foto", {})
    filmografia = [(titolo, _testo(f.get("ruolo")), _testo(f.get("anno"))) for f in dati.get("filmografia") or []
                   if (titolo := _testo(f.get("titolo")))]
    if errori:
        raise DatiNonValidi(errori)
    if dati.get("tmdb_id"):
        valori["tmdb_id"] = int(dati["tmdb_id"])
    copia_di_sicurezza(db, p, "giornaliera")
    scritte: list[Path] = []
    try:
        with db:
            pid, nuovo_nome = g["id"], valori.pop("nome", None) or g["nome"]
            if pid is None:
                pid = nuovo_id(db, "persona")
                _inserisci(db, "persona", {"id": pid, "nome": g["nome"], "origine": "personale"})
                g["ids"] = [pid]
            for tipo in ("film", "serie"):
                # le voci del cast senza scheda si agganciano a questa persona
                for r in db.execute(f"SELECT rowid r, nome FROM {tipo}_persona WHERE persona_id IS NULL").fetchall():
                    if r["nome"].casefold() == g["nome"].casefold():
                        db.execute(f"UPDATE {tipo}_persona SET persona_id = ? WHERE rowid = ?", (pid, r["r"]))
            if nuovo_nome != g["nome"]:
                segni = ",".join("?" * len(g["ids"]))
                db.execute(f"UPDATE persona SET nome = ? WHERE id IN ({segni})", (nuovo_nome, *g["ids"]))
                for tipo in ("film", "serie"):
                    db.execute(f"UPDATE {tipo}_persona SET nome = ? WHERE persona_id IN ({segni})", (nuovo_nome, *g["ids"]))
            if valori:
                # un campo svuotato va tolto da tutte le schede doppie, altrimenti ricomparirebbe
                for k, v in valori.items():
                    ids = g["ids"] if v is None else [pid]
                    db.execute(f"UPDATE persona SET {k} = ? WHERE id IN ({','.join('?' * len(ids))})", (v, *ids))
            if filmografia:      # sostituisce quella di prima, anche nelle schede doppie
                db.execute(f"DELETE FROM filmografia WHERE persona_id IN ({','.join('?' * len(g['ids']))})", g["ids"])
                db.executemany("INSERT INTO filmografia (persona_id, titolo, ruolo, anno) VALUES (?, ?, ?, ?)",
                               [(pid, *f) for f in filmografia])
            if foto == b"":
                db.execute(f"UPDATE persona SET foto = NULL WHERE id IN ({','.join('?' * len(g['ids']))})", g["ids"])
            else:
                _applica_immagine(db, p, "persona", "foto", "persone", pid, foto, scritte)
    except BaseException:
        for f in scritte:
            f.unlink(missing_ok=True)
        raise
    return {"id": pid, "nome": nuovo_nome}
