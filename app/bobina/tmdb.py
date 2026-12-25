"""Client di TMDb (themoviedb.org), solo lettura e solo quando lo chiede l'utente.

A TMDb arrivano soltanto la chiave e il testo cercato: nessun dato della collezione.
"""
from __future__ import annotations

import json
import re
import socket
import urllib.error
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from datetime import date

from .archivio import MAX_IMMAGINE, prepara_immagine
from .generi import da_tmdb

API = "https://api.themoviedb.org/3"
IMMAGINI = "https://image.tmdb.org/t/p"
ATTORI = 15
ATTESA = 12  # secondi

_PERCORSO_IMG = re.compile(r"/[\w-]+\.(jpg|jpeg|png|webp)", re.ASCII)
_CHIAVE_V3 = re.compile(r"[0-9a-fA-F]{32}")
_TOKEN_V4 = re.compile(r"[\w-]+\.[\w-]+\.[\w-]+", re.ASCII)

MESI = ("gennaio", "febbraio", "marzo", "aprile", "maggio", "giugno", "luglio", "agosto", "settembre",
        "ottobre", "novembre", "dicembre")
# Nomi dei paesi come nel vecchio programma
NAZIONI = {"US": "USA", "GB": "Gran Bretagna", "IT": "Italia", "FR": "Francia", "DE": "Germania", "ES": "Spagna",
           "CA": "Canada", "JP": "Giappone", "AU": "Australia", "NZ": "Nuova Zelanda", "IE": "Irlanda",
           "BE": "Belgio", "CH": "Svizzera", "AT": "Austria", "SE": "Svezia", "DK": "Danimarca", "NO": "Norvegia",
           "CN": "Cina", "HK": "Hong Kong", "IN": "India", "KR": "Corea del Sud", "RU": "Russia", "BR": "Brasile",
           "MX": "Messico", "ZA": "Sudafrica", "CZ": "Repubblica Ceca", "HU": "Ungheria", "PL": "Polonia"}


class ErroreTmdb(Exception):
    """Messaggio in italiano, già pronto per l'utente."""

    def __init__(self, messaggio: str, chiave: bool = False, codice: int | None = None) -> None:
        super().__init__(messaggio)
        self.chiave = chiave  # il problema è la chiave
        self.codice = codice  # risposta HTTP, se c'è stata


def chiave_plausibile(chiave: str) -> bool:
    return bool(_CHIAVE_V3.fullmatch(chiave) or _TOKEN_V4.fullmatch(chiave))


def _data_italiana(iso: str | None) -> str | None:
    m = re.match(r"(\d{4})-(\d\d)-(\d\d)", iso or "")
    return f"{int(m[3])} {MESI[int(m[2]) - 1]} {m[1]}" if m and 1 <= int(m[2]) <= 12 else None


def _anno(iso: str | None) -> int | None:
    return int(iso[:4]) if iso and iso[:4].isdigit() else None


def _filmografia(d: dict) -> list[dict]:
    """Film già usciti, recitati o diretti, dal più recente. Esclusi i documentari in cui la persona appare soltanto."""
    crediti, film = d.get("movie_credits", {}), {}
    parte = "Attrice" if d.get("gender") == 1 else "Attore"
    voci = [("Regia", c) for c in crediti.get("crew", []) if c.get("job") == "Director"]
    voci += [(parte, c) for c in crediti.get("cast", []) if 99 not in c.get("genre_ids", [])]
    for ruolo, c in voci:
        titolo = c.get("title") or c.get("original_title")
        uscita = c.get("release_date") or ""
        if not titolo or not uscita or uscita > date.today().isoformat():
            continue
        f = film.setdefault(c["id"], {"titolo": titolo, "anno": uscita[:4], "ruoli": []})
        if ruolo not in f["ruoli"]:
            f["ruoli"].append(ruolo)
    return [{"titolo": f["titolo"], "ruolo": " - ".join(f["ruoli"]), "anno": f["anno"]}
            for f in sorted(film.values(), key=lambda f: f["anno"], reverse=True)]


class Tmdb:
    def __init__(self, chiave: str, api: str = API, immagini: str = IMMAGINI) -> None:
        self._chiave, self._api, self._immagini = chiave, api, immagini

    @property
    def ha_chiave(self) -> bool:
        return bool(self._chiave)

    def _get(self, percorso: str, **parametri) -> dict:
        intestazioni = {"Accept": "application/json", "User-Agent": "Bobina"}
        if _TOKEN_V4.fullmatch(self._chiave):
            intestazioni["Authorization"] = f"Bearer {self._chiave}"
        else:
            parametri["api_key"] = self._chiave
        url = f"{self._api}{percorso}?{urllib.parse.urlencode(parametri)}"
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=intestazioni), timeout=ATTESA) as r:
                return json.load(r)
        except urllib.error.HTTPError as e:
            # "from None": l'eccezione originale contiene l'indirizzo con la chiave
            if e.code == 401:
                raise ErroreTmdb("TMDb non accetta la chiave. Controllala in Impostazioni.", chiave=True, codice=401) from None
            if e.code == 404:
                raise ErroreTmdb("Questa voce non c'è più su TMDb.", codice=404) from None
            if e.code == 429:
                raise ErroreTmdb("Troppe richieste a TMDb. Aspetta qualche secondo e riprova.", codice=429) from None
            raise ErroreTmdb("TMDb ha un problema in questo momento. Riprova più tardi.", codice=e.code) from None
        except (urllib.error.URLError, socket.timeout, TimeoutError, OSError, ValueError):
            raise ErroreTmdb("Non riesco a collegarmi a TMDb. Controlla la connessione a Internet.") from None

    def verifica(self) -> None:
        self._get("/configuration")

    def cerca(self, titolo: str, anno: int | None = None, tipo: str = "film") -> list[dict]:
        serie = tipo == "serie"
        p = {"query": titolo, "language": "it-IT", "region": "IT", "include_adult": "false"}
        if anno:
            p["first_air_date_year" if serie else "year"] = anno
        return [{
            "tmdb_id": r["id"],
            "titolo": r.get("title") or r.get("name") or r.get("original_title") or r.get("original_name") or "",
            "titolo_originale": r.get("original_title") or r.get("original_name"),
            "anno": _anno(r.get("release_date") or r.get("first_air_date")),
            "trama": r.get("overview") or "",
            "locandina": self._url(r.get("poster_path"), "w185"),
        } for r in self._get("/search/tv" if serie else "/search/movie", **p).get("results", [])]

    def film(self, tmdb_id: int) -> dict:
        """Dati del film con gli stessi nomi dei campi dell'archivio."""
        d = self._get(f"/movie/{int(tmdb_id)}", language="it-IT", append_to_response="credits,release_dates")
        uscita_it = min((x["release_date"] for r in d.get("release_dates", {}).get("results", [])
                         if r.get("iso_3166_1") == "IT" for x in r.get("release_dates", [])
                         if x.get("type") in (2, 3) and x.get("release_date")), default=None)
        crediti = d.get("credits", {})
        persone = [{"nome": c["name"], "ruolo": "Regia", "personaggio": None, "tmdb_id": c["id"],
                    **self._foto(c)} for c in crediti.get("crew", []) if c.get("job") == "Director"]
        persone += [{"nome": c["name"], "ruolo": "Attrice" if c.get("gender") == 1 else "Attore",
                     "personaggio": c.get("character") or None, "tmdb_id": c["id"], **self._foto(c)}
                    for c in crediti.get("cast", [])[:ATTORI]]
        originale = d.get("original_title")
        return {
            "tmdb_id": d["id"],
            "titolo": d.get("title") or originale or "",
            "titolo_originale": originale,
            "anno": _anno(d.get("release_date")),
            "data_uscita": _data_italiana(uscita_it or d.get("release_date")),
            "genere": da_tmdb(g["id"] for g in d.get("genres", [])),
            "durata_min": d.get("runtime") or None,
            "nazione": ", ".join(NAZIONI.get(n["iso_3166_1"], n.get("name", "")) for n in
                                 d.get("production_countries", [])[:3]) or None,
            "produzione": ", ".join(c["name"] for c in d.get("production_companies", [])[:3]) or None,
            "trama": d.get("overview") or None,
            "persone": persone,
            "locandina_tmdb": d.get("poster_path"),
            "locandina_url": self._url(d.get("poster_path"), "w342"),
        }

    def serie(self, tmdb_id: int) -> dict:
        """Dati della serie con tutte le stagioni e gli episodi (esclusi gli speciali)."""
        via = f"/tv/{int(tmdb_id)}"
        d = self._get(via, language="it-IT", append_to_response="aggregate_credits")
        crediti = d.get("aggregate_credits", {})
        registi = sorted((c for c in crediti.get("crew", []) if any(j.get("job") == "Director" for j in c.get("jobs", []))),
                         key=lambda c: -(c.get("total_episode_count") or 0))[:2]
        persone = [{"nome": c["name"], "ruolo": "Regia", "personaggio": None, "tmdb_id": c["id"], **self._foto(c)}
                   for c in registi]
        persone += [{"nome": c["name"], "ruolo": "Attrice" if c.get("gender") == 1 else "Attore",
                     "personaggio": next((r["character"] for r in c.get("roles", []) if r.get("character")), None),
                     "tmdb_id": c["id"], **self._foto(c)} for c in crediti.get("cast", [])[:ATTORI]]
        numeri = [s["season_number"] for s in d.get("seasons", []) if s.get("season_number")]
        dettagli: dict = {}
        for i in range(0, len(numeri), 20):      # TMDb accetta 20 richieste unite per volta
            dettagli |= self._get(via, language="it-IT",
                                  append_to_response=",".join(f"season/{n}" for n in numeri[i:i + 20]))
        stagioni = []
        for n in numeri:
            s = dettagli.get(f"season/{n}") or {}
            stagioni.append({"numero": n, "titolo": s.get("name") or f"Stagione {n}", "anno": _anno(s.get("air_date")),
                             "episodi": [{"numero": e.get("episode_number"), "titolo": e.get("name") or None,
                                          "trama": e.get("overview") or None, "durata_min": e.get("runtime") or None}
                                         for e in s.get("episodes", [])]})
        return {
            "tmdb_id": d["id"], "titolo": d.get("name") or d.get("original_name") or "",
            "titolo_originale": d.get("original_name"), "anno": _anno(d.get("first_air_date")),
            "genere": da_tmdb(g["id"] for g in d.get("genres", [])),
            "nazione": ", ".join(NAZIONI.get(n, n) for n in d.get("origin_country", [])[:3]) or None,
            "produzione": ", ".join(c["name"] for c in d.get("production_companies", [])[:3]) or None,
            "trama": d.get("overview") or None, "persone": persone, "stagioni": stagioni,
            "locandina_tmdb": d.get("poster_path"), "locandina_url": self._url(d.get("poster_path"), "w342"),
        }

    def persona(self, nome: str, tmdb_id: int | None, film: set[int], serie: set[int]) -> dict | None:
        """Dati di una persona. Senza codice la si riconosce dai film che ha in comune con la collezione."""
        codici = [tmdb_id] if tmdb_id else [
            r["id"] for r in self._get("/search/person", query=nome, language="it-IT").get("results", [])[:5]]
        for codice in codici:
            d = self._get(f"/person/{int(codice)}", language="it-IT", append_to_response="movie_credits,tv_credits")
            def lavori(quali):
                c = d.get(quali, {})
                return {x["id"] for x in c.get("cast", []) + c.get("crew", [])}
            if tmdb_id or lavori("movie_credits") & film or lavori("tv_credits") & serie:
                return {"tmdb_id": d["id"], "data_nascita": _data_italiana(d.get("birthday")),
                        "luogo_nascita": d.get("place_of_birth") or None,
                        "data_morte": _data_italiana(d.get("deathday")), "biografia": d.get("biography") or None,
                        "filmografia": _filmografia(d), **self._foto(d)}
        return None

    def _foto(self, c: dict) -> dict:
        return {"foto_tmdb": c.get("profile_path"), "foto_url": self._url(c.get("profile_path"), "w185")}

    def _url(self, percorso: str | None, misura: str) -> str | None:
        return f"{self._immagini}/{misura}{percorso}" if percorso and _PERCORSO_IMG.fullmatch(percorso) else None

    def scarica(self, richieste: dict[str, str]) -> dict[str, bytes]:
        """{percorso: misura} → {percorso: JPEG}. Le immagini non scaricate mancano dal risultato."""
        def una(voce):
            percorso, misura = voce
            url = self._url(percorso, misura)
            if not url:
                return percorso, None
            try:
                req = urllib.request.Request(url, headers={"User-Agent": "Bobina"})
                with urllib.request.urlopen(req, timeout=ATTESA) as r:
                    dati = r.read(MAX_IMMAGINE + 1)
                return percorso, prepara_immagine(dati) if len(dati) <= MAX_IMMAGINE else None
            except (OSError, ValueError):
                return percorso, None
        if not richieste:
            return {}
        with ThreadPoolExecutor(max_workers=6) as pool:
            return {k: v for k, v in pool.map(una, richieste.items()) if v}
