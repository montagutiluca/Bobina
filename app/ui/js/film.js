// Pagina Film: griglia con ricerca, filtri e ordinamento, più la scheda del singolo film.
import { chiama } from './ponte.js';
import { $, $$, esc, num, icona, normale, intestazione, stato, vaiA } from './comune.js';
import { carta, disegnaScheda, riga } from './pezzi.js';

const LARGHEZZA = { grandi: 300, piccole: 200, elenco: 120 };
const ORDINI = [
  ['titolo', 'Titolo'], ['anno', 'Anno'], ['posizione', 'Posizione'],
  ['recenti', 'Aggiunti di recente'], ['voto', 'Voto'],
];
const GENERI_VISIBILI = 8;

let film = null;              // elenco completo, caricato una volta
let filtro = { testo: '', genere: '', tipo: '' };
let altriGeneri = false;
let opzioni = { ordine: 'titolo', copertine: 'grandi', salva: () => {} };

/* ---------- Dati ---------- */
const coll = new Intl.Collator('it', { numeric: true, sensitivity: 'base' });

export const elencoFilm = () => film ?? [];
/** Da chiamare dopo una modifica: l'elenco verrà riletto. */
export const invalida = () => { film = null; };

export async function carica() {
  if (film) return;
  film = (await chiama('elenco_film')).map((f) => ({
    ...f,
    _cerca: normale([f.titolo, f.titolo_originale, f.persone].join('|')),
    _generi: f.genere ? f.genere.split(', ') : [],
  }));
}

/** Generi presenti nella collezione, dal più usato, con il numero di film. */
function generiPrincipali() {
  const conta = new Map();
  for (const f of film) for (const g of f._generi) conta.set(g, (conta.get(g) ?? 0) + 1);
  return [...conta].map(([nome, n]) => ({ nome, n })).sort((a, b) => b.n - a.n || coll.compare(a.nome, b.nome));
}

function filtrati() {
  const q = normale(filtro.testo.trim());
  const soloNumero = /^\d+$/.test(q);
  let l = film.filter((f) =>
    (!filtro.genere || f._generi.includes(filtro.genere)) &&
    (!filtro.tipo || f.tipo === filtro.tipo) &&
    (!q || (soloNumero ? Number(f.posizione) === Number(q) || String(f.anno) === q || f._cerca.includes(q)
                       : q.split(/\s+/).every((p) => f._cerca.includes(p)))));
  const perTitolo = (a, b) => coll.compare(a.titolo, b.titolo);
  const ultimi = (campo) => (a, b) => ((b[campo] ?? -1) - (a[campo] ?? -1)) || perTitolo(a, b);
  const ord = {
    titolo: perTitolo,
    anno: ultimi('anno'),
    voto: ultimi('voto'),
    posizione: (a, b) => (a.posizione == null) - (b.posizione == null) || coll.compare(a.posizione ?? '', b.posizione ?? '') || perTitolo(a, b),
    recenti: (a, b) => (b.creato_il ?? '').localeCompare(a.creato_il ?? ''),
  }[opzioni.ordine];
  return l.sort(ord);
}

/* ---------- Elenco ---------- */
export async function mostraElenco(opz) {
  opzioni = { ...opzioni, ...opz };
  await carica();
  const c = $('#contenuto');
  const tipi = Object.entries(stato.info.supporti_per_tipo).map(([t, n]) => `${num(n)} ${t}`).join(' · ');
  intestazione('Film', [`${num(film.length)} film`, tipi].filter(Boolean).join(' · '));
  c.innerHTML = `
    <section aria-label="Elenco film">
      <div class="cerca" role="search">
        ${icona('search')}
        <input id="cerca" type="search" autocomplete="off" spellcheck="false"
               placeholder="Cerca un film, un attore, un regista o una posizione…" aria-label="Cerca film">
        <button class="azzera" id="azzera" hidden>${icona('x')}Cancella</button>
        <kbd>Ctrl + F</kbd>
      </div>
      <div class="filtri" id="filtri" role="group" aria-label="Genere"></div>
      <div class="barra-ord">
        <div class="risultati" id="risultati" aria-live="polite"></div>
        <span class="gruppo"><span id="lblSup" class="lbl">Supporto</span>
          <div class="seg" role="group" aria-labelledby="lblSup" id="supporto">
            <button data-tipo="">Tutti</button>
            ${Object.keys(stato.info.supporti_per_tipo).map((t) => `<button data-tipo="${esc(t)}">${esc(t)}</button>`).join('')}
          </div></span>
        <span class="gruppo"><label for="ordine" class="lbl">Ordina per</label>
          <select id="ordine" class="select">${ORDINI.map(([v, t]) => `<option value="${v}">${t}</option>`).join('')}</select></span>
        <span class="gruppo"><span id="lblVista" class="lbl">Copertine</span>
          <div class="seg" role="group" aria-labelledby="lblVista" data-pref="copertine">
            <button data-valore="grandi" class="con-testo">${icona('grid')}Grandi</button>
            <button data-valore="piccole" class="con-testo">${icona('grid-small')}Piccole</button>
            <button data-valore="elenco" class="con-testo">${icona('list')}Elenco</button>
          </div></span>
      </div>
      <div class="griglia" id="griglia"></div>
    </section>`;

  const cerca = $('#cerca');
  cerca.value = filtro.testo;
  cerca.addEventListener('input', () => { filtro.testo = cerca.value; disegna(); });
  cerca.addEventListener('keydown', (e) => { if (e.key === 'Escape' && cerca.value) { e.stopPropagation(); azzeraRicerca(); } });
  $('#azzera').addEventListener('click', () => { azzeraRicerca(); cerca.focus(); });
  $('#supporto').addEventListener('click', (e) => {
    const b = e.target.closest('button'); if (!b) return;
    filtro.tipo = b.dataset.tipo; disegna();
  });
  $('#ordine').value = opzioni.ordine;
  $('#ordine').addEventListener('change', (e) => { opzioni.ordine = e.target.value; opzioni.salva('ordine', opzioni.ordine); disegna(); });
  $('#filtri').addEventListener('click', (e) => {
    const b = e.target.closest('.chip'); if (!b) return;
    if (b.classList.contains('altri')) { altriGeneri = !altriGeneri; disegnaGeneri(); return; }
    filtro.genere = b.dataset.g; disegna();
  });
  $('#griglia').addEventListener('click', (e) => {
    if (e.target.closest('#mostraTutti')) { filtro = { testo: '', genere: '', tipo: '' }; cerca.value = ''; disegna(); }
  });
  disegna();
  window.scrollTo(0, 0);
}

function azzeraRicerca() { filtro.testo = ''; $('#cerca').value = ''; disegna(); }

function disegnaGeneri() {
  const generi = generiPrincipali();
  const visibili = altriGeneri ? generi : generi.slice(0, GENERI_VISIBILI);
  // il genere scelto resta visibile anche se è fra gli "altri"
  if (filtro.genere && !visibili.some((g) => g.nome === filtro.genere)) visibili.push(generi.find((g) => g.nome === filtro.genere) ?? { nome: filtro.genere, n: 0 });
  $('#filtri').innerHTML =
    `<button class="chip" data-g="" aria-pressed="${!filtro.genere}">Tutti i generi</button>` +
    visibili.map((g) => `<button class="chip" data-g="${esc(g.nome)}" aria-pressed="${filtro.genere === g.nome}">${esc(g.nome)}<span class="n">${g.n}</span></button>`).join('') +
    (generi.length > GENERI_VISIBILI ? `<button class="chip altri" aria-expanded="${altriGeneri}">${altriGeneri ? 'Meno generi' : `Altri generi (${generi.length - GENERI_VISIBILI})`}</button>` : '');
}

function disegna() {
  disegnaGeneri();
  $$('#supporto button').forEach((b) => b.setAttribute('aria-pressed', b.dataset.tipo === filtro.tipo));
  $$('.seg[data-pref="copertine"] button').forEach((b) => b.setAttribute('aria-pressed', b.dataset.valore === document.documentElement.dataset.copertine));
  $('#azzera').hidden = !filtro.testo;
  const l = filtrati();
  const w = LARGHEZZA[document.documentElement.dataset.copertine] ?? 300;
  $('#risultati').textContent = l.length === 1 ? '1 film' : `${num(l.length)} film`;
  if (!film.length) {
    $('#griglia').innerHTML = `<div class="nessuno">La collezione è vuota.<br>
        <button class="btn primario" data-apri="aggiungi">${icona('plus')}Aggiungi il primo film</button></div>`;
    return;
  }
  if (!l.length) {
    $('#griglia').innerHTML = `
      <div class="nessuno">Nessun film corrisponde${filtro.testo ? ` a «${esc(filtro.testo.trim())}»` : ''}.<br>
        <button class="btn" id="mostraTutti">${icona('film')}Mostra tutti i film</button></div>`;
    return;
  }
  $('#griglia').innerHTML = l.map((f) => carta('film', f, w)).join('');
}

/** Chiamata quando cambia la dimensione delle copertine. */
export function aggiornaCopertine() { if ($('#griglia') && film) disegna(); }

/* ---------- Scheda ---------- */
export async function apriScheda(id) {
  const s = await chiama('scheda_film', id);
  if (!s) { vaiA('film'); return ''; }
  intestazione('Scheda film');
  disegnaScheda('film', s, {
    info: [s.anno && `<strong>${s.anno}</strong>`, s.genere && esc(s.genere), s.durata_min && `${s.durata_min} minuti`, s.nazione && esc(s.nazione)],
    altro: `${riga('Secondo titolo', s.secondo_titolo)}${riga('Uscita', s.data_uscita)}
      ${riga('Produzione', s.produzione)}${riga('Distribuzione', s.distribuzione)}
      ${[1, 2, 3, 4].map((i) => riga(s[`campo${i}_nome`], s[`campo${i}_valore`])).join('')}`,
  });
  return s.titolo;
}
