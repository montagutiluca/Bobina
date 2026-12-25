"""Crea in ..\\installazione i pacchetti Bobina-<versione>-installazione.zip e -aggiornamento.zip. Solo il programma, senza film.

    .venv\\Scripts\\python.exe installazione\\crea.py [--dest ..\\installazione]
"""
import argparse
import shutil
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path

QUI = Path(__file__).resolve().parent
APP = QUI.parent
sys.path.insert(0, str(APP))
from bobina import __version__  # noqa: E402
import licenze  # noqa: E402

COMUNI = {f: f for f in ("installa.ps1", "disinstalla.ps1")}
PACCHETTI = {      # {nome nel pacchetto: file di questa cartella}
    "installazione": {"Installa Bobina.cmd": "Installa Bobina.cmd", "LEGGIMI.txt": "LEGGIMI.txt", **COMUNI},
    "aggiornamento": {"Aggiorna Bobina.cmd": "Aggiorna Bobina.cmd", "LEGGIMI.txt": "LEGGIMI-aggiornamento.txt", **COMUNI},
}


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--dest", type=Path, default=APP.parent / "installazione")
    a = ap.parse_args()
    a.dest.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as t:
        t = Path(t)
        subprocess.run([sys.executable, "-m", "PyInstaller", "--noconfirm", "--clean", "--log-level", "WARN",
                        "--distpath", str(t / "dist"), "--workpath", str(t / "build"), str(QUI / "bobina.spec")], check=True)
        shutil.rmtree(a.dest / "Bobina", ignore_errors=True)
        shutil.copytree(t / "dist" / "Bobina", a.dest / "Bobina")
        # nella cartella del programma, così restano anche dopo l'installazione
        shutil.copy2(APP.parent / "LICENSE", a.dest / "Bobina" / "LICENSE.txt")
        shutil.copy2(licenze.crea(), a.dest / "Bobina")
    programma = sorted(x for x in (a.dest / "Bobina").rglob("*") if x.is_file())
    for tipo, file in PACCHETTI.items():
        nome = f"Bobina-{__version__}-{tipo}"
        with zipfile.ZipFile(a.dest / f"{nome}.zip", "w", zipfile.ZIP_DEFLATED) as z:
            for dentro, sorgente in file.items():
                z.write(QUI / sorgente, f"{nome}/{dentro}")
            for f in programma:
                z.write(f, f"{nome}/{f.relative_to(a.dest).as_posix()}")
    print("Pronta:", a.dest.resolve())


if __name__ == "__main__":
    main()
