"""Generi dei film: elenco unico, coerente con TMDb, e decodifica di quelli scritti a mano.

Un film ha da uno a più generi, salvati come testo in film.genere separati da ", ";
il primo è il principale. Il testo originale resta in film.genere_originale.
"""
from __future__ import annotations

import sqlite3

# Nome in Bobina → codice TMDb. Biografico e Sportivo non esistono su TMDb: si scelgono a mano.
# Il codice 10770 ("film TV") è ignorato di proposito: è un formato, non un genere.
GENERI: dict[str, int | None] = {
    "Animazione": 16, "Avventura": 12, "Azione": 28, "Biografico": None, "Commedia": 35, "Documentario": 99,
    "Drammatico": 18, "Famiglia": 10751, "Fantascienza": 878, "Fantastico": 14, "Guerra": 10752, "Horror": 27,
    "Mistero": 9648, "Musicale": 10402, "Poliziesco": 80, "Sentimentale": 10749, "Sportivo": None,
    "Storico": 36, "Thriller": 53, "Western": 37,
}
_DA_TMDB = {codice: nome for nome, codice in GENERI.items() if codice}
# Le serie TV hanno alcuni codici propri; notizie, reality e talk show non hanno un equivalente
_DA_TMDB |= {10759: "Azione, Avventura", 10762: "Famiglia", 10765: "Fantascienza, Fantastico",
             10766: "Sentimentale", 10768: "Guerra"}

# Testi di PerCiGal 2 diversi dai nomi qui sopra (confrontati senza badare a maiuscole e spazi)
DECODIFICA = {
    "aventura": "Avventura", "sentimantale": "Sentimentale",
    "dramm.-sportivo": "Drammatico, Sportivo", "dramm-sportivo": "Drammatico, Sportivo",
    "drammatico-sportivo": "Drammatico, Sportivo", "guerra-sportivo": "Guerra, Sportivo",
    "sentimentale-sportivo": "Sentimentale, Sportivo",
    "commediamusicale": "Commedia, Musicale", "commedia-musicale": "Commedia, Musicale",
    "commedia-musical": "Commedia, Musicale", "commediasentimentale": "Commedia, Sentimentale",
    "commediadrammatica": "Commedia, Drammatico", "commedia-guerra": "Commedia, Guerra",
    "guerra-commedia": "Guerra, Commedia", "azione-fantascienza": "Azione, Fantascienza",
    "azione-avventura": "Azione, Avventura", "avventura-azione": "Avventura, Azione",
    "azione-horror": "Azione, Horror", "thriller-horror": "Thriller, Horror",
    "thriller-fantascienza": "Thriller, Fantascienza", "thriller-drammatico": "Thriller, Drammatico",
    "biografico-drammatico": "Biografico, Drammatico",
    "comico": "Commedia", "spionaggio": "Thriller", "epico": "Avventura", "mitologico": "Avventura",
    "western-epico": "Western, Avventura", "storico-religioso": "Storico", "fiabesco": "Fantastico",
    "catastrofica": "Azione", "dramm-catastrofico": "Drammatico, Azione", "erotico": "Drammatico",
}
_NOMI = {nome.lower(): nome for nome in GENERI}


def decodifica(testo: str | None) -> str | None:
    """Generi dell'elenco, senza doppioni e nell'ordine dato. ValueError se qualcosa non è riconosciuto."""
    fuori: list[str] = []
    for parte in (testo or "").split(","):
        chiave = "".join(parte.lower().split())
        if not chiave:
            continue
        valore = _NOMI.get(chiave) or DECODIFICA.get(chiave)
        if valore is None:
            raise ValueError(parte.strip())
        fuori += [g for g in valore.split(", ") if g not in fuori]
    return ", ".join(fuori) or None


def da_tmdb(codici) -> str | None:
    return decodifica(", ".join(_DA_TMDB[c] for c in codici if c in _DA_TMDB))


def decodifica_film(db: sqlite3.Connection) -> None:
    db.execute("UPDATE film SET genere_originale = genere")
    for fid, testo in db.execute("SELECT id, genere FROM film WHERE genere IS NOT NULL").fetchall():
        try:
            db.execute("UPDATE film SET genere = ? WHERE id = ?", (decodifica(testo), fid))
        except ValueError:
            pass  # testo sconosciuto: resta com'è, si corregge dalla scheda
