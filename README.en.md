<p align="center"><img src="logo/out/logo-1024.png" width="160" alt="Bobina logo: a golden film reel with a strip of film in the colours of the Italian flag"></p>

# Bobina

[Italiano](README.md) · **English**

A catalogue for the films and TV series you own on disc, for Windows 11. It tells you what you have and, above all, **which slot on the shelf the disc is in**.

It is designed for people who are not at ease with computers: large text, a short menu, and buttons labelled with words. *Bobina* is Italian for "film reel".

![The film list with large covers](docs/img/film-scuro.png)

## What it does

- **Films and TV series** with poster, plot, cast, seasons and episodes, and the disc's position in plain sight.
- **Search** by title, actor, director or position, with filters for genre and disc type.
- **Adding a title in three steps**: details come from [TMDb](https://www.themoviedb.org), or you type them in.
- **Actors and directors** with photo, dates of birth and death, biography, filmography and the titles you own.
- **Your own rating** from 1 to 10.
- **Printed lists**, including in shelf order, and **export to Excel**.
- **Automatic backups**, plus the whole collection in a single `.7z` file you can export and import.
- **Dark and light themes**, three text sizes.

Your data stays on your computer. The interface is in Italian only; the guide translates every label.

| | |
|---|---|
| ![A film's page](docs/img/scheda-film.png) | ![The list in the light theme](docs/img/film-chiaro.png) |
| ![Searching for a film to add](docs/img/aggiungi-cerca.png) | ![The actors and directors page](docs/img/attori.png) |

## Installation

1. Download `Bobina-1.1.0-installazione.zip` from the [Releases](../../releases) page and extract the whole folder.
2. Double-click **Installa Bobina.cmd**. No administrator rights are needed.
3. Bobina opens empty: choose "Comincia una collezione nuova" (start a new collection) or "Importa una collezione" (import a collection).

**Already have Bobina?** Download `Bobina-1.1.0-aggiornamento.zip` (the update) and double-click **Aggiorna Bobina.cmd**: your collection stays as it is.

To see it with something in it, import the [sample collection](demo/Collezione%20di%20prova.7z): three public-domain films and the three people who made them.

Remove it from **Control Panel → Programs and Features → Bobina**. Your collection stays in `Documents\Bobina`.

## Guide

The [full guide](docs/GUIDE.en.md) covers every page with screenshots.

## For developers

Python 3.13, pywebview (WebView2) and SQLite; the interface is plain HTML, CSS and JavaScript with no build step. Structure and commands are in [app/LEGGIMI.md](app/LEGGIMI.md) (in Italian).

## Licence and credits

Bobina is released under the [MIT licence](LICENSE). Components by other authors keep their own: they are listed in [LICENZE-TERZE-PARTI.txt](LICENZE-TERZE-PARTI.txt).

- Data and images from TMDb. This product uses the TMDB API but is not endorsed or certified by TMDB.
- [Lucide](https://lucide.dev) icons, ISC licence.
- [Atkinson Hyperlegible](app/ui/assets/font/OFL-LICENSE.txt) typeface, SIL Open Font License.
- `.7z` files are read and written with [py7zr](https://github.com/miurahr/py7zr), LGPL 2.1.
- Posters and portraits in the sample collection are original drawings made for this project.
- The logo is animated with [Remotion](https://www.remotion.dev), which has its own licence: you only need it to render the animation again.
