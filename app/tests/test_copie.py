"""Copie di sicurezza, esportazione e importazione della collezione in un file .7z."""
import sqlite3
from pathlib import Path

import py7zr
import pytest

from bobina import copie
from bobina.archivio import copia_di_sicurezza
from bobina.db import leggi_meta, scrivi_meta


def titoli(a):
    return {f["titolo"] for f in a.elenco_film()}


def immagini(a):
    return {f.relative_to(a._p.immagini).as_posix(): f.read_bytes() for f in a._p.immagini.rglob("*.jpg")}


def esporta(a, dest: Path) -> Path:
    a._chiedi_dove_copiare = lambda nome: str(dest)
    r = a.copia_completa()
    assert r["ok"], r
    return Path(r["percorso"])


def test_ripristino_automatico(prova):
    prima = titoli(prova)
    copia_di_sicurezza(prova._db, prova._p, "prova")
    prova.salva_film(None, {"titolo": "Film di troppo"})
    scrivi_meta(prova._db, "tmdb_chiave", "b" * 32)
    prova.imposta_preferenza("tema", "chiaro")
    copia = next(c for c in prova.copie_di_sicurezza() if c["motivo"] == "prova")
    assert prova.ripristina_copia(copia["nome"]) == {"ok": True}
    assert titoli(prova) == prima
    assert leggi_meta(prova._db, "tmdb_chiave") == "b" * 32 and prova.preferenze()["tema"] == "chiaro"
    assert prova._db.execute("PRAGMA journal_mode").fetchone()[0] == "wal"
    # e si torna anche indietro dal ripristino
    dopo = next(c for c in prova.copie_di_sicurezza() if c["motivo"] == "prima-di-ripristinare")
    assert prova.ripristina_copia(dopo["nome"])["ok"] and "Film di troppo" in titoli(prova)
    assert prova.salva_film(None, {"titolo": "Ancora scrivibile"})["ok"]


def test_ripristino_rifiuta(prova):
    prima = titoli(prova)
    (prova._p.backup / "bobina_giornaliera_2020-01-01.sqlite").write_bytes(b"non e' un database" * 100)
    vuoto = sqlite3.connect(prova._p.backup / "bobina_giornaliera_2020-01-02.sqlite")
    vuoto.execute("CREATE TABLE altro (a)")
    vuoto.commit()
    vuoto.close()
    for nome in ("bobina_giornaliera_2020-01-01.sqlite", "bobina_giornaliera_2020-01-02.sqlite", "../bobina.sqlite", "non-c-e"):
        r = prova.ripristina_copia(nome)
        assert not r["ok"] and r["errore"]
    assert titoli(prova) == prima


def test_esporta_e_importa_su_un_altro_pc(prova, nuova, tmp_path):
    file = esporta(prova, tmp_path / "la mia collezione")              # l'estensione la aggiunge Bobina
    assert file.name == "la mia collezione.7z" and prova.info()["ultima_copia_completa"]
    with py7zr.SevenZipFile(file) as z:
        assert set(z.namelist()) == {"bobina.sqlite"} | {"immagini/" + n for n in immagini(prova)}
    b = nuova("altro pc")
    assert b.info()["stato"] == "vuoto"
    passi = []
    vero = b._avanza
    b._avanza = lambda fatti, totale: passi.append((fatti, totale)) or vero(fatti, totale)
    b._chiedi_copia = lambda: str(file)
    assert b.ripristina_da_file() == {"ok": True}
    assert titoli(b) == titoli(prova) and immagini(b) == immagini(prova)
    assert [p[0] for p in passi] == sorted(p[0] for p in passi) and passi[-1][0] == passi[-1][1]
    for p, q in zip(sorted(prova.elenco_persone(), key=lambda x: x["nome"]), sorted(b.elenco_persone(), key=lambda x: x["nome"])):
        assert prova.scheda_persona(p["id"]) == b.scheda_persona(q["id"])
    # importare di nuovo, anche sopra una collezione diversa, la riporta uguale
    b.salva_film(None, {"titolo": "Film di troppo"})
    assert b.ripristina_da_file()["ok"] and titoli(b) == titoli(prova)
    assert not [f for f in b._p.base.iterdir() if f.name.startswith("ripristino-")]


def test_file_estranei_ignorati(prova, nuova, tmp_path):
    with py7zr.SevenZipFile(tmp_path / "db.7z", "w") as z:
        prova._db.execute("PRAGMA wal_checkpoint(TRUNCATE)")
        z.write(prova._p.database, "bobina.sqlite")
        for f in prova._p.immagini.rglob("*.jpg"):
            z.write(f, f.relative_to(prova._p.base).as_posix())
        for nome in ("altro.exe", "immagini/programma.exe", "altrove/foto.jpg"):
            z.writestr(b"x", nome)
    file = tmp_path / "db.7z"
    b = nuova("altro")
    b._chiedi_copia = lambda: str(file)
    assert b.ripristina_da_file()["ok"]
    assert immagini(b) == immagini(prova)
    assert not [f for f in b._p.base.rglob("*") if f.suffix == ".exe" or f.name == "foto.jpg"]


def test_collezione_vuota(nuova, tmp_path):
    a, b = nuova("a"), nuova("b")
    assert a.crea_archivio() and not a.crea_archivio()
    assert a.info()["stato"] == "pronto" and a.elenco_film() == a.elenco_serie() == a.elenco_persone() == []
    b._chiedi_copia = lambda: str(esporta(a, tmp_path / "vuota.7z"))
    assert b.ripristina_da_file()["ok"] and b.info()["conteggi"]["film"] == 0


def test_esportazione_difettosa_non_resta(prova, tmp_path, monkeypatch):
    """Se il file scritto non si rilegge, l'esportazione fallisce e quello di prima resta."""
    dest = esporta(prova, tmp_path / "c.7z")
    prima = dest.read_bytes()
    vero = copie._verifica

    def guasta(file, *altro):
        b = bytearray(file.read_bytes())
        b[len(b) // 2] ^= 0xFF
        file.write_bytes(b)
        vero(file, *altro)

    monkeypatch.setattr(copie, "_verifica", guasta)
    assert "errore" in prova.copia_completa()
    assert dest.read_bytes() == prima and not list(tmp_path.glob("*.parziale"))


def test_fermata_o_rotta(prova, nuova, tmp_path):
    prima, buono, dest = titoli(prova), esporta(prova, tmp_path / "buono.7z"), tmp_path / "copia.7z"
    prova._chiedi_dove_copiare = lambda nome: str(dest)
    vero = prova._avanza
    prova._avanza = lambda f, t: prova.copia_ferma() and vero(f, t)
    assert prova.copia_completa() == {"ok": False, "annullato": True}
    assert not list(tmp_path.glob("copia*")) and prova.copia_stato() is None
    prova._avanza = vero

    b = nuova("altro")
    b._chiedi_copia = lambda: str(dest)
    dati = buono.read_bytes()
    with py7zr.SevenZipFile(tmp_path / "estraneo.7z", "w") as z:
        z.writestr("ciao", "ciao.txt")
    guasto = bytearray(dati)
    guasto[len(dati) // 2] ^= 0xFF                                       # un byte sbagliato dentro un'immagine
    for contenuto in (b"", b"7z rotto", dati[:len(dati) // 2], bytes(guasto), (tmp_path / "estraneo.7z").read_bytes()):
        dest.write_bytes(contenuto)
        r = b.ripristina_da_file()
        assert not r["ok"] and "collezione di Bobina" in r["errore"], r
        assert b.info()["stato"] == "vuoto" and not b._p.database.exists()
        assert not immagini(b) and not [f for f in b._p.base.iterdir() if f.name.startswith("ripristino-")]
    dest.write_bytes(dati)
    vero_b = b._avanza
    b._avanza = lambda f, t: b.copia_ferma() and vero_b(f, t)
    assert b.ripristina_da_file() == {"ok": False, "annullato": True} and b.info()["stato"] == "vuoto"
    b._avanza = vero_b
    assert b.ripristina_da_file()["ok"] and titoli(b) == prima
