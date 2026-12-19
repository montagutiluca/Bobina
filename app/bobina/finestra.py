"""Posizione della finestra fra una volta e l'altra, e una sola Bobina aperta per archivio.

Le misure sono in pixel fisici (quelli di WinForms): così la finestra torna esattamente
dov'era, anche su un secondo schermo o con l'ingrandimento di Windows.
"""
from __future__ import annotations

import ctypes
import hashlib
import json
from ctypes import wintypes
from pathlib import Path

CHIAVI = ("x", "y", "larghezza", "altezza")
VISIBILE = (200, 40)      # quanto della barra del titolo deve restare sullo schermo per poterla afferrare


def leggi(file: Path) -> dict | None:
    try:
        d = json.loads(file.read_text(encoding="utf-8"))
        r = {k: int(d[k]) for k in CHIAVI} | {"massimizzata": bool(d.get("massimizzata"))}
    except (OSError, ValueError, KeyError, TypeError):
        return None
    return r if r["larghezza"] > 0 and r["altezza"] > 0 else None


def scrivi(file: Path, d: dict) -> None:
    tmp = file.with_suffix(".tmp")
    try:
        tmp.write_text(json.dumps(d), encoding="utf-8")
        tmp.replace(file)
    except OSError:
        pass              # si perde solo la posizione


def sistema(d: dict, aree: list[tuple[int, int, int, int]]) -> dict:
    """La stessa posizione, se è ancora raggiungibile; altrimenti (schermo staccato, risoluzione
    diversa) la finestra rientra nello schermo più vicino. `aree`: x, y, larghezza, altezza."""
    x, y, w, h = (d[k] for k in CHIAVI)

    def comune(a, altezza):
        return max(0, min(x + w, a[0] + a[2]) - max(x, a[0])), max(0, min(y + altezza, a[1] + a[3]) - max(y, a[1]))

    if not aree or any(l >= VISIBILE[0] and a >= VISIBILE[1] * .7 for l, a in (comune(a, VISIBILE[1]) for a in aree)):
        return d
    cx, cy = x + w / 2, y + h / 2
    ax, ay, aw, ah = min(aree, key=lambda a: (max(a[0] - cx, 0, cx - a[0] - a[2])) ** 2 + (max(a[1] - cy, 0, cy - a[1] - a[3])) ** 2)
    w, h = min(w, aw), min(h, ah)
    return d | {"x": max(ax, min(x, ax + aw - w)), "y": max(ay, min(y, ay + ah - h)), "larghezza": w, "altezza": h}


def ricorda(finestra, file: Path) -> None:
    """Riapre la finestra dov'era e salva la posizione alla chiusura."""

    def prima_di_mostrare():
        d = leggi(file)
        if not d:
            return
        import System.Windows.Forms as WF
        from System.Drawing import Rectangle
        form = finestra.native
        aree = [(a.X, a.Y, a.Width, a.Height) for a in (s.WorkingArea for s in WF.Screen.AllScreens)]
        d = sistema(d, aree)
        form.StartPosition = WF.FormStartPosition.Manual
        form.Bounds = Rectangle(*(d[k] for k in CHIAVI))
        if d["massimizzata"]:
            form.WindowState = WF.FormWindowState.Maximized

    def alla_chiusura():
        import System.Windows.Forms as WF
        form = finestra.native
        normale = form.WindowState == WF.FormWindowState.Normal
        b = form.Bounds if normale else form.RestoreBounds       # ridotta a icona o a tutto schermo: la misura di prima
        scrivi(file, dict(zip(CHIAVI, (b.X, b.Y, b.Width, b.Height)))
               | {"massimizzata": form.WindowState == WF.FormWindowState.Maximized})

    finestra.events.before_show += prima_di_mostrare
    finestra.events.closing += alla_chiusura


# --- una sola Bobina alla volta ----------------------------------------------------------

_blocco = None            # tenuto fino alla fine del programma


def gia_aperta(cartella: Path) -> bool:
    """True se un'altra Bobina usa già questo archivio. Altrimenti lo prenota."""
    global _blocco
    nome = "Bobina-" + hashlib.sha256(str(cartella.resolve()).lower().encode()).hexdigest()[:16]
    k = ctypes.WinDLL("kernel32", use_last_error=True)
    k.CreateMutexW.restype = wintypes.HANDLE
    k.CreateMutexW.argtypes = (wintypes.LPVOID, wintypes.BOOL, wintypes.LPCWSTR)
    _blocco = k.CreateMutexW(None, False, nome)
    return ctypes.get_last_error() == 183      # ERROR_ALREADY_EXISTS


def porta_davanti() -> bool:
    """Mostra la finestra di Bobina già aperta."""
    u = ctypes.WinDLL("user32")
    trovate = []

    @ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)
    def guarda(hwnd, _):
        titolo, classe = ctypes.create_unicode_buffer(64), ctypes.create_unicode_buffer(64)
        u.GetWindowTextW(hwnd, titolo, 64)
        u.GetClassNameW(hwnd, classe, 64)
        if titolo.value == "Bobina" and classe.value.startswith("WindowsForms") and u.IsWindowVisible(hwnd):
            trovate.append(hwnd)
        return True

    u.EnumWindows(guarda, 0)
    for hwnd in trovate[:1]:
        if u.IsIconic(hwnd):
            u.ShowWindow(hwnd, 9)              # SW_RESTORE
        u.SetForegroundWindow(hwnd)
    return bool(trovate)
