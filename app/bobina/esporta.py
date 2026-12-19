"""Dati per la stampa ed esportazione della collezione in Excel."""
from __future__ import annotations

import sqlite3
from datetime import datetime
from pathlib import Path

from openpyxl import Workbook
from openpyxl.cell.cell import ILLEGAL_CHARACTERS_RE
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter

# Larghezza delle colonne; quelle in _A_CAPO vanno a capo
_LARGHEZZE = {"Titolo": 42, "Titolo originale": 34, "Genere": 30, "Nazione": 18, "Regia": 26, "Attori": 60, "Trama": 80,
              "Note": 40, "Titolo episodio": 42, "Serie": 34, "Stagione": 18, "Posizione": 11, "Supporto": 11}
_A_CAPO = {"Attori", "Trama", "Note"}


def ordine_posizione(posizione: str | None) -> tuple:
    """Prima i numeri in ordine, poi gli altri testi, infine chi non ha posizione."""
    p = (posizione or "").strip()
    return (0, int(p), "") if p.isdecimal() else (1, 0, p.casefold()) if p else (2, 0, "")


def titoli(db: sqlite3.Connection, tipo: str) -> list[dict]:
    """Tutti i film o le serie, con i dischi e i nomi di registi e attori."""
    if tipo not in ("film", "serie"):
        raise ValueError(tipo)
    fuori = {r["id"]: dict(r) | {"dischi": [], "regia": [], "attori": []} for r in db.execute(f"SELECT * FROM {tipo}")}
    for r in db.execute(f"SELECT {tipo}_id titolo, posizione, tipo, numero_dischi FROM supporto WHERE {tipo}_id IS NOT NULL"):
        fuori[r["titolo"]]["dischi"].append({k: r[k] for k in ("posizione", "tipo", "numero_dischi")})
    for r in db.execute(f"SELECT {tipo}_id titolo, nome, lower(COALESCE(ruolo, '')) ruolo FROM {tipo}_persona ORDER BY ordine, rowid"):
        elenco = fuori[r["titolo"]]["regia" if "regi" in r["ruolo"] else "attori"]
        if r["nome"] not in elenco:
            elenco.append(r["nome"])
    for t in fuori.values():
        t["dischi"].sort(key=lambda d: ordine_posizione(d["posizione"]))
    return sorted(fuori.values(), key=lambda t: t["titolo"].casefold())


def per_stampa(db: sqlite3.Connection) -> list[dict]:
    """Solo quanto serve agli elenchi da stampare."""
    return [{k: t[k] for k in ("id", "titolo", "anno", "genere", "dischi")} | {"cosa": tipo, "regia": ", ".join(t["regia"])}
            for tipo in ("film", "serie") for t in titoli(db, tipo)]


def _numero(posizione: str | None):
    return int(posizione) if posizione and posizione.strip().isdecimal() else posizione


def _data(iso: str | None):
    try:
        return datetime.fromisoformat(iso).date() if iso else None
    except ValueError:
        return iso


def _foglio(wb: Workbook, nome: str, colonne: list[str], righe: list[list]) -> None:
    ws = wb.create_sheet(nome)
    ws.append(colonne)
    for riga in righe:
        ws.append([None] * len(riga))
        for c, valore in enumerate(riga, 1):
            cella = ws.cell(ws.max_row, c)
            if isinstance(valore, str):
                cella.value = ILLEGAL_CHARACTERS_RE.sub("", valore)[:32767]   # limite di Excel per cella
                cella.data_type = "s"          # un titolo che inizia con "=" resta testo, non diventa una formula
            else:
                cella.value = valore
            if hasattr(valore, "year"):
                cella.number_format = "dd/mm/yyyy"
            cella.alignment = Alignment(vertical="top", wrap_text=colonne[c - 1] in _A_CAPO)
        if _A_CAPO & set(colonne):
            ws.row_dimensions[ws.max_row].height = 48   # altrimenti una trama lunga fa righe altissime
    for c, titolo in enumerate(colonne, 1):
        cella = ws.cell(1, c)
        cella.font, cella.fill = Font(bold=True, color="FFFFFF"), PatternFill("solid", fgColor="1F5BC4")
        cella.alignment = Alignment(vertical="center")
        ws.column_dimensions[get_column_letter(c)].width = _LARGHEZZE.get(titolo, max(10, len(titolo) + 4))
    ws.row_dimensions[1].height = 24
    ws.freeze_panes = "B2"
    ws.auto_filter.ref = ws.dimensions
    ws.page_setup.orientation, ws.page_setup.paperSize, ws.page_setup.fitToHeight = "landscape", 9, 0
    ws.sheet_properties.pageSetUpPr.fitToPage = True
    ws.print_title_rows = "1:1"


def _comuni(t: dict) -> list:
    d = t["dischi"]
    una = len(d) == 1
    return [_numero(d[0]["posizione"]) if una else ", ".join(x["posizione"] or "?" for x in d) or None,
            ", ".join(dict.fromkeys(x["tipo"] for x in d if x["tipo"])) or None,
            sum(x["numero_dischi"] or 1 for x in d) or None]


def crea_excel(db: sqlite3.Connection) -> Workbook:
    film, serie = titoli(db, "film"), titoli(db, "serie")
    wb = Workbook()
    wb.remove(wb.active)
    persone = lambda t: [", ".join(t["regia"]) or None, ", ".join(t["attori"]) or None]  # noqa: E731
    _foglio(wb, "Film",
            ["Titolo", "Titolo originale", "Anno", "Genere", "Durata (min)", "Nazione", "Posizione", "Supporto", "Dischi",
             "Voto", "Regia", "Attori", "Trama", "Note", "Aggiunto il"],
            [[f["titolo"], f["titolo_originale"], f["anno"], f["genere"], f["durata_min"], f["nazione"], *_comuni(f),
              f["voto"], *persone(f), f["trama"], f["note"], _data(f["creato_il"])] for f in film])
    conta = {r["id"]: (r["s"], r["e"]) for r in db.execute(
        """SELECT s.id, COUNT(DISTINCT st.id) s, COUNT(e.id) e FROM serie s LEFT JOIN stagione st ON st.serie_id = s.id
           LEFT JOIN episodio e ON e.stagione_id = st.id GROUP BY s.id""")}
    _foglio(wb, "Serie TV",
            ["Titolo", "Titolo originale", "Anno", "Genere", "Stagioni", "Episodi", "Nazione", "Posizione", "Supporto", "Dischi",
             "Voto", "Regia", "Attori", "Trama", "Note", "Aggiunto il"],
            [[s["titolo"], s["titolo_originale"], s["anno"], s["genere"], *conta[s["id"]], s["nazione"], *_comuni(s),
              s["voto"], *persone(s), s["descrizione"], s["note"], _data(s["creato_il"])] for s in serie])
    _foglio(wb, "Episodi", ["Serie", "Stagione", "Episodio", "Titolo episodio", "Durata (min)"],
            [list(r) for r in db.execute(
                """SELECT s.titolo, COALESCE(st.titolo, 'Stagione ' || st.numero), e.numero, e.titolo, e.durata_min
                   FROM episodio e JOIN stagione st ON st.id = e.stagione_id JOIN serie s ON s.id = st.serie_id
                   ORDER BY s.titolo, st.numero, e.numero, e.rowid""")])
    dischi = [(d, t, cosa) for cosa, l in (("Film", film), ("Serie TV", serie)) for t in l for d in t["dischi"]]
    dischi.sort(key=lambda x: ordine_posizione(x[0]["posizione"]))
    _foglio(wb, "Per scaffale", ["Posizione", "Titolo", "Anno", "Supporto", "Dischi", "Tipo"],
            [[_numero(d["posizione"]), t["titolo"], t["anno"], d["tipo"], d["numero_dischi"], cosa] for d, t, cosa in dischi])
    return wb


def salva_excel(wb: Workbook, percorso: Path) -> None:
    """Scrive prima accanto e poi sostituisce: un errore non rovina un file esistente."""
    prova = percorso.with_name(percorso.name + ".tmp")
    try:
        wb.save(prova)
        prova.replace(percorso)
    finally:
        prova.unlink(missing_ok=True)
