"""Crea «Collezione di prova.7z»: tre film di pubblico dominio e i loro tre autori.

    app\\.venv\\Scripts\\python.exe demo\\crea.py

Si importa da Bobina con «Importa una collezione». Locandine e ritratti sono disegni
originali di questo progetto (demo/disegni), non le immagini d'epoca.
"""
import base64
import sys
import tempfile
from pathlib import Path

QUI = Path(__file__).resolve().parent
sys.path.insert(0, str(QUI.parent / "app"))
from bobina.api import Api  # noqa: E402
from bobina.config import Percorsi  # noqa: E402
from bobina.immagini import ServerImmagini  # noqa: E402

DEST = QUI / "Collezione di prova.7z"

FILM = [
    {"titolo": "Viaggio nella Luna", "titolo_originale": "Le Voyage dans la Lune", "anno": 1902, "durata_min": 14,
     "genere": "Fantascienza, Avventura", "nazione": "Francia", "produzione": "Star Film", "voto": 9,
     "trama": "Il professor Barbenfouillis convince i colleghi astronomi a partire per la Luna dentro un proiettile sparato"
              " da un cannone. Lassù trovano funghi giganti e i Seleniti, che li portano davanti al loro re.",
     "note": "Muto. Cercare la versione colorata a mano.",
     "supporti": [{"tipo": "DVD", "numero_dischi": 1, "posizione": "001"}],
     "persone": [("Georges Méliès", "Regia", None), ("Georges Méliès", "Attore", "Professor Barbenfouillis")],
     "disegno": "viaggio-nella-luna"},
    {"titolo": "Il monello", "titolo_originale": "The Kid", "anno": 1921, "durata_min": 68,
     "genere": "Commedia, Drammatico", "nazione": "USA", "voto": 10,
     "trama": "Un vagabondo trova un neonato abbandonato e lo cresce come un figlio. Cinque anni dopo i due vivono di"
              " piccoli espedienti, finché qualcuno non prova a separarli.",
     "supporti": [{"tipo": "Blu-ray", "numero_dischi": 1, "posizione": "002"}],
     "persone": [("Charlie Chaplin", "Regia", None), ("Charlie Chaplin", "Attore", "Il vagabondo")],
     "disegno": "il-monello"},
    {"titolo": "Come vinsi la guerra", "titolo_originale": "The General", "anno": 1926, "durata_min": 78,
     "genere": "Commedia, Azione, Guerra", "nazione": "USA", "voto": 8,
     "trama": "Durante la guerra di secessione un macchinista insegue da solo i soldati che gli hanno rubato la sua"
              " locomotiva, con a bordo la donna che ama.",
     "supporti": [{"tipo": "DVD", "numero_dischi": 2, "posizione": "003"}],
     "persone": [("Buster Keaton", "Regia", None), ("Buster Keaton", "Attore", "Johnnie Gray")],
     "disegno": "come-vinsi-la-guerra"},
]

ARTISTI = {
    "Georges Méliès": {
        "data_nascita": "8 dicembre 1861", "luogo_nascita": "Parigi, Francia", "data_morte": "21 gennaio 1938", "disegno": "georges-melies",
        "biografia": "Illusionista e padrone di un teatro di Parigi, fu tra i primi a usare il cinema per raccontare storie"
                     " fantastiche, con trucchi di scena, sovrimpressioni e pellicole colorate a mano.",
        "filmografia": [("Cendrillon", "1899"), ("Viaggio nella Luna", "1902"), ("Viaggio attraverso l'impossibile", "1904")]},
    "Charlie Chaplin": {
        "data_nascita": "16 aprile 1889", "luogo_nascita": "Londra, Regno Unito", "data_morte": "25 dicembre 1977", "disegno": "charlie-chaplin",
        "biografia": "Attore, regista e musicista, creò il personaggio del vagabondo con bombetta e bastone, che portò"
                     " sullo schermo dal 1914 fino a «Tempi moderni».",
        "filmografia": [("Il monello", "1921"), ("La febbre dell'oro", "1925"), ("Luci della città", "1931"),
                        ("Tempi moderni", "1936"), ("Il grande dittatore", "1940")]},
    "Buster Keaton": {
        "data_nascita": "4 ottobre 1895", "luogo_nascita": "Piqua, Kansas, USA", "data_morte": "1 febbraio 1966", "disegno": "buster-keaton",
        "biografia": "Cresciuto negli spettacoli dei genitori, divenne celebre per il volto sempre impassibile e per le"
                     " acrobazie che eseguiva di persona, senza controfigure.",
        "filmografia": [("La palla n° 13", "1924"), ("Il navigatore", "1924"), ("Come vinsi la guerra", "1926"),
                        ("Io e il ciclone", "1928")]},
}


def immagine(nome: str) -> str:
    return "data:image/jpeg;base64," + base64.b64encode((QUI / "disegni" / f"{nome}.jpg").read_bytes()).decode()


def riempi(api: Api) -> None:
    """Aggiunge film e artisti di prova a un archivio appena creato."""
    for f in FILM:
        dati = {k: v for k, v in f.items() if k != "disegno"}
        dati["persone"] = [{"nome": n, "ruolo": r, "personaggio": p} for n, r, p in f["persone"]]
        r = api.salva_film(None, dati | {"locandina_nuova": immagine(f["disegno"])})
        assert r["ok"], r
    for p in api.elenco_persone():
        a = ARTISTI[p["nome"]]
        dati = {k: a[k] for k in ("data_nascita", "luogo_nascita", "data_morte", "biografia")}
        dati["filmografia"] = [{"titolo": t, "anno": anno, "ruolo": "Attore - Regia"} for t, anno in a["filmografia"]]
        r = api.salva_persona(p["id"], p["nome"], dati | {"foto_nuova": immagine(a["disegno"])})
        assert r["ok"], r


def main() -> None:
    with tempfile.TemporaryDirectory() as t:
        p = Percorsi(Path(t))
        p.crea()
        immagini = ServerImmagini(p.immagini, p.cache).avvia()
        api = Api(p, immagini)
        try:
            api.crea_archivio()
            riempi(api)
            api._chiedi_dove_copiare = lambda nome: str(DEST)
            r = api.copia_completa()
            assert r["ok"], r
        finally:
            api.chiudi()
            immagini.ferma()
    print(DEST, DEST.stat().st_size // 1024, "KB")


if __name__ == "__main__":
    main()
