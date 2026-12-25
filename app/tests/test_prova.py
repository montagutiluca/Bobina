"""Le funzioni principali, sulla collezione di prova."""
import urllib.request

import pytest
from openpyxl import load_workbook

import crea as demo
import finto_tmdb


def test_tre_film_e_tre_artisti(prova):
    info = prova.info()
    assert (info["conteggi"]["film"], info["conteggi"]["persona"], info["immagini"]) == (3, 3, 6)
    assert info["supporti_per_tipo"] == {"DVD": 2, "Blu-ray": 1} and prova.posizione_suggerita() == "004"
    for f in prova.elenco_film():
        s = prova.scheda_film(f["id"])
        atteso = next(x for x in demo.FILM if x["titolo"] == s["titolo"])
        assert all(s[k] == atteso[k] for k in ("anno", "genere", "trama", "voto"))
        assert [r["nome"] for r in s["regia"]] == [r["nome"] for r in s["cast"]]
    for p in prova.elenco_persone():
        s = prova.scheda_persona(p["id"])
        assert (p["film"], p["regia"], p["attore"]) == (1, True, True) and s["foto"] and s["filmografia"]


def test_la_collezione_pubblicata_si_importa(nuova):
    a = nuova()
    a._chiedi_copia = lambda: str(demo.DEST)
    assert a.ripristina_da_file() == {"ok": True}
    assert {f["titolo"] for f in a.elenco_film()} == {f["titolo"] for f in demo.FILM}
    assert len(a.elenco_persone()) == 3 and not a.info()["chiave_tmdb"]


def test_immagini_e_miniature(prova):
    base, film = prova.info()["url_immagini"], prova.elenco_film()[0]
    grande = urllib.request.urlopen(base + film["locandina"]).read()
    piccola = urllib.request.urlopen(base + film["locandina"] + "?w=120").read()
    assert grande[:2] == piccola[:2] == b"\xff\xd8" and len(piccola) < len(grande)
    with pytest.raises(urllib.error.HTTPError):
        urllib.request.urlopen(base + "../bobina.sqlite")


def test_modifica_ed_eliminazione(prova):
    f = prova.elenco_film()[0]
    assert prova.salva_film(f["id"], {"voto": 7, "note": " Da rivedere "})["ok"]
    s = prova.scheda_film(f["id"])
    assert (s["voto"], s["note"]) == (7, "Da rivedere") and s["cast"]
    assert list(prova.salva_film(None, {"titolo": " "})["errori"]) == ["titolo"]
    assert prova.elimina_film(f["id"]) and prova.scheda_film(f["id"]) is None
    assert any(c["motivo"] == "prima-di-eliminare" for c in prova.copie_di_sicurezza())


def test_aggiunta_da_tmdb(prova):
    assert prova.cerca_tmdb("città")["chiave"] is True                  # manca la chiave
    assert prova.imposta_chiave_tmdb(finto_tmdb.CHIAVE)["ok"]
    r, = prova.cerca_tmdb("città")["dati"]
    esito = prova.salva_film(None, prova.film_tmdb(r["tmdb_id"])["dati"])
    assert esito["ok"] and prova.scheda_film(esito["id"])["locandina"]
    assert finto_tmdb.CHIAVE not in str(prova.info())


def test_excel(prova, tmp_path):
    prova._chiedi_file = lambda nome: str(tmp_path / "film.xlsx")
    assert prova.esporta_excel()["ok"]
    righe = list(load_workbook(tmp_path / "film.xlsx")["Film"].values)
    assert len(righe) == 4


def test_data_di_morte(prova):
    keaton = lambda: prova.scheda_persona(None, "Buster Keaton")  # noqa: E731
    prova.salva_persona(keaton()["id"], "Buster Keaton", {"data_morte": ""})
    p = keaton()
    assert p["data_morte"] is None
    prova.imposta_chiave_tmdb(finto_tmdb.CHIAVE)
    prova._db.execute("UPDATE persona SET tmdb_id = 32 WHERE id = ?", (p["id"],))
    prova._db.commit()
    t = prova.persona_tmdb(p["id"], p["nome"])["dati"]
    assert t["data_morte"] == "1 febbraio 1966"
    assert prova.salva_persona(p["id"], p["nome"], {"data_morte": t["data_morte"]})["ok"]
    assert keaton()["data_morte"] == "1 febbraio 1966" and keaton()["data_nascita"] == p["data_nascita"]
    assert prova.salva_persona(p["id"], p["nome"], {"data_morte": " "})["ok"] and keaton()["data_morte"] is None


def test_data_di_morte_per_tutti(prova):
    """L'aggiornamento di tutte le persone insieme: riempie, non tocca chi è già a posto, si annulla."""
    prova.imposta_chiave_tmdb(finto_tmdb.CHIAVE)
    db = prova._db
    db.execute("UPDATE persona SET data_morte = NULL, tmdb_id = CASE nome WHEN 'Buster Keaton' THEN 32 ELSE 40000000 + rowid END")
    db.commit()
    date = lambda: dict(db.execute("SELECT nome, data_morte FROM persona").fetchall())  # noqa: E731

    def esegui(sostituisci):
        assert prova.aggiorna_persone_avvia(["data_morte"], sostituisci)["ok"]
        prova._massivo.attendi(30)
        return prova.aggiorna_persone_stato()["campi"]

    assert prova.persone_da_completare()["data_morte"] == 3
    assert esegui(False) == {"data_morte": 1}
    assert date() == {"Buster Keaton": "1 febbraio 1966", "Charlie Chaplin": None, "Georges Méliès": None}
    assert prova.aggiorna_persone_annulla() and not any(date().values())
    db.execute("UPDATE persona SET data_morte = '01 febbraio 1966'")
    db.commit()
    assert esegui(False) == esegui(True) == {"data_morte": 0}          # stesso giorno, o persona sconosciuta
    db.execute("UPDATE persona SET data_morte = '2 marzo 1950'")
    db.commit()
    assert esegui(False) == {"data_morte": 0} and esegui(True) == {"data_morte": 1}


def test_archivio_della_versione_1_0(nuova, tmp_path):
    """Un archivio di Bobina 1.0.0 riceve la data di morte senza perdere niente, dopo una copia di sicurezza."""
    a = nuova("vecchia")
    a.crea_archivio()
    demo.riempi(a)
    prima = [a.scheda_persona(p["id"]) for p in a.elenco_persone()]
    assert all(p.pop("data_morte") for p in prima)
    a._db.execute("ALTER TABLE persona DROP COLUMN data_morte")
    a._db.execute("UPDATE meta SET valore = '3' WHERE chiave = 'versione_schema'")
    a._db.commit()
    a.chiudi()
    b = nuova("vecchia")
    dopo = [b.scheda_persona(p["id"]) for p in b.elenco_persone()]
    assert [p.pop("data_morte") for p in dopo] == [None] * 3 and dopo == prima
    assert any(c["motivo"] == "prima-di-aggiornare" for c in b.copie_di_sicurezza())
