// Pagina Impostazioni: chiave di TMDb, copie di sicurezza e cartella dei dati.
import { chiama } from './ponte.js';
import { $, esc, icona, intestazione, messaggio, conferma, stato } from './comune.js';
import * as Copie from './copie.js';

/** `cambiati` viene chiamata quando un ripristino ha cambiato l'archivio; `rileggi` aggiorna solo le informazioni. */
export function mostra({ cambiati, rileggi }) {
  const ridisegna = () => mostra({ cambiati, rileggi });
  intestazione('Impostazioni');
  const c = stato.info.chiave_tmdb;
  $('#contenuto').innerHTML = `
    <section class="blocco"><h2>Chiave di TMDb</h2>
      <p>TMDb è l'archivio su Internet da cui Bobina prende locandine, trame e cast quando aggiungi un film.
         A TMDb vengono inviati solo la chiave e il titolo cercato.</p>
      ${c ? `<p class="esito-ok">${icona('check')}La chiave è stata salvata.</p>` : `
      <ol class="istruzioni">
        <li>Crea un account gratuito su <a href="https://www.themoviedb.org/signup" target="_blank" rel="noopener">themoviedb.org</a>.</li>
        <li>Apri <a href="https://www.themoviedb.org/settings/api" target="_blank" rel="noopener">Impostazioni → API</a> e chiedi una chiave per uso personale.</li>
        <li>Copia la «Chiave API» e incollala qui sotto.</li>
      </ol>`}
      <form id="chiave"><div class="campo"><label for="k">${c ? 'Sostituisci con un\'altra chiave' : 'Chiave API'}</label>
        <input id="k" autocomplete="off" spellcheck="false" aria-describedby="ek"><div class="errore" id="ek" role="alert"></div></div>
        <div class="azioni"><button class="btn primario">${icona('check')}Controlla e salva</button>
        ${c ? `<button type="button" class="btn" id="togli">${icona('trash')}Togli la chiave</button>` : ''}</div></form>
      <p class="crediti">Questo prodotto usa le API di TMDb, ma non è approvato né certificato da TMDb.</p>
    </section>
    ${Copie.riquadro()}
    <section class="blocco"><h2>I tuoi dati</h2>
      <p>Film, immagini e copie automatiche sono in <code>${esc(stato.info.cartella_dati)}</code>.</p>
      <div class="azioni"><button class="btn" id="apriDati">${icona('folder')}Apri la cartella</button></div>
    </section>`;
  Copie.attiva({ riapri: cambiati, ridisegna: async () => { await rileggi(); if ($('#copie')) { const y = window.scrollY; ridisegna(); window.scrollTo(0, y); } } });
  $('#apriDati').addEventListener('click', async () => { if (!await chiama('apri_cartella_dati')) messaggio('Non riesco ad aprire la cartella.', 'avviso'); });
  window.scrollTo(0, 0);

  const form = $('#chiave'), errore = $('#ek');
  form.addEventListener('submit', async (e) => {
    e.preventDefault();
    const b = $('.primario', form), k = $('#k').value.trim();
    if (!k) { errore.textContent = 'Incolla la chiave qui sopra.'; return $('#k').focus(); }
    b.disabled = true;
    errore.textContent = '';
    const r = await chiama('imposta_chiave_tmdb', k).catch(() => ({ ok: false, errore: 'Non sono riuscito a salvare la chiave.' }));
    b.disabled = false;
    if (!r.ok) { errore.textContent = r.errore; return; }
    stato.info.chiave_tmdb = true;
    messaggio('Chiave salvata');
    if (form.isConnected) ridisegna();
  });
  $('#togli')?.addEventListener('click', async () => {
    if (!await conferma({ titolo: 'Togliere la chiave?', testo: 'Non potrai più cercare i film su TMDb finché non ne inserisci un\'altra.', si: 'Togli la chiave' })) return;
    await chiama('imposta_chiave_tmdb', '');
    stato.info.chiave_tmdb = false;
    messaggio('Chiave tolta');
    if (form.isConnected) ridisegna();
  });
}
