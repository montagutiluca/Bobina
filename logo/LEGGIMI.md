# Logo Bobina (Remotion)

Bobina dorata in stile retrò che avanza di uno scatto, come un proiettore, mentre la pellicola con il tricolore scorre di un fotogramma.
Il loop dura 2 s ed è perfetto: la bobina ha 5 fori e ruota di 72° a ogni scatto, la pellicola avanza esattamente di un fotogramma.
Il contorno in bronzo rende l'icona leggibile sia sul tema chiaro sia su quello scuro.

- `out/logo-loop.webm`: VP9 con canale alfa (trasparente), 256×256, 30 fps.
- `out/logo-1024.png`: lo stesso in grande; `icona.py` ne ricava `app/ui/assets/bobina.ico`, l'icona del programma.
- `out/logo.png`: fotogramma fisso, usato quando Windows chiede di ridurre le animazioni.

```powershell
npm run render:webm
npm run render:png
npm run render:icona
..\app\.venv\Scripts\python.exe icona.py
npm run studio
```

`npm run studio` apre l'anteprima interattiva. La composizione `LogoCheck` mostra il logo su sfondo scuro e chiaro affiancati.
Colori e tempi sono in `src/theme.ts`.
