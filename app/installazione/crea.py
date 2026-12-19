"""Crea l'installatore: cartella ..\\installazione e Bobina-<versione>-installazione.zip. Contiene solo il programma, senza film.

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

FILE = ("Installa Bobina.cmd", "installa.ps1", "disinstalla.ps1", "LEGGIMI.txt")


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
        for f in FILE:
            shutil.copy2(QUI / f, a.dest)
    nome = f"Bobina-{__version__}-installazione"
    with zipfile.ZipFile(a.dest / f"{nome}.zip", "w", zipfile.ZIP_DEFLATED) as z:
        for f in [a.dest / x for x in FILE] + sorted(x for x in (a.dest / "Bobina").rglob("*") if x.is_file()):
            z.write(f, f"{nome}/{f.relative_to(a.dest).as_posix()}")
    print("Pronta:", a.dest.resolve())


if __name__ == "__main__":
    main()
