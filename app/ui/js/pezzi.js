// Pezzi comuni alle schede di film e serie TV. I clic su data-apri e data-indietro sono gestiti in app.js.
import { $, $$, esc, icona, normale, img, vaiA, stato } from './comune.js';
import { stampaScheda } from './stampa.js';
import { completaConTmdb } from './completa.js';
import { riquadroVoto, attivaVoto } from './voto.js';

export const pulsanteIndietro = () =>
  `<button class="indietro" id="indietro" data-indietro>${icona('back')}${esc(stato.ritorno)}<kbd>Esc</kbd></button>`;

/** Attributi che trasformano un pulsante in un collegamento alla scheda di una persona. */
const versoPersona = (p) => `data-apri="attori" data-id="${esc(p.persona_id ?? p.id ?? '')}" data-nome="${esc(p.nome)}"`;

export const riga = (etichetta, valore) => (valore == null || valore === '' ? '' : `<dt>${etichetta}</dt><dd>${esc(valore)}</dd>`);
const qualita = (etichetta, v) => (v == null ? '' :
  `<dt>${etichetta}</dt><dd><span class="barra"><i style="width:${Math.max(0, Math.min(10, v)) * 10}%"></i></span>${v} / 10</dd>`);

const dove = (sup) => (sup.length
  ? sup.map((d) => `
      <div class="dove">
        <div class="pin">${icona('pin')}</div>
        <div><div class="etichetta">Dove si trova</div><div class="valore">${d.posizione ? `Posizione ${esc(d.posizione)}` : 'Posizione non indicata'}</div></div>
        <div class="dettagli"><strong>${esc(d.tipo ?? '')}</strong>${d.numero_dischi ? `${d.numero_dischi} ${d.numero_dischi == 1 ? 'disco' : 'dischi'}` : ''}</div>
      </div>`).join('')
  : `<div class="dove assente"><div class="pin">${icona('disc')}</div>
       <div><div class="etichetta">Dove si trova</div><div class="valore">Nessun disco registrato</div></div></div>`);

const cast = (persone) => (persone.length ? `<p class="cast-nota">Fai clic su una persona per vedere la sua scheda e gli altri suoi film.</p>
  <div class="cast">${persone.map((c) => `
    <button class="persona" ${versoPersona(c)} aria-label="${esc(c.nome)}${c.personaggio ? ', ' + esc(c.personaggio) : ''}: apri la scheda">
      ${c.foto ? `<img class="foto" src="${img(c.foto, 200)}" alt="" loading="lazy">` : `<span class="foto">${icona('user')}</span>`}
      <span class="nome">${esc(c.nome)}</span><span class="ruolo">${esc(c.personaggio || c.ruolo || '')}</span>
    </button>`).join('')}</div>` : '<p class="vuoto">Nessun attore registrato.</p>');

const dischi = (sup) => (sup.length ? sup.map((d) => `
  <div class="disco">
    ${d.copertina ? `<img src="${img(d.copertina, 600)}" alt="Foto della copertina del ${esc(d.tipo ?? 'disco')}" loading="lazy">` : ''}
    <dl class="dl">
      ${riga('Tipo', d.tipo)}${riga('Dischi', d.numero_dischi)}
      ${d.posizione ? `<dt>Posizione</dt><dd style="color:var(--accent)">${esc(d.posizione)}</dd>` : ''}
      ${riga('Audio', d.audio)}${riga('Sottotitoli', d.sottotitoli)}${riga('Qualità', d.qualita)}
      ${qualita('Qualità audio', d.qualita_audio)}${qualita('Qualità video', d.qualita_video)}
      ${riga('Codice a barre', d.codice_a_barre)}
    </dl>
  </div>`).join('') : '<p class="vuoto">Nessun disco registrato.</p>');

/** Copertina con titolo, anno, genere e posizione; `sotto` sostituisce anno e genere. */
export const carta = (tipo, t, w = 300, sotto = null) => `
  <button class="card" data-apri="${tipo}" data-id="${esc(t.id)}" aria-label="${esc([t.titolo, t.anno, sotto, t.posizione && 'posizione ' + t.posizione].filter(Boolean).join(', '))}">
    <div class="poster">${t.locandina ? `<img src="${img(t.locandina, w)}" alt="" loading="lazy" decoding="async">` : `<span class="senza">${icona(tipo === 'serie' ? 'tv' : 'film')}</span>`}</div>
    <div class="titolo">${esc(t.titolo)}</div>
    <div class="meta">${[t.anno, sotto ?? t.genere].filter(Boolean).map(esc).join(' · ')}</div>
    ${t.posizione ? `<span class="pos">${icona('pin')}${esc(t.posizione)}<span class="tipo">${esc(t.tipo ?? '')}</span></span>` : ''}
  </button>`;

/** Linguette: [{ id, titolo, n, html }]. La prima è aperta. */
export function linguette(elenco, nome) {
  return `<div class="tabs" role="tablist" aria-label="${esc(nome)}">
    ${elenco.map((t, i) => `<button class="tab" role="tab" aria-selected="${!i}" aria-controls="p-${t.id}" id="t-${t.id}" ${i ? 'tabindex="-1"' : ''}>${t.titolo}${t.n != null ? ` <span class="n">(${t.n})</span>` : ''}</button>`).join('')}
    </div>
    ${elenco.map((t, i) => `<div class="pannello" role="tabpanel" id="p-${t.id}" aria-labelledby="t-${t.id}" ${i ? 'hidden' : ''}>${t.html}</div>`).join('')}`;
}

export function attivaLinguette() {
  const barra = $('#contenuto .tabs'), tabs = $$('.tab', barra);
  const scegli = (t) => tabs.forEach((x) => {
    const on = x === t;
    x.setAttribute('aria-selected', on); x.tabIndex = on ? 0 : -1;
    $('#' + x.getAttribute('aria-controls')).hidden = !on;
    if (on) x.focus();
  });
  barra.addEventListener('click', (e) => { const t = e.target.closest('.tab'); if (t) scegli(t); });
  barra.addEventListener('keydown', (e) => {
    const i = tabs.indexOf(document.activeElement);
    if (i < 0 || !['ArrowLeft', 'ArrowRight'].includes(e.key)) return;
    scegli(tabs[(i + (e.key === 'ArrowRight' ? 1 : tabs.length - 1)) % tabs.length]);
  });
}

/** Scheda di un film o di una serie. `info`: voci sotto il titolo; `pannelli`: linguette in più dopo la trama. */
export function disegnaScheda(tipo, s, { info, pannelli = [], altro }) {
  const originale = s.titolo_originale && normale(s.titolo_originale) !== normale(s.titolo) ? s.titolo_originale : '';
  const vuota = tipo === 'serie' && !s.trama && !s.stagioni.length;
  $('#contenuto').innerHTML = `
    <section aria-label="Scheda di ${esc(s.titolo)}">
    ${pulsanteIndietro()}
    <div class="hero">
      ${s.locandina ? `<div class="sfondo" style="background-image:url('${img(s.locandina, 200)}')"></div>` : ''}
      <div class="hero-in">
        ${s.locandina ? `<img class="locandina" src="${img(s.locandina, 400)}" alt="Locandina di ${esc(s.titolo)}">`
                      : `<div class="locandina vuota" role="img" aria-label="Nessuna locandina">${icona(tipo === 'serie' ? 'tv' : 'film')}</div>`}
        <div>
          <h2>${esc(s.titolo)}</h2>
          <div class="originale">${esc(originale)}</div>
          <div class="info-riga">${info.filter(Boolean).map((x) => `<span>${x}</span>`).join('')}</div>
          ${riquadroVoto(s)}
          ${s.regia.length ? `<div class="regia"><span>Regia di</span> ${s.regia.map((r) => `<button class="link" ${versoPersona(r)}>${esc(r.nome)}</button>`).join(', ')}</div>` : ''}
          ${dove(s.supporti)}
          <div class="azioni"><button class="btn" id="modifica">${icona('pencil')}Modifica</button>
            <button class="btn" id="completa">${icona('search')}Completa con TMDb</button>
            <button class="btn" id="stampaScheda">${icona('printer')}Stampa</button></div>
          ${vuota ? '<p class="vuoto">Questa scheda è quasi vuota: premi «Completa con TMDb» per trama, stagioni e attori.</p>' : ''}
        </div>
      </div>
    </div>
    ${linguette([
      { id: 'trama', titolo: 'Trama', html: `<p class="trama">${s.trama ? esc(s.trama) : '<span class="vuoto">Nessuna trama.</span>'}</p>` },
      ...pannelli,
      { id: 'cast', titolo: 'Cast', n: s.cast.length, html: cast(s.cast) },
      { id: 'disco', titolo: s.supporti.length > 1 ? 'Dischi' : 'Disco', html: dischi(s.supporti) },
      { id: 'altro', titolo: 'Note e altro', html: `<dl class="dl"><dt>Note</dt><dd>${s.note ? esc(s.note) : '<span class="vuoto">Nessuna nota</span>'}</dd>${altro}
        ${riga('Aggiunto il', s.creato_il && new Date(s.creato_il).toLocaleDateString('it-IT', { day: 'numeric', month: 'long', year: 'numeric' }))}</dl>` },
    ], 'Dettagli')}
    </section>`;
  window.scrollTo(0, 0);
  attivaLinguette();
  $('#indietro').focus();
  attivaVoto(tipo, s);
  $('#completa').addEventListener('click', () => completaConTmdb(tipo, s));
  $('#stampaScheda').addEventListener('click', () => stampaScheda(tipo, s));
  $('#modifica').addEventListener('click', () => vaiA('modifica', { id: s.id, tipo }));
}
