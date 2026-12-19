"""Server HTTP locale, in sola lettura, per locandine, copertine e foto.

- Ascolta solo su 127.0.0.1, su una porta libera scelta dal sistema.
- Ogni URL contiene un token casuale generato all'avvio: altri programmi locali
  non possono indovinarlo.
- ?w=300 restituisce una miniatura larga al massimo 300 px, generata una volta
  sola e conservata in cache/miniature/.
"""
from __future__ import annotations

import mimetypes
import secrets
import threading
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, unquote, urlsplit

from PIL import Image

LARGHEZZE = (120, 200, 300, 400, 600)  # miniature ammesse: limita la cache


def _miniatura(originale: Path, cache: Path, larghezza: int) -> Path:
    if cache.is_file() and cache.stat().st_mtime >= originale.stat().st_mtime:
        return cache
    cache.parent.mkdir(parents=True, exist_ok=True)
    with Image.open(originale) as im:
        im = im.convert("RGB")
        if im.width > larghezza:
            im.thumbnail((larghezza, larghezza * 4), Image.Resampling.LANCZOS)
        tmp = cache.with_suffix(".tmp")
        im.save(tmp, "JPEG", quality=85, optimize=True, progressive=True)
        tmp.replace(cache)
    return cache


class ServerImmagini:
    def __init__(self, cartella_immagini: Path, cartella_cache: Path) -> None:
        self.immagini = Path(cartella_immagini).resolve()
        self.cache = Path(cartella_cache).resolve() / "miniature"
        self.token = secrets.token_urlsafe(16)
        self._server: ThreadingHTTPServer | None = None

    @property
    def url_base(self) -> str:
        assert self._server, "server non avviato"
        return f"http://127.0.0.1:{self._server.server_port}/{self.token}/img/"

    def risolvi(self, rel: str) -> Path | None:
        """Percorso sicuro dentro la cartella immagini, oppure None."""
        try:
            p = (self.immagini / rel).resolve()
        except (OSError, ValueError):
            return None
        if not p.is_relative_to(self.immagini) or not p.is_file():
            return None
        return p

    def avvia(self) -> "ServerImmagini":
        srv = self

        class Gestore(BaseHTTPRequestHandler):
            def log_message(self, *args):  # niente log su console
                pass

            def do_GET(self):
                parti = urlsplit(self.path)
                prefisso = f"/{srv.token}/img/"
                if not parti.path.startswith(prefisso):
                    return self.send_error(HTTPStatus.NOT_FOUND)
                rel = unquote(parti.path[len(prefisso):])
                originale = srv.risolvi(rel)
                if originale is None:
                    return self.send_error(HTTPStatus.NOT_FOUND)
                file = originale
                w = parse_qs(parti.query).get("w", [None])[0]
                if w is not None:
                    if not w.isdigit() or int(w) not in LARGHEZZE:
                        return self.send_error(HTTPStatus.BAD_REQUEST)
                    try:
                        file = _miniatura(originale, srv.cache / w / Path(rel).with_suffix(".jpg"), int(w))
                    except OSError:
                        return self.send_error(HTTPStatus.UNSUPPORTED_MEDIA_TYPE)
                dati = file.read_bytes()
                self.send_response(HTTPStatus.OK)
                self.send_header("Content-Type", mimetypes.guess_type(file.name)[0] or "application/octet-stream")
                self.send_header("Content-Length", str(len(dati)))
                self.send_header("Cache-Control", "max-age=3600")
                self.send_header("Access-Control-Allow-Origin", "*")
                try:
                    self.end_headers()
                    self.wfile.write(dati)
                except ConnectionError:      # pagina cambiata o finestra chiusa prima della fine
                    pass

        self._server = ThreadingHTTPServer(("127.0.0.1", 0), Gestore)
        self._server.daemon_threads = True
        threading.Thread(target=self._server.serve_forever, name="immagini", daemon=True).start()
        return self

    def ferma(self) -> None:
        if self._server:
            self._server.shutdown()
            self._server.server_close()
            self._server = None
