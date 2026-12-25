# Guida a Bobina

**Italiano** · [English](GUIDE.en.md) · [Torna alla presentazione](../README.md)

- [Installare Bobina](#installare-bobina)
- [La prima apertura](#la-prima-apertura)
- [La chiave di TMDb](#la-chiave-di-tmdb)
- [Trovare un film](#trovare-un-film)
- [La scheda di un film](#la-scheda-di-un-film)
- [Aggiungere un film o una serie TV](#aggiungere-un-film-o-una-serie-tv)
- [Modificare, completare, eliminare](#modificare-completare-eliminare)
- [Attori e registi](#attori-e-registi)
- [Stampare ed esportare in Excel](#stampare-ed-esportare-in-excel)
- [Esportare e importare la collezione](#esportare-e-importare-la-collezione)
- [Tornare indietro a una copia automatica](#tornare-indietro-a-una-copia-automatica)
- [Tema e grandezza del testo](#tema-e-grandezza-del-testo)
- [Aggiornare o togliere Bobina](#aggiornare-o-togliere-bobina)
- [Se qualcosa non va](#se-qualcosa-non-va)

## Installare Bobina

Serve Windows 11.

1. Scarica `Bobina-1.1.0-installazione.zip` dalla pagina [Releases](../../../releases).
2. Fai clic con il pulsante destro sul file e scegli **Estrai tutto**.
3. Nella cartella estratta fai doppio clic su **Installa Bobina.cmd**.

Windows può mostrare un avviso blu, perché il programma non ha una firma digitale a pagamento. Se hai scaricato il file da questa pagina, scegli **Ulteriori informazioni** e poi **Esegui comunque**.

Alla fine Bobina si apre da sola. Da quel momento si apre dall'icona sul desktop o dal menu Start.

## La prima apertura

![La pagina di benvenuto](img/benvenuto.png)

Bobina è vuota e propone due strade:

- **Comincia una collezione nuova**: si parte da zero.
- **Importa una collezione**: si sceglie un file `.7z` esportato da un'altra Bobina. Per fare una prova puoi usare la [collezione di prova](../demo/Collezione%20di%20prova.7z), con tre film e tre autori.

![Una collezione appena creata](img/collezione-vuota.png)

## La chiave di TMDb

TMDb è l'archivio su Internet da cui Bobina prende locandine, trame e cast. Per usarlo serve una chiave gratuita, da inserire una volta sola. Senza chiave Bobina funziona lo stesso: i film si scrivono a mano.

1. Crea un account gratuito su [themoviedb.org](https://www.themoviedb.org/signup).
2. Apri [Impostazioni → API](https://www.themoviedb.org/settings/api) e chiedi una chiave per uso personale.
3. In Bobina apri **Impostazioni**, incolla la «Chiave API» e premi **Controlla e salva**.

![La pagina Impostazioni](img/impostazioni.png)

A TMDb vengono inviati solo la chiave e quello che cerchi: titoli e nomi.

## Trovare un film

![L'elenco dei film](img/film-scuro.png)

Scrivi nella casella in alto un titolo, un attore, un regista o una posizione: l'elenco si restringe mentre scrivi. `Ctrl + F` porta subito alla casella.

Sotto la casella trovi:

- i **generi**: premine uno per vedere solo quei film;
- **Supporto**: tutti, solo DVD o solo Blu-ray;
- **Ordina per**: titolo, anno, posizione, aggiunti di recente, voto;
- **Copertine**: grandi, piccole o elenco.

Il numero sotto ogni copertina è la **posizione** del disco nello scaffale.

La pagina **Serie TV** si usa allo stesso modo.

## La scheda di un film

![La scheda di un film](img/scheda-film.png)

Premi una copertina per aprire la scheda. Il riquadro **Dove si trova** dice la posizione del disco.

- **Il tuo voto**: premi una stella, da 1 a 10. «Togli il voto» lo cancella.
- Premi il nome di un regista o di un attore per aprire la sua scheda.
- In basso ci sono la trama, il cast, i dati del disco e le note. Nelle serie TV ci sono anche stagioni ed episodi.

Per tornare all'elenco premi **Torna ai film** oppure il tasto `Esc`.

## Aggiungere un film o una serie TV

Premi il pulsante grande **Aggiungi**, a sinistra.

**1. Cerca il film.** Scegli «Un film» o «Una serie TV», scrivi il titolo e premi **Cerca**. L'anno aiuta quando ci sono più film con lo stesso nome. Se un titolo è già in collezione, Bobina lo segnala con la sua posizione.

![La ricerca su TMDb](img/aggiungi-cerca.png)

Premi il risultato giusto. Se non lo trovi, o non hai Internet, premi **Inserisci a mano**.

**2. Controlla i dati.** Correggi quello che vuoi e premi **Avanti**.

**3. Dove lo metti.** Bobina propone la prima posizione dopo l'ultima usata. Cambiala se il disco va altrove, scegli il tipo di disco e premi **Aggiungi alla collezione**.

![La posizione del disco](img/aggiungi-posizione.png)

## Modificare, completare, eliminare

Dalla scheda di un film o di una serie:

- **Modifica** apre tutti i campi. Alla fine premi **Salva le modifiche**.
- **Completa con TMDb** cerca i dati mancanti. Prima di salvare fa vedere che cosa cambia e scegli tu.

![La modifica di un film](img/modifica.png)

Per la locandina premi **Cambia locandina**, oppure copia un'immagine da un altro programma e premi `Ctrl + V`.

Per eliminare un titolo apri **Modifica**, scendi in fondo e premi **Elimina questo film**. Bobina chiede conferma e prima fa una copia di sicurezza.

## Attori e registi

![La pagina Attori e Registi](img/attori.png)

Qui ci sono le persone dei tuoi film. Puoi cercarle per nome e mostrare solo gli attori o solo i registi.

![La scheda di un attore](img/scheda-attore.png)

Nella scheda vedi le date di nascita e di morte, il luogo di nascita, i titoli che hai in collezione, la biografia e la filmografia. **Aggiorna da TMDb** scarica i dati della persona; **Modifica** serve a correggerli a mano.

### Aggiornare tutte le persone insieme

**Aggiorna tutti da TMDb** scarica foto, date di nascita e di morte e filmografia di tutti.

![La finestra dell'aggiornamento](img/aggiorna-tutti.png)

Togli il segno di spunta da quello che non ti interessa. «Tieni i miei» aggiunge solo ciò che manca; «Sostituiscili con quelli di TMDb» cambia anche i dati che hai già. Intanto puoi continuare a usare Bobina, e alla fine puoi annullare tutto.

## Stampare ed esportare in Excel

![La pagina Stampa ed esporta](img/stampa.png)

In **Stampa ed esporta** scegli l'ordine, che cosa stampare e la grandezza dei caratteri. L'anteprima cambia subito. L'ordine **Per scaffale** è comodo da tenere accanto ai dischi.

Per avere un PDF, nella finestra di stampa scegli la stampante «Microsoft Print to PDF».

Più in basso, **Crea il file di Excel** mette in un file film, serie TV, episodi e l'elenco per scaffale.

Per stampare una sola scheda, aprila e premi **Stampa** oppure `Ctrl + P`.

## Esportare e importare la collezione

Serve per cambiare computer e per non perdere niente se il computer si guasta.

![Le copie di sicurezza](img/copie.png)

**Per esportare**: apri **Impostazioni**, premi **Esporta la collezione** e scegli dove salvarla, meglio su una chiavetta o su un altro disco. Film, serie, attori e immagini finiscono in un solo file compresso, per esempio `Collezione di Bobina 2026-12-20.7z`. Alla fine Bobina rilegge tutto il file per controllare che sia buono.

**Per importare**: premi **Importa una collezione** e scegli il file. Su un computer nuovo il pulsante è già nella pagina di benvenuto.

![La conferma prima di importare](img/importa.png)

> [!IMPORTANT]
> La collezione importata **prende il posto** di quella presente: le due non si sommano. Prima Bobina salva l'archivio di adesso tra le copie automatiche.

> [!WARNING]
> Il file esportato contiene anche la tua chiave di TMDb. Se vuoi dare la collezione a qualcun altro, togli prima la chiave da Impostazioni con **Togli la chiave**, esporta, e poi rimettila.

## Tornare indietro a una copia automatica

Bobina copia l'archivio da sola prima della prima modifica di ogni giorno e prima delle operazioni importanti. Tiene le ultime 10 copie di ogni tipo.

Per tornare a una copia apri **Impostazioni**, scendi a **Copie automatiche**, scegli la data e conferma con **Ripristina**.

Le copie automatiche non contengono le immagini e stanno sullo stesso disco: non sostituiscono l'esportazione.

## Tema e grandezza del testo

In alto a destra, in ogni pagina, scegli il tema **Scuro** o **Chiaro** e una delle tre grandezze del testo.

| Tema chiaro | Testo molto grande |
|---|---|
| ![Il tema chiaro](img/film-chiaro.png) | ![Il testo molto grande](img/testo-grande.png) |

Bobina ricorda queste scelte, e anche la posizione e la grandezza della finestra.

## Aggiornare o togliere Bobina

**Aggiornare**:

1. Chiudi Bobina.
2. Scarica dalla pagina [Releases](../../../releases) il file che finisce con `-aggiornamento.zip`, per esempio `Bobina-1.1.0-aggiornamento.zip`, ed estrai tutta la cartella.
3. Fai doppio clic su **Aggiorna Bobina.cmd**.

Il pacchetto contiene solo il programma e non tocca la collezione. Se serve, alla prima apertura Bobina prepara l'archivio per la versione nuova, dopo averne fatto una copia di sicurezza.

**Togliere**: apri **Pannello di controllo → Programmi e funzionalità**, scegli **Bobina** e premi **Disinstalla**. La collezione resta in `Documenti\Bobina`: se reinstalli, la ritrovi. Per eliminare anche quella, cancella la cartella.

## Se qualcosa non va

| Che cosa succede | Che cosa fare |
|---|---|
| «Manca la chiave di TMDb» | Inseriscila in Impostazioni: vedi [La chiave di TMDb](#la-chiave-di-tmdb). |
| La ricerca non trova il film | Prova con meno parole, senza l'anno o con il titolo originale. Altrimenti premi **Inserisci a mano**. |
| La ricerca non parte | Controlla la connessione a Internet. |
| «Non è una collezione di Bobina» | Il file scelto è rovinato o non è un'esportazione di Bobina. Prova con un'altra copia. |
| Hai fatto una modifica sbagliata | [Torna a una copia automatica](#tornare-indietro-a-una-copia-automatica). |
| Bobina non si apre | Riavvia il computer. Se non basta, reinstallala: la collezione non viene toccata. |

### Scorciatoie

| Tasti | Azione |
|---|---|
| `Ctrl + F` | Va alla casella di ricerca |
| `Ctrl + P` | Stampa la scheda aperta |
| `Ctrl + V` | In Modifica, incolla l'immagine copiata |
| `Esc` | Torna all'elenco, o annulla |
