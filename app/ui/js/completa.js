// Dati da TMDb nelle schede di film, serie e persone: confronto con quelli attuali e salvataggio diretto.
import { chiama } from './ponte.js';
import { $, $$, esc, icona, img, messaggio, stato, vaiA } from './comune.js';
import { carica as caricaFilm } from './film.js';
import { carica as caricaSerie } from './serie.js';
import { ricercaTmdb } from './tmdb.js';

export const ETICHETTE = {
  titolo: 'Titolo', titolo_originale: 'Titolo originale', anno: 'Anno', genere: 'Genere', durata_min: 'Durata in minuti',
  nazione: 'Nazione', data_uscita: 'Data di uscita', produzione: 'Produzione', distribuzione: 'Distribuzione',
  secondo_titolo: 'Secondo titolo', trama: 'Trama', note: 'Note',
};

/** `s`: la scheda come la restituisce scheda_film o scheda_serie. */
export async function completaConTmdb(tipo, s) {
  await Promise.all([caricaFilm(), caricaSerie()]);   // servono per segnalare i titoli già in collezione
  if ($('dialog[open]')) return;                      // doppio clic
  const d = finestraTmdb('Completa con TMDb');
  ricercaTmdb($('.corpo', d), { titolo: s.titolo, anno: s.anno ?? '', tipo, escluso: s.id, scegli: (t) => confronta(d, tipo, s, t) });
}

function confronta(d, tipo, s, t) {
  // Sportivo e Biografico non esistono su TMDb: se ci sono, restano
  const nostri = (s.genere ?? '').split(', ').filter((g) => stato.info.generi.some((x) => x.nome === g && !x.tmdb));
  if (t.genere && nostri.length) t = { ...t, genere: [...t.genere.split(', '), ...nostri].join(', ') };
  const testo = (v) => String(v ?? '').trim();
  const nomi = (l) => esc(l.map((p) => p.nome).join(', '));
  const riassunto = (l) => esc(l.map((x) => `${x.titolo || `Stagione ${x.numero}`} (${x.episodi.length} ${x.episodi.length === 1 ? 'episodio' : 'episodi'})`).join(', '));
  const righe = Object.keys(ETICHETTE).filter((k) => k in s && testo(t[k]) && testo(t[k]) !== testo(s[k]))
    .map((k) => ({ k, nome: ETICHETTE[k], prima: esc(s[k]), dopo: esc(t[k]), vuoto: !testo(s[k]) }));
  if (t.locandina_url) righe.push({ k: 'locandina', nome: 'Locandina', vuoto: !s.locandina,
    prima: s.locandina ? `<img src="${img(s.locandina, 200)}" alt="Locandina attuale">` : '', dopo: `<img src="${esc(t.locandina_url)}" alt="Locandina di TMDb">` });
  if (t.persone.length) righe.push({ k: 'persone', nome: 'Regia e cast', vuoto: !s.persone.length, prima: nomi(s.persone), dopo: nomi(t.persone) });
  if (t.stagioni?.length) righe.push({ k: 'stagioni', nome: 'Stagioni ed episodi', vuoto: !s.stagioni.length, prima: riassunto(s.stagioni), dopo: riassunto(t.stagioni) });

  mostraConfronto(d, righe, {
    nuovoCodice: s.tmdb_id !== t.tmdb_id,
    async salva(presi) {
      const dati = { tmdb_id: t.tmdb_id };
      for (const k of presi) dati[k === 'locandina' ? 'locandina_tmdb' : k] = k === 'locandina' ? t.locandina_tmdb : t[k];
      const r = await chiama(`salva_${tipo}`, s.id, dati);
      if (r.ok) vaiA(tipo, { id: s.id, aggiornato: true, sostituisci: true });
      return r;
    },
  });
}

/* ---------- Pezzi comuni ---------- */
export function finestraTmdb(titolo) {
  const d = document.createElement('dialog');
  d.className = 'dialogo largo';
  d.setAttribute('aria-label', titolo);
  d.innerHTML = `<div class="testa"><h2>${esc(titolo)}</h2><button class="btn" data-chiudi>${icona('x')}Chiudi</button></div><div class="corpo"></div>`;
  document.body.append(d);
  d.addEventListener('close', () => d.remove());
  d.addEventListener('cancel', (e) => { if (d.dataset.salvo) e.preventDefault(); });
  $('[data-chiudi]', d).addEventListener('click', () => d.close());
  d.showModal();
  return d;
}

/**
 * Tabella "Adesso / Da TMDb". righe: [{ k, nome, prima, dopo, vuoto }], con prima e dopo già in HTML.
 * salva(presi) riceve le voci spuntate e restituisce { ok, avviso, errori }; nuovoCodice: c'è da salvare anche senza spunte.
 */
export function mostraConfronto(d, righe, { nuovoCodice, salva }) {
  $('.corpo', d).innerHTML = `
    ${righe.length ? `<p>Sono già spuntati solo i dati che nella tua scheda mancano. <strong>Quello che hai scritto tu resta</strong>, a meno che tu non lo spunti.</p>
    <table class="confronto"><thead><tr><th scope="col">Prendi</th><th scope="col">Adesso</th><th scope="col">Da TMDb</th></tr></thead><tbody>
      ${righe.map((r) => `<tr><th scope="row"><label><input type="checkbox" value="${r.k}" ${r.vuoto ? 'checked' : ''}>${r.nome}</label></th>
        <td>${r.prima || '<span class="vuoto">(vuoto)</span>'}</td><td>${r.dopo}</td></tr>`).join('')}</tbody></table>` : '<p>La scheda è già aggiornata: TMDb non ha dati diversi dai tuoi.</p>'}
    <div class="errore" role="alert" data-errore></div>
    <div class="azioni">${righe.length ? `<button class="btn" data-no>Annulla</button><button class="btn primario" data-si>${icona('check')}Salva nella scheda</button>`
      : `<button class="btn primario" data-si>${icona('check')}Va bene</button>`}</div>`;
  $('[data-no]', d)?.addEventListener('click', () => d.close());
  $('[data-si]', d).addEventListener('click', async () => {
    const presi = $$('input:checked', d).map((x) => x.value);
    if (!presi.length && !nuovoCodice) return d.close();   // niente da salvare
    const pulsanti = $$('button, input', d);
    d.dataset.salvo = '1';
    pulsanti.forEach((b) => { b.disabled = true; });
    const r = await salva(presi).catch(() => ({ ok: false, errori: { '': 'Il salvataggio non è riuscito. Riprova.' } }));
    delete d.dataset.salvo;
    pulsanti.forEach((b) => { b.disabled = false; });
    if (!r.ok) { $('[data-errore]', d).textContent = Object.values(r.errori).join(' '); return; }
    d.close();
    if (righe.length || r.avviso) messaggio(r.avviso ?? 'Scheda aggiornata', r.avviso ? 'avviso' : 'ok');
  });
  d.scrollTop = 0;
  $('[data-si]', d).focus({ preventScroll: true });
}
