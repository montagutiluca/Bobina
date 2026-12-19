// Funzioni condivise fra le pagine.

export const $ = (s, el = document) => el.querySelector(s);
export const $$ = (s, el = document) => [...el.querySelectorAll(s)];
export const esc = (s) => String(s ?? '').replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
export const num = (n) => Number(n ?? 0).toLocaleString('it-IT');
export const icona = (id, classe = '') => `<svg class="icon ${classe}" aria-hidden="true"><use href="#i-${id}"/></svg>`;

/** Testo per confronti: minuscolo e senza accenti ("Città" → "citta"). */
export const normale = (s) => String(s ?? '').normalize('NFD').replace(/\p{M}/gu, '').toLowerCase();

export const stato = { info: null, ritorno: '' };  // ritorno: testo del pulsante Indietro

/** URL di un'immagine del server locale; w = larghezza della miniatura (120, 200, 300, 400, 600). */
export function img(rel, w) {
  if (!rel) return '';
  return `${stato.info.url_immagini}${rel.split('/').map(encodeURIComponent).join('/')}${w ? `?w=${w}` : ''}`;
}

/** Imposta titolo e sottotitolo in alto nella pagina. */
export function intestazione(titolo, sotto = '') {
  $('#titoloPagina').textContent = titolo;
  $('#sottoPagina').textContent = sotto;
}

/** Cambia pagina da qualunque modulo: vaiA('film', {id}) apre la scheda di quel film. */
export const vaiA = (pagina, dati = {}) => document.dispatchEvent(new CustomEvent('vai', { detail: { ...dati, pagina } }));

/** Torna alla pagina precedente (come il pulsante Indietro). */
export const indietro = () => document.dispatchEvent(new CustomEvent('indietro'));

/** Messaggio breve in basso. Gli avvisi restano più a lungo delle conferme. */
let timerMessaggio;
export function messaggio(testo, tipo = 'ok') {
  const el = $('#messaggio');
  el.innerHTML = `${icona(tipo === 'ok' ? 'check' : 'alert')}<span>${esc(testo)}</span>`;
  el.dataset.tipo = tipo;
  el.classList.add('visibile');
  clearTimeout(timerMessaggio);
  timerMessaggio = setTimeout(() => el.classList.remove('visibile'), tipo === 'ok' ? 3000 : 9000);
}

/** Domanda con due pulsanti → true/false. Esc e il pulsante già attivo sono sempre la scelta prudente. */
export function conferma({ titolo, testo, si, no = 'Annulla', pericolo = false }) {
  return new Promise((risolvi) => {
    const d = document.createElement('dialog');
    d.className = 'dialogo';
    d.setAttribute('aria-labelledby', 'dlgTitolo');
    d.innerHTML = `<h2 id="dlgTitolo">${esc(titolo)}</h2><p>${esc(testo)}</p>
      <div class="azioni"><button class="btn" value="no" autofocus>${esc(no)}</button>
      <button class="btn ${pericolo ? 'pericolo' : 'primario'}" value="si">${esc(si)}</button></div>`;
    d.addEventListener('click', (e) => { const b = e.target.closest('button'); if (b) d.close(b.value); });
    d.addEventListener('close', () => { d.remove(); risolvi(d.returnValue === 'si'); });
    document.body.append(d);
    d.showModal();
  });
}
