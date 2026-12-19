"""Scrittura nell'archivio: aggiunta, modifica ed eliminazione dei film.

Regole:
- Si aggiornano solo i campi ricevuti: quelli che l'interfaccia non mostra restano intatti.
- Le immagini non vengono mai sovrascritte né cancellate: ogni immagine nuova ha un nome
  nuovo. Così una copia di sicurezza del database resta sempre ripristinabile.
"""
from __future__ import annotations

import base64
import binascii
import io
import sqlite3
from datetime import datetime, timedelta
from pathlib import Path

from PIL import Image, ImageOps

from .config import Percorsi
from .generi import decodifica

TESTI_FILM = ("titolo", "titolo_originale", "secondo_titolo", "data_uscita", "genere", "nazione",
              "distribuzione", "produzione", "trama", "note")
NUMERI_FILM = {"anno": (1880, 2100), "durata_min": (1, 5000), "voto": (0, 10), "tmdb_id": (1, 10**10)}
TESTI_SERIE = ("titolo", "titolo_originale", "genere", "nazione", "produzione", "trama", "note")
NUMERI_SERIE = {k: NUMERI_FILM[k] for k in ("anno", "voto", "tmdb_id")}
# tipo → campi accettati e cartella delle locandine; tabelle e colonne prendono il nome dal tipo
TITOLI = {"film": (TESTI_FILM, NUMERI_FILM, "locandine"), "serie": (TESTI_SERIE, NUMERI_SERIE, "serie")}
TESTI_SUPPORTO = ("tipo", "posizione", "audio", "sottotitoli", "codice_a_barre")
NUMERI_SUPPORTO = {"numero_dischi": (0, 999), "qualita_audio": (0, 10), "qualita_video": (0, 10)}

MAX_IMMAGINE = 40 * 1024 * 1024
LATO_MASSIMO = 2400
COPIE_TENUTE = 10


class DatiNonValidi(Exception):
    """errori: {campo: messaggio}, da mostrare accanto ai campi."""

    def __init__(self, errori: dict[str, str]) -> None:
        super().__init__("; ".join(errori.values()))
        self.errori = errori


# --- valori ---------------------------------------------------------------------

def _testo(v) -> str | None:
    return (str(v).strip() or None) if v is not None else None


def _valori(dati: dict, testi, numeri: dict, errori: dict, prefisso: str = "") -> dict:
    fuori = {k: _testo(dati[k]) for k in testi if k in dati}
    for k, (minimo, massimo) in numeri.items():
        if k not in dati:
            continue
        s = _testo(dati[k])
        if s is None:
            fuori[k] = None
        elif s.isascii() and s.isdigit() and minimo <= int(s) <= massimo:
            fuori[k] = int(s)
        else:
            errori[prefisso + k] = f"Scrivi un numero intero fra {minimo} e {massimo}."
    return fuori


def _aggiorna(db: sqlite3.Connection, tabella: str, id_: str, valori: dict) -> None:
    if valori:
        campi = ", ".join(f"{k} = ?" for k in valori)
        db.execute(f"UPDATE {tabella} SET {campi} WHERE id = ?", (*valori.values(), id_))


def _inserisci(db: sqlite3.Connection, tabella: str, valori: dict) -> None:
    db.execute(f"INSERT INTO {tabella} ({', '.join(valori)}) VALUES ({', '.join('?' * len(valori))})",
               tuple(valori.values()))


def nuovo_id(db: sqlite3.Connection, tabella: str) -> str:
    """Stesso formato di PerCiGal 2: data e ora fino ai microsecondi."""
    t = datetime.now()
    while True:
        i = t.strftime("%Y%m%d%H%M%S%f")
        if not db.execute(f"SELECT 1 FROM {tabella} WHERE id = ?", (i,)).fetchone():
            return i
        t += timedelta(microseconds=1)


# --- immagini ---------------------------------------------------------------------

def da_data_url(s: str) -> bytes:
    try:
        testa, corpo = s.split(",", 1)
        if not testa.startswith("data:image/") or not testa.endswith(";base64"):
            raise ValueError
        if len(corpo) > MAX_IMMAGINE * 4 // 3 + 4:
            raise ValueError
        return base64.b64decode(corpo, validate=True)
    except (ValueError, AttributeError, binascii.Error):
        raise ValueError("immagine non valida") from None


def prepara_immagine(dati: bytes) -> bytes:
    """Controlla che sia davvero un'immagine e la converte in JPEG, raddrizzata e non enorme."""
    try:
        with Image.open(io.BytesIO(dati)) as im:
            im = ImageOps.exif_transpose(im)
            if im.mode in ("RGBA", "LA", "P"):
                im = im.convert("RGBA")
                sfondo = Image.new("RGBA", im.size, "white")
                im = Image.alpha_composite(sfondo, im)
            im = im.convert("RGB")
            im.thumbnail((LATO_MASSIMO, LATO_MASSIMO), Image.Resampling.LANCZOS)
            fuori = io.BytesIO()
            im.save(fuori, "JPEG", quality=92, optimize=True)
            return fuori.getvalue()
    except (OSError, ValueError, SyntaxError, Image.DecompressionBombError):
        raise ValueError("immagine non valida") from None


def _scrivi_immagine(p: Percorsi, cartella: str, id_: str, jpeg: bytes, scritte: list[Path]) -> str:
    marca = datetime.now().strftime("%Y%m%d%H%M%S%f")
    rel = f"{cartella}/{id_}-{marca}.jpg"
    dest = p.immagini / rel
    dest.parent.mkdir(parents=True, exist_ok=True)
    scritte.append(dest)
    dest.write_bytes(jpeg)
    return rel


# --- copie di sicurezza -------------------------------------------------------------

def copia_di_sicurezza(db: sqlite3.Connection, p: Percorsi, motivo: str) -> Path:
    """Copia del database. motivo 'giornaliera': una al giorno; altrimenti sempre una nuova."""
    p.backup.mkdir(parents=True, exist_ok=True)
    marca = datetime.now().strftime("%Y-%m-%d" if motivo == "giornaliera" else "%Y-%m-%d_%H%M%S%f")
    dest = p.backup / f"bobina_{motivo}_{marca}.sqlite"
    if dest.exists():
        return dest
    tmp = dest.with_suffix(".tmp")
    tmp.unlink(missing_ok=True)
    copia = sqlite3.connect(tmp)
    try:
        db.backup(copia)
    finally:
        copia.close()
    tmp.replace(dest)
    for vecchia in sorted(p.backup.glob(f"bobina_{motivo}_*.sqlite"))[:-COPIE_TENUTE]:
        vecchia.unlink(missing_ok=True)
    return dest


# --- film ---------------------------------------------------------------------------

def posizione_suggerita(db: sqlite3.Connection) -> str:
    """Il numero dopo l'ultimo usato. I salti enormi (un 3389 dopo il 480) sono refusi: si ignorano."""
    ultimo = 0
    for (n,) in db.execute("SELECT DISTINCT CAST(posizione AS INTEGER) n FROM supporto"
                           " WHERE posizione GLOB '[0-9]*' ORDER BY n"):
        if n - ultimo > 100 and ultimo:
            break
        ultimo = n
    return f"{ultimo + 1:03d}"


def _persona(db: sqlite3.Connection, p: Percorsi, riga: dict, foto: dict[str, bytes], scritte: list[Path]) -> str:
    """ID della persona: già in archivio (per TMDb o per nome) oppure appena creata."""
    nome, tmdb_id = _testo(riga.get("nome")), riga.get("tmdb_id")
    r = None
    if tmdb_id:
        r = db.execute("SELECT id, foto FROM persona WHERE tmdb_id = ?", (tmdb_id,)).fetchone()
    if r is None:
        # casefold in Python: lower() di SQLite non tratta le lettere accentate
        trovati = [x for x in db.execute("SELECT id, nome, foto, tmdb_id FROM persona")
                   if x["nome"].casefold() == nome.casefold() and not (tmdb_id and x["tmdb_id"])]
        r = trovati[0] if trovati else None
        if r is not None and tmdb_id:
            db.execute("UPDATE persona SET tmdb_id = ? WHERE id = ?", (tmdb_id, r["id"]))
    if r is None:
        pid, ha_foto = nuovo_id(db, "persona"), False
        _inserisci(db, "persona", {"id": pid, "nome": nome, "tmdb_id": tmdb_id, "origine": "personale"})
    else:
        pid, ha_foto = r["id"], bool(r["foto"])
    if not ha_foto and (jpeg := foto.get(riga.get("foto_tmdb") or "")):
        db.execute("UPDATE persona SET foto = ? WHERE id = ?",
                   (_scrivi_immagine(p, "persone", pid, jpeg, scritte), pid))
    return pid


def salva_film(db, p, film_id, dati, scaricate=None) -> str:
    return salva_titolo(db, p, "film", film_id, dati, scaricate)


def salva_titolo(db: sqlite3.Connection, p: Percorsi, tipo: str, titolo_id: str | None, dati: dict,
                 scaricate: dict[str, bytes] | None = None) -> str:
    """Crea (titolo_id None) o modifica un film o una serie. `scaricate`: immagini TMDb già pronte, per percorso."""
    testi, numeri, cartella = TITOLI[tipo]
    scaricate = scaricate or {}
    errori: dict[str, str] = {}
    valori = _valori(dati, testi, numeri, errori)
    if (titolo_id is None or "titolo" in dati) and not valori.get("titolo"):
        errori["titolo"] = "Il titolo è obbligatorio."

    if valori.get("genere"):
        try:
            valori["genere"] = decodifica(valori["genere"])
        except ValueError as e:
            errori["genere"] = f"«{e}» non è nell'elenco dei generi."

    supporti = dati.get("supporti")
    propri = {r["id"] for r in db.execute(f"SELECT id FROM supporto WHERE {tipo}_id = ?", (titolo_id,))}
    righe_supporto = []
    for i, s in enumerate(supporti or []):
        v = _valori(s, TESTI_SUPPORTO, NUMERI_SUPPORTO, errori, f"supporti.{i}.")
        if s.get("id") and s["id"] not in propri:
            errori[f"supporti.{i}.tipo"] = "Questo disco appartiene a un altro titolo."
        if not s.get("id") and not v.get("tipo"):
            errori[f"supporti.{i}.tipo"] = "Scegli il tipo di supporto."
        righe_supporto.append((s, v, _immagine(s, "copertina", errori, f"supporti.{i}.copertina", scaricate)))
    locandina = _immagine(dati, "locandina", errori, "locandina", scaricate)
    for i, r in enumerate(dati.get("persone") or []):
        if not _testo(r.get("nome")):
            errori[f"persone.{i}.nome"] = "Scrivi il nome, oppure togli la riga."
    stagioni = _leggi_stagioni(dati["stagioni"] or [], errori) if tipo == "serie" and "stagioni" in dati else None
    if errori:
        raise DatiNonValidi(errori)
    if tipo == "serie" and "trama" in valori:
        valori["descrizione"] = valori.pop("trama")

    if titolo_id is not None and not db.execute(f"SELECT 1 FROM {tipo} WHERE id = ?", (titolo_id,)).fetchone():
        raise KeyError(titolo_id)

    copia_di_sicurezza(db, p, "giornaliera")
    adesso = datetime.now().isoformat(timespec="milliseconds")
    scritte: list[Path] = []
    try:
        with db:
            if titolo_id is None:
                titolo_id = nuovo_id(db, tipo)
                valori |= {"creato_il": adesso, "modificato_il": adesso}
                if tipo == "film":
                    valori["progressivo"] = db.execute("SELECT COALESCE(MAX(progressivo), 0) + 1 FROM film").fetchone()[0]
                    valori["stato"] = "Archiviato"
                _inserisci(db, tipo, {"id": titolo_id, **valori})
            else:
                _aggiorna(db, tipo, titolo_id, valori | {"modificato_il": adesso})
            _applica_immagine(db, p, tipo, "locandina", cartella, titolo_id, locandina, scritte)

            if supporti is not None:
                tenuti = set()
                for s, v, copertina in righe_supporto:
                    sid = s.get("id")
                    if sid:
                        _aggiorna(db, "supporto", sid, v)
                    else:
                        sid = nuovo_id(db, "supporto")
                        _inserisci(db, "supporto", {"id": sid, f"{tipo}_id": titolo_id, **v})
                    tenuti.add(sid)
                    _applica_immagine(db, p, "supporto", "copertina", "copertine", sid, copertina, scritte)
                for sid in propri - tenuti:
                    db.execute("DELETE FROM supporto WHERE id = ?", (sid,))

            if "persone" in dati:
                _salva_persone(db, p, tipo, titolo_id, dati["persone"] or [], scaricate, scritte)
            if stagioni is not None:
                _salva_stagioni(db, titolo_id, stagioni, adesso)
    except BaseException:
        for f in scritte:
            f.unlink(missing_ok=True)
        raise
    return titolo_id


def _leggi_stagioni(righe: list[dict], errori: dict) -> list[tuple[dict, list[dict]]]:
    numero, anno = {"numero": (0, 9999)}, NUMERI_FILM["anno"]
    fuori = []
    for i, s in enumerate(righe):
        v = _valori(s, ("titolo",), numero | {"anno": anno}, errori, f"stagioni.{i}.")
        episodi = [_valori(e, ("titolo", "titolo_originale", "trama", "locandina"),
                           numero | {"durata_min": (1, 5000), "voto": (0, 10)}, errori, f"stagioni.{i}.episodi.{j}.")
                   for j, e in enumerate(s.get("episodi") or [])]
        fuori.append((v, episodi))
    return fuori


def _salva_stagioni(db, serie_id, stagioni, adesso) -> None:
    db.execute("DELETE FROM stagione WHERE serie_id = ?", (serie_id,))   # gli episodi seguono (CASCADE)
    for v, episodi in stagioni:
        sid = nuovo_id(db, "stagione")
        _inserisci(db, "stagione", {"id": sid, "serie_id": serie_id, **v, "creato_il": adesso, "modificato_il": adesso})
        for e in episodi:
            _inserisci(db, "episodio", {"id": nuovo_id(db, "episodio"), "stagione_id": sid, **e})


def _salva_persone(db, p, tipo, titolo_id, righe, foto, scritte) -> None:
    prima = {(r["persona_id"], r["nome"]) for r in
             db.execute(f"SELECT persona_id, nome FROM {tipo}_persona WHERE {tipo}_id = ?", (titolo_id,))}
    db.execute(f"DELETE FROM {tipo}_persona WHERE {tipo}_id = ?", (titolo_id,))
    for ordine, r in enumerate(righe):
        nome = _testo(r["nome"])
        # voce già presente e non rinominata: mantiene il suo legame (anche se non ha una scheda persona)
        pid = r.get("persona_id") if (r.get("persona_id"), nome) in prima else _persona(db, p, r, foto, scritte)
        db.execute(f"INSERT INTO {tipo}_persona ({tipo}_id, persona_id, nome, ruolo, personaggio, ordine)"
                   " VALUES (?,?,?,?,?,?)",
                   (titolo_id, pid, nome, _testo(r.get("ruolo")), _testo(r.get("personaggio")), ordine))


def _immagine(dati: dict, campo: str, errori: dict, chiave: str, scaricate: dict[str, bytes]):
    """None = lascia com'è; b"" = togli; bytes = immagine nuova."""
    if campo == "locandina" and dati.get("locandina_tmdb"):
        return scaricate.get(dati["locandina_tmdb"])   # se il download è fallito resta quella di prima
    nuova = dati.get(f"{campo}_nuova")
    if nuova:
        try:
            return prepara_immagine(da_data_url(nuova))
        except ValueError:
            errori[chiave] = "Questo file non è un'immagine leggibile (prova con JPG o PNG)."
            return None
    return b"" if dati.get(f"{campo}_togli") else None


def _applica_immagine(db, p, tabella, colonna, cartella, id_, jpeg, scritte) -> None:
    if jpeg is None:
        return
    rel = _scrivi_immagine(p, cartella, id_, jpeg, scritte) if jpeg else None
    db.execute(f"UPDATE {tabella} SET {colonna} = ? WHERE id = ?", (rel, id_))


def elimina_film(db, p, film_id) -> bool:
    return elimina_titolo(db, p, "film", film_id)


def elimina_titolo(db: sqlite3.Connection, p: Percorsi, tipo: str, titolo_id: str) -> bool:
    if tipo not in TITOLI:
        raise ValueError(tipo)
    if not db.execute(f"SELECT 1 FROM {tipo} WHERE id = ?", (titolo_id,)).fetchone():
        return False
    copia_di_sicurezza(db, p, "prima-di-eliminare")
    with db:
        db.execute(f"DELETE FROM {tipo} WHERE id = ?", (titolo_id,))
    return True
