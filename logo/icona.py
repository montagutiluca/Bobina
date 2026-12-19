"""Crea l'icona di Windows (app/ui/assets/bobina.ico) da out/logo-1024.png.

Da 48 pixel in su c'è il logo intero; nelle misure piccole solo la bobina, altrimenti non si distingue.
"""
from pathlib import Path

from PIL import Image, ImageDraw

QUI = Path(__file__).parent
logo = Image.open(QUI / "out/logo-1024.png").convert("RGBA")
K = logo.width / 256

intero = logo.crop([int(x * K) for x in (20, 12, 256, 248)])
# la bobina da sola: cerchio con centro (112, 106) e raggio 86, come in src/LogoLoop.tsx
maschera = Image.new("L", logo.size, 0)
ImageDraw.Draw(maschera).ellipse([x * K for x in (26, 20, 198, 192)], fill=255)
bobina = Image.composite(logo, Image.new("RGBA", logo.size), maschera).crop([int(x * K) for x in (25, 19, 199, 193)])

misure = [16, 20, 24, 32, 40, 48, 64, 128, 256]
immagini = [(bobina if n < 48 else intero).resize((n, n), Image.Resampling.LANCZOS) for n in misure]
dove = QUI.parent / "app/ui/assets/bobina.ico"
immagini[-1].save(dove, sizes=[(n, n) for n in misure], append_images=immagini[:-1])
print(dove, sorted(Image.open(dove).info["sizes"]))
