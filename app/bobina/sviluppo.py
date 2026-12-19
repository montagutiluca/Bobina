"""Server di sviluppo: l'interfaccia nel browser, con le stesse API della finestra.

    python -m bobina.sviluppo [--porta 8766] [--tmdb http://127.0.0.1:8767]

Serve ui/ e risponde a POST /api/<metodo> con il JSON della lista di argomenti.
Solo per lo sviluppo: ascolta su 127.0.0.1 e non è incluso nell'eseguibile.
"""
from __future__ import annotations

import argparse
import json
from functools import partial
from http import HTTPStatus
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer

from .api import Api
from .config import CARTELLA_UI, Percorsi
from .immagini import ServerImmagini


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--porta", type=int, default=8766)
    ap.add_argument("--tmdb", help="indirizzo di un TMDb finto (vedi tests/finto_tmdb.py)")
    a = ap.parse_args()

    percorsi = Percorsi()
    immagini = ServerImmagini(percorsi.immagini, percorsi.cache).avvia()
    api = Api(percorsi, immagini, tmdb_url=(f"{a.tmdb}/3", f"{a.tmdb}/t/p") if a.tmdb else None)

    class Gestore(SimpleHTTPRequestHandler):
        def log_message(self, *args):
            pass

        def do_POST(self):
            if not self.path.startswith("/api/"):
                return self.send_error(HTTPStatus.NOT_FOUND)
            # JSON obbligatorio: così una pagina di un altro sito non può chiamare le API (preflight CORS)
            if self.headers.get_content_type() != "application/json":
                return self.send_error(HTTPStatus.UNSUPPORTED_MEDIA_TYPE)
            nome = self.path[5:]
            metodo = getattr(api, nome, None)
            if nome.startswith("_") or not callable(metodo):
                return self.send_error(HTTPStatus.NOT_FOUND)
            lunghezza = int(self.headers.get("Content-Length") or 0)
            argomenti = json.loads(self.rfile.read(lunghezza) or b"[]")
            corpo = json.dumps(metodo(*argomenti), ensure_ascii=False).encode()
            self.send_response(HTTPStatus.OK)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(corpo)))
            self.end_headers()
            self.wfile.write(corpo)

    srv = ThreadingHTTPServer(("127.0.0.1", a.porta), partial(Gestore, directory=str(CARTELLA_UI)))
    print(f"Bobina (sviluppo) su http://127.0.0.1:{a.porta}  dati: {percorsi.base}", flush=True)
    try:
        srv.serve_forever()
    finally:
        api.chiudi()
        immagini.ferma()


if __name__ == "__main__":
    main()
