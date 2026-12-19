// Stampa (elenchi e singola scheda) ed esportazione in Excel.
// Quello che va sulla carta si scrive in #stampa, visibile solo in stampa.
import { chiama } from './ponte.js';
import { $, $$, esc, num, icona, img, intestazione, messaggio, stato } from './comune.js';

const coll = new Intl.Collator('it', { sensitivity: 'base', numeric: true });
const ANTEPRIMA = 14;   // righe mostrate nella pagina
const BLOCCO = 50;      // posizioni per gruppo nell'elenco per scaffale

let titoli = null;
let scelte = { ordine: 'titolo', cosa: 'tutto', genere: '', supporto: '', grande: false };

const oggi = () => new Date().toLocaleDateString('it-IT', { day: 'numeric', month: 'long', year: 'numeric' });
const eNumero = (p) => /^\d+$/.test((p ?? '').trim());

/** Scrive la pagina da stampare, aspetta immagini e caratteri, poi apre la finestra di stampa di Windows. */
async function stampa(html, nome) {
  const foglio = $('#stampa'), titolo = document.title;
  foglio.innerHTML = html;
  await Promise.all([document.fonts.ready, ...$$('img', foglio).map((i) => i.decode().catch(() => i.remove()))]);
  document.title = nome;    // diventa il nome proposto per il PDF
  window.addEventListener('afterprint', () => { document.title = titolo; foglio.innerHTML = ''; }, { once: true });
  window.print();
}

/* ---------- Elenchi ---------- */
function righe() {
  const l = titoli.filter((t) => (scelte.cosa === 'tutto' || t.cosa === scelte.cosa)
    && (!scelte.genere || (t.genere ?? '').split(', ').includes(scelte.genere))
    && (!scelte.supporto || t.dischi.some((d) => d.tipo === scelte.supporto)));
  const dischi = (t) => t.dischi.filter((d) => !scelte.supporto || d.tipo === scelte.supporto);
  const unici = (x) => [...new Set(x.filter(Boolean))].join(', ');
  if (scelte.ordine === 'titolo') {
    return l.map((t) => ({ ...t, posizione: unici(dischi(t).map((d) => d.posizione)), tipo: unici(dischi(t).map((d) => d.tipo)) }))
      .sort((a, b) => coll.compare(a.titolo, b.titolo));
  }
  // per scaffale: una riga per disco; chi non ha posizione va in fondo
  const gruppo = (p) => (eNumero(p) ? 0 : p ? 1 : 2);
  return l.flatMap((t) => (dischi(t).length ? dischi(t) : [{}]).map((d) => ({ ...t, posizione: d.posizione ?? '', tipo: d.tipo ?? '' })))
    .sort((a, b) => gruppo(a.posizione) - gruppo(b.posizione) || coll.compare(a.posizione, b.posizione) || coll.compare(a.titolo, b.titolo));
}

const nomeGruppo = (p) => {
  if (!p) return 'Senza posizione';
  if (!eNumero(p)) return 'Altre posizioni';
  const n = Math.floor((Math.max(1, Number(p)) - 1) / BLOCCO) * BLOCCO;
  return `Posizioni da ${n + 1} a ${n + BLOCCO}`;
};

function tabella(l) {
  const scaffale = scelte.ordine === 'posizione';
  const testa = scaffale ? ['Posizione', 'Titolo', 'Anno', 'Disco'] : ['Titolo', 'Anno', 'Genere', 'Regia', 'Disco', 'Posizione'];
  const riga = (t) => (scaffale
    ? `<td class="p">${esc(t.posizione || '–')}</td><td class="t">${esc(t.titolo)}</td><td>${t.anno ?? ''}</td><td>${esc(t.tipo)}</td>`
    : `<td class="t">${esc(t.titolo)}</td><td>${t.anno ?? ''}</td><td>${esc(t.genere ?? '')}</td><td>${esc(t.regia)}</td><td>${esc(t.tipo)}</td><td class="p">${esc(t.posizione || '–')}</td>`);
  const raggruppa = scaffale && !scelte.genere;   // con un genere solo i gruppi sarebbero quasi vuoti
  const corpi = new Map();
  l.forEach((t) => { const g = raggruppa ? nomeGruppo(t.posizione) : ''; corpi.set(g, [...(corpi.get(g) ?? []), riga(t)]); });
  return `<table><thead><tr>${testa.map((x) => `<th scope="col">${x}</th>`).join('')}</tr></thead>
    ${[...corpi].map(([g, r]) => `<tbody>${g ? `<tr class="gruppo"><th colspan="${testa.length}" scope="rowgroup">${g}</th></tr>` : ''}${r.map((x) => `<tr>${x}</tr>`).join('')}</tbody>`).join('')}</table>`;
}

const titoloElenco = () => `${{ tutto: 'Film e serie TV', film: 'Film', serie: 'Serie TV' }[scelte.cosa]}${scelte.genere ? `: ${scelte.genere}` : ''}`;
const quanti = (l) => {
  const n = new Set(l.map((t) => t.id)).size;
  return `${num(n)} ${n === 1 ? 'titolo' : 'titoli'}${scelte.supporto ? ` in ${scelte.supporto}` : ''}`;
};
const foglioElenco = (l, limite = l.length) => `<div class="foglio ${scelte.grande ? 'grande' : ''}">
  <header><h1>${esc(titoloElenco())}</h1><p>${quanti(l)}, ${scelte.ordine === 'titolo' ? 'in ordine alfabetico' : 'in ordine di scaffale'} · ${oggi()}</p></header>
  ${tabella(l.slice(0, limite))}</div>`;

const segmenti = (nome, etichetta, voci) => `<div class="campo"><span class="etichetta" id="l-${nome}">${etichetta}</span>
  <div class="seg" role="group" aria-labelledby="l-${nome}" data-scelta="${nome}">${voci.map(([v, t]) => `<button data-v="${v}">${t}</button>`).join('')}</div></div>`;

export async function mostra() {
  intestazione('Stampa ed esporta');
  titoli = await chiama('dati_stampa');
  const supporti = [...new Set(titoli.flatMap((t) => t.dischi.map((d) => d.tipo)).filter(Boolean))].sort();
  const generi = [...new Set(titoli.flatMap((t) => (t.genere ?? '').split(', ')).filter(Boolean))].sort(coll.compare);
  if (!generi.includes(scelte.genere)) scelte.genere = '';
  if (!supporti.includes(scelte.supporto)) scelte.supporto = '';
  $('#contenuto').innerHTML = `
    <section class="blocco"><h2>Stampa un elenco</h2>
      <div class="scelte-stampa">
        ${segmenti('ordine', 'In che ordine', [['titolo', 'Alfabetico'], ['posizione', 'Per scaffale']])}
        ${segmenti('cosa', 'Che cosa', [['tutto', 'Tutto'], ['film', 'Film'], ['serie', 'Serie TV']])}
        ${segmenti('supporto', 'Disco', [['', 'Tutti'], ...supporti.map((s) => [esc(s), esc(s)])])}
        ${segmenti('grande', 'Caratteri sulla carta', [['', 'Normali'], ['1', 'Grandi']])}
        <div class="campo"><label for="genereStampa">Genere</label><select class="select" id="genereStampa"><option value="">Tutti i generi</option>
          ${generi.map((g) => `<option>${esc(g)}</option>`).join('')}</select></div>
      </div>
      <div class="azioni"><button class="btn primario" id="stampaElenco">${icona('printer')}Stampa</button>
        <span id="quantiStampa" aria-live="polite"></span></div>
      <p class="vuoto">Per avere un PDF, nella finestra di stampa scegli la stampante «Microsoft Print to PDF» o «Salva come PDF».</p>
      <h3 class="sezione">Anteprima</h3><div class="anteprima-stampa" id="anteprima"></div>
    </section>
    <section class="blocco"><h2>Esporta in Excel</h2>
      <p>Crea un file di Excel con tutta la collezione: film, serie TV, episodi ed elenco per scaffale. Le immagini non sono comprese.</p>
      <div class="azioni"><button class="btn primario" id="esporta">${icona('check')}Crea il file di Excel</button></div>
      <div id="esitoExcel" aria-live="polite"></div>
    </section>
    <section class="blocco"><h2>Stampa una scheda</h2>
      <p>Apri un film o una serie TV e premi «Stampa» nella sua scheda.</p></section>`;
  window.scrollTo(0, 0);
  $('#genereStampa').value = scelte.genere;
  $('#genereStampa').addEventListener('change', (e) => { scelte.genere = e.target.value; disegna(); });
  $('.scelte-stampa').addEventListener('click', (e) => {
    const b = e.target.closest('[data-v]');
    if (!b) return;
    const k = b.parentElement.dataset.scelta;
    scelte[k] = k === 'grande' ? !!b.dataset.v : b.dataset.v;
    disegna();
  });
  $('#stampaElenco').addEventListener('click', () => stampa(foglioElenco(righe()), `Bobina - ${titoloElenco().replace(':', ' -')}`));
  $('#esporta').addEventListener('click', esporta);
  disegna();
}

function disegna() {
  $$('[data-scelta]').forEach((s) => $$('button', s).forEach((b) => {
    const v = scelte[s.dataset.scelta];
    b.setAttribute('aria-pressed', b.dataset.v === (v === true ? '1' : v || ''));
  }));
  const l = righe();
  $('#stampaElenco').disabled = !l.length;
  $('#quantiStampa').textContent = quanti(l);
  $('#anteprima').innerHTML = l.length
    ? `${foglioElenco(l, ANTEPRIMA)}${l.length > ANTEPRIMA ? `<p class="continua">… e altre ${num(l.length - ANTEPRIMA)} righe</p>` : ''}`
    : '<p class="vuoto">Nessun titolo corrisponde a queste scelte.</p>';
}

async function esporta(e) {
  const b = e.currentTarget, esito = $('#esitoExcel');
  b.disabled = true;
  esito.innerHTML = '';
  const r = await chiama('esporta_excel').catch(() => ({ ok: false, errore: 'Non sono riuscito a creare il file. Riprova.' }));
  b.disabled = false;
  if (!esito.isConnected || r.annullato) return;
  if (!r.ok) { esito.innerHTML = `<p class="errore">${esc(r.errore)}</p>`; return; }
  esito.innerHTML = `<p class="esito-ok">${icona('check')}File creato: <code>${esc(r.percorso)}</code></p>
    <button class="btn" id="apriExcel">Apri il file</button>`;
  $('#apriExcel').addEventListener('click', async () => {
    if (!await chiama('apri_esportazione')) messaggio('Non riesco ad aprire il file: forse è stato spostato, o manca Excel.', 'avviso');
  });
}

/* ---------- Scheda ---------- */
export function stampaScheda(tipo, s) {
  const dato = (n, v) => (v == null || v === '' ? '' : `<dt>${n}</dt><dd>${esc(v)}</dd>`);
  const nomi = (l) => l.map((p) => (p.personaggio ? `${p.nome} (${p.personaggio})` : p.nome)).join(', ');
  const dove = s.supporti.map((d) => `${d.posizione ? `Posizione ${d.posizione}` : 'Posizione non indicata'}${d.tipo ? ` · ${d.tipo}` : ''}${d.numero_dischi > 1 ? ` · ${d.numero_dischi} dischi` : ''}`);
  const stagioni = (s.stagioni ?? []).map((x, i) => `<section class="stagione-carta"><h3>${esc(x.titolo || `Stagione ${x.numero ?? i + 1}`)}${x.anno ? ` (${x.anno})` : ''}</h3>
    <ul>${x.episodi.map((e) => `<li>${e.numero ?? '–'}. ${esc(e.titolo || 'Senza titolo')}</li>`).join('')}</ul></section>`).join('');
  return stampa(`<div class="foglio scheda-carta">
    <header><h1>${esc(s.titolo)}</h1><p>${esc([s.titolo_originale !== s.titolo && s.titolo_originale, s.anno].filter(Boolean).join(' · '))}</p></header>
    <div class="alto">${s.locandina ? `<img src="${img(s.locandina, 400)}" alt="">` : ''}
      <div><p class="dove-carta">${dove.length ? dove.map(esc).join('<br>') : 'Nessun disco registrato'}</p>
      <dl>${dato('Genere', s.genere)}${dato('Durata', s.durata_min && `${s.durata_min} minuti`)}${dato('Nazione', s.nazione)}
        ${dato('Regia', nomi(s.regia))}${dato('Cast', nomi(s.cast))}${dato('Voto', s.voto && `${s.voto} / 10`)}${dato('Note', s.note)}</dl></div></div>
    ${s.trama ? `<h2>Trama</h2><p class="trama-carta">${esc(s.trama)}</p>` : ''}
    ${stagioni ? `<h2>Stagioni ed episodi</h2>${stagioni}` : ''}</div>`, `Bobina - ${s.titolo}`);
}
