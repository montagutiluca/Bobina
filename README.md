<p align="center"><img src="logo/out/logo-1024.png" width="160" alt="Logo di Bobina: una bobina dorata con la pellicola tricolore"></p>

# Bobina

**Italiano** · [English](README.en.md)

Il catalogo dei film e delle serie TV di casa, per Windows 11. Dice che cosa hai e, soprattutto, **in che posizione dello scaffale sta il disco**.

È pensata per chi non ha confidenza con il computer: caratteri grandi, poche voci di menu, pulsanti con il nome scritto.

![L'elenco dei film con le copertine grandi](docs/img/film-scuro.png)

## Che cosa fa

- **Film e serie TV** con locandina, trama, cast, stagioni ed episodi, e la posizione del disco in evidenza.
- **Ricerca** per titolo, attore, regista o posizione, con filtri per genere e tipo di disco.
- **Aggiunta guidata in tre passi**: i dati arrivano da [TMDb](https://www.themoviedb.org), oppure si scrivono a mano.
- **Attori e registi** con foto, date di nascita e di morte, biografia, filmografia e i titoli che hai in collezione.
- **Voto personale** da 1 a 10.
- **Stampa** dell'elenco, anche in ordine di scaffale, ed **esportazione in Excel**.
- **Copie di sicurezza** automatiche, e tutta la collezione in un solo file `.7z` da esportare e importare.
- **Tema scuro e chiaro**, tre grandezze del testo.

I dati restano sul tuo computer. L'interfaccia è in italiano.

| | |
|---|---|
| ![La scheda di un film](docs/img/scheda-film.png) | ![L'elenco con il tema chiaro](docs/img/film-chiaro.png) |
| ![La ricerca di un film da aggiungere](docs/img/aggiungi-cerca.png) | ![La pagina degli attori e dei registi](docs/img/attori.png) |

## Installazione

1. Scarica `Bobina-1.1.0-installazione.zip` dalla pagina [Releases](../../releases) ed estrai tutta la cartella.
2. Fai doppio clic su **Installa Bobina.cmd**. Non servono permessi di amministratore.
3. Bobina si apre vuota: scegli «Comincia una collezione nuova» o «Importa una collezione».

**Hai già Bobina?** Scarica `Bobina-1.1.0-aggiornamento.zip` e fai doppio clic su **Aggiorna Bobina.cmd**: la collezione resta com'è.

Per vederla già piena, importa la [collezione di prova](demo/Collezione%20di%20prova.7z): tre film di pubblico dominio e i loro tre autori.

Si toglie da **Pannello di controllo → Programmi e funzionalità → Bobina**. La collezione resta in `Documenti\Bobina`.

## Guida

La [guida completa](docs/GUIDA.md) spiega ogni pagina con le schermate.

## Per chi sviluppa

Python 3.13, pywebview (WebView2) e SQLite; interfaccia in HTML, CSS e JavaScript senza build. Struttura e comandi sono in [app/LEGGIMI.md](app/LEGGIMI.md).

## Licenza e crediti

Bobina è distribuita con [licenza MIT](LICENSE). I componenti di altri autori mantengono la loro: sono elencati in [LICENZE-TERZE-PARTI.txt](LICENZE-TERZE-PARTI.txt).

- Dati e immagini da TMDb. Questo prodotto usa le API di TMDb, ma non è approvato né certificato da TMDb.
- Icone [Lucide](https://lucide.dev), licenza ISC.
- Carattere [Atkinson Hyperlegible](app/ui/assets/font/OFL-LICENSE.txt), licenza SIL Open Font License.
- I file `.7z` sono letti e scritti con [py7zr](https://github.com/miurahr/py7zr), licenza LGPL 2.1.
- Locandine e ritratti della collezione di prova sono disegni originali del progetto.
- Il logo è animato con [Remotion](https://www.remotion.dev), che ha una licenza propria: serve solo a chi vuole rigenerare l'animazione.
