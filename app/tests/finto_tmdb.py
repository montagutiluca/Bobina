"""Un TMDb finto, con due film e una serie inventati, per provare senza chiave e senza Internet.

    python tests/finto_tmdb.py [porta]      (chiave accettata: 32 volte "a")
"""
from __future__ import annotations

import io
import os
import time
import json
import sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlsplit

from PIL import Image, ImageDraw

CHIAVE = "a" * 32
TUTTI = os.environ.get("FINTO_TUTTI") == "1"

FILM = {
    900001: {
        "id": 900001, "title": "La città sommersa", "original_title": "The Sunken City",
        "release_date": "2021-03-05", "overview": "Un'archeologa trova una città in fondo al mare.",
        "poster_path": "/poster1.jpg", "runtime": 118,
        "genres": [{"id": 14, "name": "Fantasy"}, {"id": 12, "name": "Avventura"}, {"id": 10770, "name": "televisione film"}],
        "production_countries": [{"iso_3166_1": "US", "name": "United States of America"},
                                 {"iso_3166_1": "IT", "name": "Italy"}],
        "production_companies": [{"name": "Finta Film"}],
        "release_dates": {"results": [{"iso_3166_1": "IT", "release_dates": [
            {"type": 4, "release_date": "2021-04-01T00:00:00.000Z"},
            {"type": 3, "release_date": "2021-03-18T00:00:00.000Z"}]}]},
        "credits": {
            "crew": [{"id": 1, "name": "Ada Registi", "job": "Director", "profile_path": None},
                     {"id": 2, "name": "Ugo Luci", "job": "Lighting", "profile_path": None}],
            "cast": [{"id": 31, "name": "Tom Hanks", "character": "Il capitano", "gender": 2, "profile_path": "/foto1.jpg"},
                     {"id": 900, "name": "Nuova Attrice", "character": "Elena", "gender": 1, "profile_path": "/foto2.jpg"}]
                    + [{"id": 1000 + i, "name": f"Comparsa {i}", "character": "", "gender": 0, "profile_path": None}
                       for i in range(20)]},
    },
    900002: {"id": 900002, "title": "Film senza dati", "original_title": "Film senza dati", "release_date": "",
             "overview": "", "poster_path": None, "genres": [], "credits": {"crew": [], "cast": []}},
}


SERIE = {800001: {
    "id": 800001, "name": "Il faro", "original_name": "The Lighthouse Keepers", "first_air_date": "1977-01-23",
    "overview": "Una famiglia custodisce un faro.", "poster_path": "/serie1.jpg", "origin_country": ["IT"],
    "genres": [{"id": 10765, "name": "Sci-Fi & Fantasy"}, {"id": 18, "name": "Dramma"}, {"id": 10767, "name": "Talk"}],
    "production_companies": [], "seasons": [{"season_number": 0}, {"season_number": 1}, {"season_number": 2}],
    "aggregate_credits": {
        "crew": [{"id": 1, "name": "Ada Registi", "jobs": [{"job": "Director"}], "total_episode_count": 3, "profile_path": None}],
        "cast": [{"id": 900, "name": "Nuova Attrice", "gender": 1, "roles": [{"character": "Marta"}], "profile_path": None}]},
}}
STAGIONI = {
    "season/1": {"name": "Stagione 1", "air_date": "1977-01-23", "episodes": [
        {"episode_number": 1, "name": "L'arrivo", "overview": "Si accende la luce.", "runtime": 48},
        {"episode_number": 2, "name": "La tempesta", "overview": "", "runtime": None}]},
    "season/2": {"name": "Stagione 2", "air_date": "1979-02-18", "episodes": [{"episode_number": 1, "name": "Il ritorno"}]},
}
PERSONE = {31: {"id": 31, "name": "Tom Hanks", "birthday": "1956-07-09", "place_of_birth": "Concord, California, USA",
                "biography": "Una biografia.", "profile_path": "/foto1.jpg",
                "gender": 2, "deathday": None,
                "movie_credits": {"cast": [
                    {"id": 900001, "title": "La città sommersa", "release_date": "2021-03-05", "genre_ids": [14]},
                    {"id": 900005, "title": "Dietro le quinte", "release_date": "2022-01-01", "genre_ids": [99]},
                    {"id": 900006, "title": "Senza data", "release_date": ""},
                    {"id": 900008, "title": "Non ancora uscito", "release_date": "2999-01-01"}],
                    "crew": [{"id": 900001, "title": "La città sommersa", "release_date": "2021-03-05", "job": "Director"},
                             {"id": 900007, "title": "Solo prodotto", "release_date": "2020-01-01", "job": "Producer"}]}, "tv_credits": {"cast": [], "crew": []}},
           32: {"id": 32, "name": "Buster Keaton", "birthday": "1895-10-04", "place_of_birth": "Piqua, Kansas, USA",
                "deathday": "1966-02-01", "biography": "", "profile_path": None, "gender": 2,
                "movie_credits": {"cast": [], "crew": []}, "tv_credits": {"cast": [], "crew": []}}}


class Gestore(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def _rispondi(self, codice: int, corpo: bytes, tipo: str = "application/json") -> None:
        self.send_response(codice)
        self.send_header("Content-Type", tipo)
        self.send_header("Content-Length", str(len(corpo)))
        self.end_headers()
        self.wfile.write(corpo)

    def _json(self, codice: int, dati) -> None:
        self._rispondi(codice, json.dumps(dati).encode())

    def do_GET(self):
        u = urlsplit(self.path)
        if u.path.startswith("/t/p/"):
            if "rotta" in u.path:
                return self._json(404, {})
            im = Image.new("RGB", (500, 750), "#27508a")
            ImageDraw.Draw(im).ellipse((100, 225, 400, 525), fill="#e8b04b")
            b = io.BytesIO()
            im.save(b, "JPEG")
            return self._rispondi(200, b.getvalue(), "image/jpeg")
        q = parse_qs(u.query)
        if q.get("api_key") != [CHIAVE]:
            return self._json(401, {"status_code": 7, "status_message": "Invalid API key"})
        if u.path == "/3/configuration":
            return self._json(200, {"images": {}})
        if u.path == "/3/search/movie":
            testo = q["query"][0].lower()
            return self._json(200, {"results": [f for f in FILM.values()
                                                if testo in f["title"].lower() or testo in f["original_title"].lower()]})
        if u.path in ("/3/search/tv", "/3/search/person"):
            testo, dove = q["query"][0].lower(), SERIE if u.path.endswith("tv") else PERSONE
            return self._json(200, {"results": [x for x in dove.values() if testo in x["name"].lower()]})
        if u.path.startswith(("/3/tv/", "/3/person/")):
            d = (SERIE if "/tv/" in u.path else PERSONE).get(int(u.path.rsplit("/", 1)[-1]))
            if d is None and TUTTI and "/person/" in u.path:      # prove a mano: ogni codice è una persona
                time.sleep(.03)
                n = int(u.path.rsplit("/", 1)[-1])
                d = PERSONE[31] | {"id": n, "name": f"Persona {n}"}
            if d is None:
                return self._json(404, {"status_code": 34})
            unite = q.get("append_to_response", [""])[0].split(",")
            return self._json(200, d | {k: v for k, v in STAGIONI.items() if k in unite})
        film = FILM.get(int(u.path.rsplit("/", 1)[-1])) if u.path.startswith("/3/movie/") else None
        return self._json(200, film) if film else self._json(404, {"status_code": 34})


def avvia(porta: int = 0) -> ThreadingHTTPServer:
    return ThreadingHTTPServer(("127.0.0.1", porta), Gestore)


if __name__ == "__main__":
    avvia(int(sys.argv[1]) if len(sys.argv) > 1 else 8767).serve_forever()
