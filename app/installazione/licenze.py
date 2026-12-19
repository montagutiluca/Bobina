"""Crea LICENZE-TERZE-PARTI.txt: le licenze di tutto quello che finisce nell'installatore.

Le librerie si ricavano dalle dipendenze di pyproject.toml, quindi una nuova dipendenza entra da sola.
Una libreria senza testo di licenza ferma la creazione: va aggiunta in SENZA_TESTO.
"""
import re
import sys
import tomllib
from importlib.metadata import distribution
from pathlib import Path

from packaging.requirements import Requirement

QUI = Path(__file__).resolve().parent
RADICE = QUI.parent.parent
DEST = RADICE / "LICENZE-TERZE-PARTI.txt"
TESTI = QUI / "licenze"
SENZA_TESTO = {"proxy-tools": "Licenza MIT, dichiarata dall'autore (Jonathan Tushman). Il pacchetto non ne include il testo.\n"
                              "MIT licence, as declared by the author. The package does not ship the licence text."}
DICHIARATE = {"clr-loader": "MIT", "pycryptodomex": "BSD-2-Clause, Public Domain", "pywebview": "BSD-3-Clause",
              "pyinstaller": "GPL-2.0-or-later, con eccezione per i programmi creati / with bootloader exception",
              "multivolumefile": "LGPL-2.1-or-later"}

INTRO = """LICENZE DEI COMPONENTI DI ALTRI AUTORI / THIRD-PARTY LICENCES

Bobina è distribuita con licenza MIT (file LICENSE). L'installatore contiene anche i componenti
elencati qui sotto, che mantengono la loro licenza.
Le librerie LGPL sono usate senza modifiche. Il codice sorgente di ogni versione si scarica
dall'indirizzo indicato; per sostituirle basta ricreare il programma con app/installazione/crea.py.

Bobina is released under the MIT licence (see LICENSE). The installer also contains the components
listed below, which keep their own licences.
The LGPL libraries are used unmodified. The source code of each version is available at the address
given; to replace them, rebuild the program with app/installazione/crea.py.
"""


def normale(nome: str) -> str:
    return re.sub(r"[-_.]+", "-", nome).lower()


def librerie() -> list:
    """Le dipendenze di Bobina e le dipendenze delle dipendenze, più setuptools e il lanciatore di PyInstaller."""
    progetto = tomllib.loads((QUI.parent / "pyproject.toml").read_text(encoding="utf-8"))
    da_vedere, viste = list(progetto["project"]["dependencies"]) + ["setuptools"], {}
    while da_vedere:
        r = Requirement(da_vedere.pop())
        if normale(r.name) in viste or (r.marker and not r.marker.evaluate({"extra": ""})):
            continue
        d = viste[normale(r.name)] = distribution(r.name)
        da_vedere += d.requires or []
    viste["pyinstaller"] = distribution("pyinstaller")
    return [viste[n] for n in sorted(viste)]


def testo(d) -> str:
    file = [f for f in d.files or [] if re.match(r"(licen[cs]e|copying)", f.name, re.I)
            and (".dist-info" in str(f))]
    parti = [f"[{f.name}]\n{Path(d.locate_file(f)).read_text(encoding='utf-8', errors='replace').strip()}" for f in sorted(file, key=str)]
    if parti:
        return "\n\n".join(dict.fromkeys(parti))
    return SENZA_TESTO[normale(d.name)]


def componenti() -> list[tuple[str, str, str, str]]:
    """(nome e versione, licenza, indirizzo, testo)"""
    v = ".".join(map(str, sys.version_info[:3]))
    leggi = lambda p: Path(p).read_text(encoding="utf-8", errors="replace").strip()  # noqa: E731
    uscita = [
        (f"Python {v}", "PSF-2.0", f"https://www.python.org/downloads/release/python-{v.replace('.', '')}/",
         leggi(Path(sys.base_prefix) / "LICENSE.txt")),
        ("Componenti inclusi in Python (OpenSSL, libffi, expat, zlib e altri)", "varie / various",
         "https://docs.python.org/3.13/license.html", leggi(TESTI / "python-componenti.rst")),
        ("SQLite", "pubblico dominio / public domain", "https://www.sqlite.org/copyright.html", ""),
        ("Microsoft Visual C++ Runtime", "Microsoft, file ridistribuibili / redistributable files",
         "https://learn.microsoft.com/cpp/windows/redistributing-visual-cpp-files", ""),
        ("Microsoft Edge WebView2 SDK", "BSD-3-Clause", "https://www.nuget.org/packages/Microsoft.Web.WebView2",
         leggi(TESTI / "webview2.txt")),
        ("Lucide (icone / icons)", "ISC, MIT", "https://lucide.dev", leggi(TESTI / "lucide.txt")),
        ("Atkinson Hyperlegible (carattere / typeface)", "OFL-1.1", "https://www.brailleinstitute.org/freefont/",
         leggi(QUI.parent / "ui" / "assets" / "font" / "OFL-LICENSE.txt")),
    ]
    for d in librerie():
        n = normale(d.name)
        licenza = DICHIARATE.get(n) or d.metadata.get("License-Expression") or d.metadata.get("License") or "?"
        uscita.append((f"{d.name} {d.version}", licenza, f"https://pypi.org/project/{d.name}/{d.version}/", testo(d)))
    return uscita


def crea() -> Path:
    c = componenti()
    righe = [INTRO, *(f"- {nome}: {licenza}" for nome, licenza, _, _ in c)]
    for nome, licenza, dove, t in c:
        righe += ["", "=" * 78, nome, f"Licenza / Licence: {licenza}", dove, "=" * 78]
        if t:
            righe += ["", t]
    corpo = "\n".join(r.rstrip() for r in "\n".join(righe).splitlines()) + "\n"
    DEST.write_text(corpo, encoding="utf-8", newline="\n")
    return DEST


if __name__ == "__main__":
    print(crea())
