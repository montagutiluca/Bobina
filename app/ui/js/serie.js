// Pagina Serie TV: elenco e scheda con stagioni ed episodi.
import { chiama } from './ponte.js';
import { $, esc, num, icona, normale, intestazione, vaiA } from './comune.js';
import { carta, disegnaScheda, riga } from './pezzi.js';

let serie = null;
let testo = '';

export const elencoSerie = () => serie ?? [];
export const invalida = () => { serie = null; };
export async function carica() {
  serie ??= (await chiama('elenco_serie'))
    .map((s) => ({ ...s, _cerca: normale([s.titolo, s.titolo_originale, s.persone].join('|')) }))
    .sort((a, b) => a.titolo.localeCompare(b.titolo, 'it', { numeric: true }));
}

const quante = (n, una, tante) => `${num(n)} ${n === 1 ? una : tante}`;
const stagioni = (n) => (n ? quante(n, 'stagione', 'stagioni') : '');
const episodi = (n) => quante(n, 'episodio', 'episodi');

export async function mostraElenco() {
  await carica();
  intestazione('Serie TV', `${num(serie.length)} serie`);
  $('#contenuto').innerHTML = `
    <section aria-label="Elenco serie TV">
      <div class="cerca" role="search">${icona('search')}
        <input id="cerca" type="search" autocomplete="off" spellcheck="false" placeholder="Cerca una serie o un attore…" aria-label="Cerca serie TV" value="${esc(testo)}">
        <kbd>Ctrl + F</kbd></div>
      <div class="barra-ord senza-filtri"><div class="risultati" id="risultati" aria-live="polite"></div>
        <button class="btn" id="nuovaSerie">${icona('plus')}Aggiungi una serie</button></div>
      <div class="griglia" id="griglia-serie"></div>
    </section>`;
  const cerca = $('#cerca');
  cerca.addEventListener('input', () => { testo = cerca.value; disegna(); });
  cerca.addEventListener('keydown', (e) => { if (e.key === 'Escape' && cerca.value) { e.stopPropagation(); cerca.value = testo = ''; disegna(); } });
  $('#nuovaSerie').addEventListener('click', () => vaiA('aggiungi', { tipo: 'serie' }));
  disegna();
  window.scrollTo(0, 0);
}

function disegna() {
  const parole = normale(testo.trim()).split(/\s+/);
  const l = serie.filter((s) => parole.every((p) => s._cerca.includes(p)));
  $('#risultati').textContent = `${num(l.length)} serie`;
  $('#griglia-serie').innerHTML = l.map((s) => carta('serie', s, 300, stagioni(s.stagioni) || null)).join('') ||
    `<div class="nessuno">${testo.trim() ? `Nessuna serie corrisponde a «${esc(testo.trim())}».` : 'Non c\'è ancora nessuna serie TV.'}</div>`;
}

export async function apriScheda(id) {
  const s = await chiama('scheda_serie', id);
  if (!s) { vaiA('serie'); return ''; }
  intestazione('Scheda serie TV');
  const totale = s.stagioni.reduce((n, x) => n + x.episodi.length, 0);
  const elenco = s.stagioni.map((x, i) => `
    <details class="stagione" ${s.stagioni.length === 1 && !i ? 'open' : ''}>
      <summary>${icona('chevron')}<strong>${esc(x.titolo || `Stagione ${x.numero ?? i + 1}`)}</strong>
        <span>${[x.anno, episodi(x.episodi.length)].filter(Boolean).join(' · ')}</span></summary>
      ${x.episodi.length ? `<ol class="episodi">${x.episodi.map((e) => `<li><span class="numero">${e.numero ?? '–'}</span>
        <div><strong>${esc(e.titolo || 'Senza titolo')}</strong>${e.durata_min ? ` <span class="durata">${e.durata_min} minuti</span>` : ''}
        ${e.trama ? `<p>${esc(e.trama)}</p>` : ''}</div></li>`).join('')}</ol>` : '<p class="vuoto">Nessun episodio registrato.</p>'}
    </details>`).join('');
  disegnaScheda('serie', s, {
    info: [s.anno && `<strong>${s.anno}</strong>`, s.genere && esc(s.genere), stagioni(s.stagioni.length), totale && episodi(totale), s.nazione && esc(s.nazione)],
    pannelli: [{ id: 'stagioni', titolo: 'Stagioni ed episodi', n: s.stagioni.length, html: elenco || '<p class="vuoto">Nessuna stagione registrata.</p>' }],
    altro: riga('Produzione', s.produzione),
  });
  return s.titolo;
}
