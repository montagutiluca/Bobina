# Bobina: codice dell'app

Python 3.13 + pywebview (WebView2) + SQLite. Per usare il programma c'è la [guida](../docs/GUIDA.md).

## Struttura
```
bobina/
  config.py      percorsi (dati in Documenti\Bobina; BOBINA_DATI la sostituisce)
  db.py          schema SQLite e connessione
  migrazione.py  import da un'esportazione di PerCiGal 2
  immagini.py    server immagini locale con miniature
  archivio.py    salvataggio, eliminazione, copie di sicurezza, immagini nuove
  persone.py     attori e registi: elenco, scheda, modifica, schede doppie
  esporta.py     dati per la stampa ed esportazione in Excel
  aggiorna_persone.py  aggiornamento da TMDb di tutte le persone insieme
  aggiornamenti.py  passaggi da una versione dello schema alla successiva
  generi.py      elenco dei generi, decodifica, codici TMDb
  tmdb.py        ricerca e schede da TMDb (film, serie TV, persone)
  api.py         funzioni chiamate dall'interfaccia
  copie.py       copie di sicurezza: elenco, ripristino, esportazione e importazione in .7z
  finestra.py    posizione della finestra, una sola Bobina aperta
  app.py         finestra (python -m bobina)
  sviluppo.py    interfaccia nel browser con le stesse API (solo sviluppo)
ui/              HTML, CSS e JS senza build; font e logo inclusi
tests/           pytest
installazione/   eseguibile (PyInstaller) e installatore
```

## Comandi
Preparare l'ambiente:

```powershell
py -3.13 -m venv .venv
```

```powershell
.venv\Scripts\python.exe -m pip install "pywebview>=6.2" "pillow>=13.0" "openpyxl>=3.1" "py7zr>=1.1" "pytest>=9.2" "pyinstaller>=6.16"
```

Avviare l'app (finestra). `BOBINA_DATI` è la cartella dei dati; senza, si usa Documenti\Bobina:

```powershell
$env:BOBINA_DATI='..\dati_sviluppo'; .venv\Scripts\python.exe -m bobina
```

Avviare l'interfaccia nel browser (sviluppo), su http://127.0.0.1:8766:

```powershell
$env:BOBINA_DATI='..\dati_sviluppo'; .venv\Scripts\python.exe -m bobina.sviluppo
```

Provare la ricerca senza Internet e senza una chiave vera: TMDb finto sulla porta 8767 (chiave accettata: 32 volte `a`), poi l'interfaccia collegata a quello. Usare una copia dei dati, perché i film aggiunti vengono salvati davvero:

```powershell
.venv\Scripts\python.exe tests\finto_tmdb.py
```

```powershell
.venv\Scripts\python.exe -m bobina.sviluppo --tmdb http://127.0.0.1:8767
```

Eseguire i test:

```powershell
.venv\Scripts\python.exe -m pytest
```

Ricreare la collezione di prova (tre film e tre artisti) in `..\demo`:

```powershell
.venv\Scripts\python.exe ..\demo\crea.py
```

Creare i pacchetti di installazione e di aggiornamento, in `..\installazione`. Contengono solo il programma, senza film, e il comando aggiorna `..\LICENZE-TERZE-PARTI.txt` con le licenze delle librerie:

```powershell
.venv\Scripts\python.exe installazione\crea.py
```

Importare un'esportazione di PerCiGal 2 (cartella con `percigal.sqlite` e `immagini\`). I test di questa parte usano una collezione privata e non sono nel repository:

```powershell
.venv\Scripts\python.exe -m bobina.migrazione --export ..\export --dati ..\dati_sviluppo
```

Per una versione nuova cambiare prima il numero in `bobina/__init__.py` e `pyproject.toml`.

Con `BOBINA_DEBUG=1` la finestra apre anche gli strumenti per sviluppatori.
