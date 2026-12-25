# Bobina user guide

[Italiano](GUIDA.md) · **English** · [Back to the overview](../README.en.md)

Bobina's interface is in Italian only. This guide gives each label as it appears on screen, followed by its meaning.

- [The menu](#the-menu)
- [Installing Bobina](#installing-bobina)
- [Opening it for the first time](#opening-it-for-the-first-time)
- [The TMDb key](#the-tmdb-key)
- [Finding a film](#finding-a-film)
- [A film's page](#a-films-page)
- [Adding a film or a TV series](#adding-a-film-or-a-tv-series)
- [Editing, completing, deleting](#editing-completing-deleting)
- [Actors and directors](#actors-and-directors)
- [Printing and exporting to Excel](#printing-and-exporting-to-excel)
- [Exporting and importing the collection](#exporting-and-importing-the-collection)
- [Going back to an automatic backup](#going-back-to-an-automatic-backup)
- [Theme and text size](#theme-and-text-size)
- [Updating or removing Bobina](#updating-or-removing-bobina)
- [Troubleshooting](#troubleshooting)

## The menu

| On screen | Meaning |
|---|---|
| **Film** | Films |
| **Serie TV** | TV series |
| **Attori e Registi** | Actors and directors |
| **Stampa ed esporta** | Print and export |
| **Aggiungi** | Add a film or series |
| **Impostazioni** | Settings |

In dialogs, **Annulla** means cancel.

## Installing Bobina

You need Windows 11.

1. Download `Bobina-1.1.0-installazione.zip` from the [Releases](../../../releases) page.
2. Right-click the file and choose **Extract all**.
3. In the extracted folder, double-click **Installa Bobina.cmd**.

Windows may show a blue warning, because the program has no paid digital signature. If you downloaded the file from this page, choose **More info** and then **Run anyway**.

Bobina opens by itself when the installation ends. After that, open it from the desktop icon or the Start menu.

## Opening it for the first time

![The welcome page](img/benvenuto.png)

Bobina is empty and offers two ways to begin:

- **Comincia una collezione nuova** (start a new collection): begin from scratch.
- **Importa una collezione** (import a collection): pick a `.7z` file exported from another copy of Bobina. To try it out, use the [sample collection](../demo/Collezione%20di%20prova.7z), with three films and three people.

![A newly created collection](img/collezione-vuota.png)

**Aggiungi il primo film** means "add the first film".

## The TMDb key

TMDb is the online database that gives Bobina its posters, plots and cast lists. Using it requires a free key, which you enter once. Bobina also works without a key: you type in the details yourself.

1. Create a free account at [themoviedb.org](https://www.themoviedb.org/signup).
2. Open [Settings → API](https://www.themoviedb.org/settings/api) and request a key for personal use.
3. In Bobina open **Impostazioni** (settings), paste the API key and press **Controlla e salva** (check and save).

![The settings page](img/impostazioni.png)

Only the key and what you search for (titles and names) are sent to TMDb. Bobina asks TMDb for details in Italian.

## Finding a film

![The film list](img/film-scuro.png)

Type a title, an actor, a director or a position in the box at the top: the list narrows as you type. `Ctrl + F` jumps straight to the box.

Below the box:

- the **genres**: press one to see only those films. **Tutti i generi** means "all genres";
- **Supporto** (disc type): **Tutti** (all), DVD or Blu-ray;
- **Ordina per** (sort by): title, year, position, recently added, rating;
- **Copertine** (covers): **Grandi** (large), **Piccole** (small) or **Elenco** (list).

The number under each cover is the disc's **position** on the shelf.

The **Serie TV** page works the same way.

## A film's page

![A film's page](img/scheda-film.png)

Press a cover to open its page. The **Dove si trova** (where it is) box shows the disc's position.

- **Il tuo voto** (your rating): press a star, from 1 to 10. **Togli il voto** removes it.
- Press a director's or actor's name to open their page.
- The tabs below hold the plot (**Trama**), the cast, the disc details (**Disco**) and the notes (**Note e altro**). TV series also have seasons and episodes.

To return to the list, press **Torna ai film** (back to films) or the `Esc` key.

## Adding a film or a TV series

Press the large **Aggiungi** (add) button on the left.

**1. Cerca il film (find the film).** Choose **Un film** (a film) or **Una serie TV** (a TV series), type the title and press **Cerca** (search). The year helps when several films share a name. If you already own a title, Bobina says so with **Ce l'hai già** and shows its position.

![Searching TMDb](img/aggiungi-cerca.png)

Press the right result. If it isn't there, or you have no Internet connection, press **Inserisci a mano** (enter by hand).

**2. Controlla i dati (check the details).** Correct anything you like and press **Avanti** (next).

**3. Dove lo metti (where you put it).** Bobina suggests the first position after the last one used. Change it if the disc goes elsewhere, choose the disc type and press **Aggiungi alla collezione** (add to the collection).

![The disc's position](img/aggiungi-posizione.png)

## Editing, completing, deleting

From the page of a film or series:

- **Modifica** (edit) opens every field. Finish with **Salva le modifiche** (save changes).
- **Completa con TMDb** (complete with TMDb) looks up missing details. It shows what would change before saving, and you decide.

![Editing a film](img/modifica.png)

To change the poster press **Cambia locandina**, or copy an image from another program and press `Ctrl + V`.

To delete a title open **Modifica**, scroll to the bottom and press **Elimina questo film** (delete this film). Bobina asks you to confirm and makes a backup first.

## Actors and directors

![The actors and directors page](img/attori.png)

This page lists the people in your films. You can search by name and show only actors (**Attori**) or only directors (**Registi**).

![An actor's page](img/scheda-attore.png)

A person's page shows the dates of birth and death (**Data di nascita**, **Data di morte**), the place of birth, the titles you own, the biography and the filmography. **Aggiorna da TMDb** (update from TMDb) downloads that person's details; **Modifica** lets you correct them by hand.

### Updating everyone at once

**Aggiorna tutti da TMDb** (update all from TMDb) downloads everyone's photo, dates of birth and death, and filmography.

![The update window](img/aggiorna-tutti.png)

Untick **Foto** (photo), **Data di nascita** (date of birth), **Data di morte** (date of death) or **Filmografia** (filmography) if you don't need it. **Tieni i miei** (keep mine) only fills in what is missing; **Sostituiscili con quelli di TMDb** (replace them with TMDb's) also changes what you already have. Start with **Avvia l'aggiornamento**. You can keep using Bobina meanwhile, and undo everything at the end.

## Printing and exporting to Excel

![The print and export page](img/stampa.png)

On **Stampa ed esporta** choose the order, what to print and the size of the text. The preview changes straight away. **Alfabetico** is alphabetical order; **Per scaffale** is shelf order, handy to keep next to the discs.

To get a PDF, choose the "Microsoft Print to PDF" printer in the print window.

Further down, **Crea il file di Excel** (create the Excel file) puts films, TV series, episodes and the shelf list in one file.

To print a single page, open it and press **Stampa** (print) or `Ctrl + P`.

## Exporting and importing the collection

Use this to move to another computer, and to lose nothing if the computer breaks.

![The backup section](img/copie.png)

**To export**: open **Impostazioni**, press **Esporta la collezione** (export the collection) and choose where to save it, preferably a USB stick or another disk. Films, series, people and images all go into a single compressed file, for example `Collezione di Bobina 2026-12-20.7z`. Bobina then reads the whole file back to check that it is good.

**To import**: press **Importa una collezione** and choose the file. On a new computer the button is already on the welcome page.

![The confirmation before importing](img/importa.png)

The button to go ahead is **Scegli il file** (choose the file).

> [!IMPORTANT]
> The imported collection **replaces** the current one: the two are not merged. Bobina first saves the current catalogue among the automatic backups.

> [!WARNING]
> The exported file also contains your TMDb key. To give the collection to someone else, first remove the key in Impostazioni with **Togli la chiave** (remove the key), export, and then enter it again.

## Going back to an automatic backup

Bobina backs up the catalogue by itself before the first change of each day and before important operations. It keeps the last 10 backups of each kind.

To go back to one, open **Impostazioni**, scroll to **Copie automatiche** (automatic backups), choose the date and confirm with **Ripristina** (restore).

Automatic backups do not include images and sit on the same disk: they do not replace exporting.

## Theme and text size

At the top right of every page, choose the **Scuro** (dark) or **Chiaro** (light) theme and one of three text sizes.

| Light theme | Largest text |
|---|---|
| ![The light theme](img/film-chiaro.png) | ![The largest text](img/testo-grande.png) |

Bobina remembers these choices, along with the size and position of its window.

## Updating or removing Bobina

**Updating**:

1. Close Bobina.
2. From the [Releases](../../../releases) page download the file ending in `-aggiornamento.zip` (update), for example `Bobina-1.1.0-aggiornamento.zip`, and extract the whole folder.
3. Double-click **Aggiorna Bobina.cmd**.

The package contains only the program and leaves your collection alone. If needed, Bobina prepares the catalogue for the new version the first time it opens, after making a backup.

**Removing**: open **Control Panel → Programs and Features**, choose **Bobina** and press **Uninstall**. The collection stays in `Documents\Bobina`, and you will find it again if you reinstall. To delete that too, delete the folder.

## Troubleshooting

| What happens | What to do |
|---|---|
| "Manca la chiave di TMDb" (the TMDb key is missing) | Enter it in Impostazioni: see [The TMDb key](#the-tmdb-key). |
| The search doesn't find the film | Try fewer words, without the year, or with the original title. Otherwise press **Inserisci a mano**. |
| The search doesn't start | Check your Internet connection. |
| "Non è una collezione di Bobina" (this is not a Bobina collection) | The file is damaged or was not exported by Bobina. Try another copy. |
| You made a change by mistake | [Go back to an automatic backup](#going-back-to-an-automatic-backup). |
| Bobina doesn't open | Restart the computer. If that isn't enough, reinstall it: your collection is left alone. |

### Keyboard shortcuts

| Keys | Action |
|---|---|
| `Ctrl + F` | Go to the search box |
| `Ctrl + P` | Print the open page |
| `Ctrl + V` | While editing, paste the copied image |
| `Esc` | Back to the list, or cancel |
