# PyInstaller: cartella con Bobina.exe (parte prima di un file unico e dà meno falsi allarmi agli antivirus)
import sys
from pathlib import Path

APP = Path(SPECPATH).parent
sys.path.insert(0, str(APP))
from bobina import __version__
from PyInstaller.utils.win32.versioninfo import (FixedFileInfo, StringFileInfo, StringStruct, StringTable,
                                                 VarFileInfo, VarStruct, VSVersionInfo)

numeri = tuple(int(n) for n in __version__.split(".")) + (0,)
testi = {"ProductName": "Bobina", "FileDescription": "Bobina", "InternalName": "Bobina", "OriginalFilename": "Bobina.exe",
         "ProductVersion": __version__, "FileVersion": __version__}
versione = VSVersionInfo(ffi=FixedFileInfo(filevers=numeri, prodvers=numeri), kids=[
    StringFileInfo([StringTable("041004B0", [StringStruct(k, v) for k, v in testi.items()])]),
    VarFileInfo([VarStruct("Translation", [0x0410, 1200])])])

a = Analysis([str(APP / "installazione" / "avvio.py")], pathex=[str(APP)], datas=[(str(APP / "ui"), "ui")],
             excludes=["tkinter", "pytest", "bobina.sviluppo", "numpy"])
exe = EXE(PYZ(a.pure), a.scripts, exclude_binaries=True, name="Bobina", console=False, upx=False,
          icon=str(APP / "ui" / "assets" / "bobina.ico"), version=versione)
COLLECT(exe, a.binaries, a.datas, name="Bobina", upx=False)
