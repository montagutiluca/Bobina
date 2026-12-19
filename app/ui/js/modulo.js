// Modulo per modificare un film o una serie TV, o aggiungerne (in 3 passi).
import { chiama } from './ponte.js';
import { $, $$, esc, icona, img, intestazione, messaggio, conferma, vaiA, stato } from './comune.js';
import { elencoFilm, carica as caricaFilm } from './film.js';
import { elencoSerie, carica as caricaSerie } from './serie.js';
import { ricercaTmdb, giaPresente } from './tmdb.js';
import { ETICHETTE } from './completa.js';

const TIPI = ['DVD', 'CD', 'Blu-ray', 'File'];
const RUOLI = ['Attore', 'Attrice', 'Regia'];

const carica = () => Promise.all([caricaFilm(), caricaSerie()]);
const TESTI = {
  film: { modifica: 'Modifica film', aggiungi: 'Aggiungi un film', cerca: 'Cerca il film', gia: 'Questo film ce l\'hai già', elimina: 'Elimina questo film',
    eliminaSi: 'Elimina il film', eliminato: 'Film eliminato', aggiunto: 'Film aggiunto alla collezione',
    avviso: 'Il film e i suoi dischi spariranno dalla collezione.' },
  serie: { modifica: 'Modifica serie TV', aggiungi: 'Aggiungi una serie TV', cerca: 'Cerca la serie', gia: 'Questa serie ce l\'hai già', elimina: 'Elimina questa serie',
    eliminaSi: 'Elimina la serie', eliminato: 'Serie eliminata', aggiunto: 'Serie aggiunta alla collezione',
    avviso: 'La serie, le stagioni e i suoi dischi spariranno dalla collezione.' },
};
const t_ = () => TESTI[m.tipo];
const eSerie = () => m.tipo === 'serie';

// Modulo aperto: { tipo ('film' o 'serie'), id, film (i dati del titolo), stagioni (solo serie), supporti, persone, immagini, passo (solo per i film nuovi), ... }
let m = null;

export const aperto = () => !!m;
const impronta = () => JSON.stringify([leggiCampi(), leggiSupporti(), leggiPersone(), leggiStagioni(), [...m.immagini.keys()]]);

/** Chiede conferma se ci sono modifiche non salvate. Da chiamare prima di cambiare pagina. */
export async function puoUscire() {
  if (!m) return true;
  if (m.salvataggio) return false;
  if (m.modulo && (m.sempreSporco || impronta() !== m.iniziale) && !await conferma({
    titolo: 'Uscire senza salvare?', testo: 'Quello che hai scritto andrà perso.',
    si: 'Esci senza salvare', no: 'Continua a modificare', pericolo: true })) return false;
  m = null;
  return true;
}

/* ---------- Pezzi del modulo ---------- */
function campo(nome, { area = false, classe = '', extra = '', obbligatorio = false } = {}) {
  const v = esc(m.film[nome] ?? '');
  const attr = `data-campo="${nome}" id="f-${nome}" aria-describedby="e-${nome}" ${extra}`;
  return `<div class="campo ${classe}"><label for="f-${nome}">${ETICHETTE[nome]}${obbligatorio ? ' (obbligatorio)' : ''}</label>
    ${area ? `<textarea ${attr} rows="${nome === 'trama' ? 7 : 3}">\n${v}</textarea>` : `<input ${attr} value="${v}" autocomplete="off">`}
    <div class="errore" id="e-${nome}" data-errore="${nome}"></div></div>`;
}

function opzioni(lista, scelto, vuota) {
  const tutte = scelto && !lista.includes(scelto) ? [...lista, scelto] : lista;
  return (scelto ? '' : `<option value="">${vuota}</option>`) +
    tutte.map((t) => `<option ${t === scelto ? 'selected' : ''}>${esc(t)}</option>`).join('');
}
const voti = (v) => '<option value="">Non votato</option>' +
  Array.from({ length: 10 }, (_, i) => 10 - i).map((n) => `<option ${n === Number(v) ? 'selected' : ''}>${n}</option>`).join('');

/* Generi: il valore sta in un campo nascosto ("Drammatico, Sportivo"); si accendono e spengono con i pulsanti. */
const generiScelti = () => $('#f-genere').value.split(', ').filter(Boolean);
function disegnaGeneri() {
  const scelti = generiScelti();
  // un genere fuori elenco (archivi vecchi) resta visibile, così si può togliere
  const nomi = [...stato.info.generi.map((g) => g.nome), ...scelti.filter((s) => !stato.info.generi.some((g) => g.nome === s))];
  $('#generi').innerHTML = nomi.map((g) =>
    `<button type="button" class="chip" data-fai="genere" data-g="${esc(g)}" aria-pressed="${scelti.includes(g)}">${scelti.includes(g) ? icona('check') : ''}${esc(g)}</button>`).join('');
  $('#generiScelti').textContent = !scelti.length ? 'Nessun genere scelto.'
    : scelti.length === 1 ? `Scelto: ${scelti[0]}.` : `Scelti: ${scelti.join(', ')}. Il principale è ${scelti[0]}.`;
}

/** Riquadro per scegliere, incollare o togliere un'immagine. chiave: 'locandina' oppure l'uid del disco. */
function riquadroImmagine(chiave, attuale, nome) {
  const scelta = m.immagini.get(chiave);
  const src = scelta ? scelta.vista : attuale ? img(attuale, 400) : '';
  const loc = chiave === 'locandina';
  return `<div class="immagine" data-immagine="${chiave}">
    <div class="anteprima ${loc ? '' : 'larga'}">${src ? `<img src="${esc(src)}" alt="${nome}">` : `<span class="senza">${icona('image')}Nessuna immagine</span>`}</div>
    <label class="btn">${icona('image')}${src ? 'Cambia' : 'Scegli'} ${nome.toLowerCase()}<input type="file" accept="image/*" class="visivo-nascosto"></label>
    ${src ? `<button type="button" class="btn" data-fai="togli-immagine">${icona('x')}Togli</button>` : ''}
    <small>Puoi anche copiare un'immagine e premere Ctrl + V.</small>
    <div class="errore" data-errore="${loc ? 'locandina' : `${chiave}.copertina`}"></div></div>`;
}

function disegnaSupporti() {
  const casella = (s, nome, etichetta, classe = 'stretto', numero = true) => `
    <div class="campo ${classe}"><label>${etichetta}<input data-s="${nome}" ${numero ? 'inputmode="numeric"' : ''} value="${esc(s[nome] ?? '')}" autocomplete="off"></label>
      <div class="errore" data-errore="${s.uid}.${nome}"></div></div>`;
  $('#supporti').innerHTML = m.supporti.map((s, i) => `
    <fieldset class="disco-mod" data-uid="${s.uid}"><legend>${m.supporti.length > 1 ? `Disco ${i + 1}` : 'Disco'}</legend>
      <div class="campi">
        <div class="campo stretto evidenza"><label>Posizione<input data-s="posizione" value="${esc(s.posizione ?? '')}" autocomplete="off"></label>
          <div class="nota" aria-live="polite"></div></div>
        <div class="campo stretto"><label>Tipo<select data-s="tipo">${opzioni(TIPI, s.tipo, 'Scegli…')}</select></label>
          <div class="errore" data-errore="${s.uid}.tipo"></div></div>
        ${casella(s, 'numero_dischi', 'Numero di dischi')}
        ${casella(s, 'qualita_video', 'Qualità video (0–10)')}
        ${casella(s, 'qualita_audio', 'Qualità audio (0–10)')}
        ${casella(s, 'audio', 'Lingue audio', '', false)}
        ${casella(s, 'sottotitoli', 'Sottotitoli', '', false)}
      </div>
      ${riquadroImmagine(s.uid, s.copertina, 'Foto della copertina')}
      <button type="button" class="btn" data-fai="togli-disco">${icona('trash')}Togli questo disco</button>
    </fieldset>`).join('') || '<p class="vuoto">Nessun disco registrato.</p>';
  $$('#supporti [data-s="posizione"]').forEach(controllaPosizione);
}

function disegnaPersone() {
  $('#persone').innerHTML = m.persone.map((p, i) => `
    <div class="riga-persona" data-i="${i}" role="group" aria-label="${esc(p.nome || 'Nuova persona')}">
      <label>Nome<input data-p="nome" value="${esc(p.nome ?? '')}" autocomplete="off"></label>
      <label>Ruolo<select data-p="ruolo">${opzioni(RUOLI, p.ruolo, '—')}</select></label>
      <label>Personaggio<input data-p="personaggio" value="${esc(p.personaggio ?? '')}" autocomplete="off"></label>
      <button type="button" class="btn" data-fai="togli-persona" aria-label="Togli ${esc(p.nome || 'la persona')}">${icona('trash')}Togli</button>
      <div class="errore" data-errore="persone.${i}.nome"></div>
    </div>`).join('') || '<p class="vuoto">Nessuna persona.</p>';
}

function disegnaStagioni() {
  if (!eSerie()) return;
  $('#stagioni').innerHTML = m.stagioni.map((s, i) => `
    <details class="stagione stagione-mod" data-i="${i}" ${m.aperte.has(s.uid) ? 'open' : ''}>
      <summary>${icona('chevron')}<strong>${esc(s.titolo || `Stagione ${s.numero ?? i + 1}`)}</strong><span>${s.episodi.length} ${s.episodi.length === 1 ? 'episodio' : 'episodi'}</span></summary>
      <div class="campi">
        <div class="campo"><label>Nome<input data-st="titolo" value="${esc(s.titolo ?? '')}" autocomplete="off"></label></div>
        <div class="campo stretto"><label>Numero<input data-st="numero" inputmode="numeric" value="${esc(s.numero ?? '')}" autocomplete="off"></label><div class="errore" data-errore="stagioni.${i}.numero"></div></div>
        <div class="campo stretto"><label>Anno<input data-st="anno" inputmode="numeric" maxlength="4" value="${esc(s.anno ?? '')}" autocomplete="off"></label><div class="errore" data-errore="stagioni.${i}.anno"></div></div>
      </div>
      ${s.episodi.map((e, j) => `<div class="riga-episodio" data-j="${j}" role="group" aria-label="Episodio ${esc(e.numero ?? j + 1)}">
        <label>N.<input data-ep="numero" inputmode="numeric" value="${esc(e.numero ?? '')}" autocomplete="off"></label>
        <label>Titolo<input data-ep="titolo" value="${esc(e.titolo ?? '')}" autocomplete="off"></label>
        <button type="button" class="btn" data-fai="togli-episodio" aria-label="Togli l'episodio ${esc(e.titolo || e.numero || j + 1)}">${icona('trash')}</button>
        <div class="errore" data-errore="stagioni.${i}.episodi.${j}.numero"></div></div>`).join('')}
      <div class="azioni"><button type="button" class="btn" data-fai="aggiungi-episodio">${icona('plus')}Aggiungi un episodio</button>
        <button type="button" class="btn" data-fai="togli-stagione">${icona('trash')}Togli questa stagione</button></div>
    </details>`).join('') || '<p class="vuoto">Nessuna stagione.</p>';
}

/* ---------- Lettura ---------- */
const leggiStagioni = () => (eSerie() ? $$('#stagioni .stagione-mod').map((d) => {
  const s = m.stagioni[d.dataset.i];
  return { ...s, ...Object.fromEntries($$('[data-st]', d).map((e) => [e.dataset.st, e.value])),
    episodi: $$('.riga-episodio', d).map((r) => ({ ...s.episodi[r.dataset.j], ...Object.fromEntries($$('[data-ep]', r).map((e) => [e.dataset.ep, e.value])) })) };
}) : []);
const leggiCampi = () => Object.fromEntries($$('[data-campo]').map((e) => [e.dataset.campo, e.value]));
const leggiSupporti = () => $$('#supporti fieldset').map((f) => ({
  ...m.supporti.find((s) => s.uid === f.dataset.uid),
  ...Object.fromEntries($$('[data-s]', f).map((e) => [e.dataset.s, e.value])),
}));
const leggiPersone = () => $$('#persone .riga-persona').map((r) => ({
  ...m.persone[r.dataset.i], ...Object.fromEntries($$('[data-p]', r).map((e) => [e.dataset.p, e.value])),
}));
/** Riporta nello stato quello che è scritto nelle righe, prima di ridisegnarle. */
const sincronizza = () => {
  [m.supporti, m.persone, m.stagioni] = [leggiSupporti(), leggiPersone(), leggiStagioni()];
  m.aperte = new Set($$('#stagioni details[open]').map((d) => m.stagioni[d.dataset.i].uid));
};

function controllaPosizione(input) {
  const v = input.value.trim();
  const altri = v ? [...elencoFilm(), ...elencoSerie()].filter((f) => f.id !== m.id && f.posizione &&
    (f.posizione === v || (/^\d+$/.test(v) && Number(f.posizione) === Number(v)))) : [];
  $('.nota', input.closest('.campo')).innerHTML =
    altri.length ? `${icona('alert')}Qui c'è già ${altri.map((f) => `«${esc(f.titolo)}»`).join(' e ')}` : '';
}

/* ---------- Apertura ---------- */
let contatore = 0;
const conUid = (s) => ({ ...s, uid: `d${++contatore}` });

export async function modifica(id, tipo = 'film') {
  const [film] = await Promise.all([chiama(`scheda_${tipo}`, id), carica()]);
  if (!film) return vaiA(tipo);
  m = { tipo, id, film, supporti: film.supporti.map(conUid), persone: film.persone, stagioni: (film.stagioni ?? []).map(conUid), aperte: new Set(), immagini: new Map() };
  intestazione(t_().modifica, film.titolo);
  disegnaModulo();
}

export async function aggiungi(titolo = '', tipo = 'film') {
  await carica();
  m = { tipo, id: null, passo: 1, immagini: new Map() };
  intestazione(t_().aggiungi);
  $('#contenuto').innerHTML = `<div id="passi">${passi()}</div>
    <div class="cosa"><span id="lblCosa">Che cosa aggiungi?</span><div class="seg" role="group" aria-labelledby="lblCosa">
      ${[['film', 'film', 'Un film'], ['serie', 'tv', 'Una serie TV']].map(([v, i, t]) => `<button class="con-testo" data-cosa="${v}" aria-pressed="${v === tipo}">${icona(i)}${t}</button>`).join('')}</div></div>
    <div id="ricerca"></div>
    <div class="alternativa"><span>Non lo trovi, o non hai Internet?</span>
    <button class="btn" id="aMano">${icona('pencil')}Inserisci a mano</button></div>`;
  ricercaTmdb($('#ricerca'), { titolo, tipo, scegli: nuovo });
  $('.cosa').addEventListener('click', (e) => {
    const b = e.target.closest('[data-cosa]');
    if (b && b.dataset.cosa !== tipo) aggiungi($('#ricerca input[name="titolo"]')?.value.trim() ?? '', b.dataset.cosa);
  });
  $('#aMano').addEventListener('click', () => nuovo({ titolo: $('#ricerca input[name="titolo"]')?.value.trim() ?? '' }));
  window.scrollTo(0, 0);
}

const passi = () => `<ol class="passi">${[t_().cerca, 'Controlla i dati', eSerie() ? 'Dove la metti' : 'Dove lo metti'].map((t, i) =>
  `<li ${m.passo === i + 1 ? 'aria-current="step"' : ''} class="${m.passo > i + 1 ? 'fatto' : ''}"><span>${m.passo > i + 1 ? icona('check') : i + 1}</span>${t}</li>`).join('')}</ol>`;

async function nuovo(film) {
  const mio = m;
  const doppio = film.tmdb_id && giaPresente(film, m.tipo);
  if (doppio && !await conferma({
    titolo: t_().gia, si: 'Aggiungilo lo stesso',
    testo: `«${doppio.titolo}» è in collezione${doppio.posizione ? `, in posizione ${doppio.posizione}` : ''}. Vuoi aggiungerlo un'altra volta?` })) return aggiungi(film.titolo, mio.tipo);
  const posizione = await chiama('posizione_suggerita');
  if (m !== mio) return;      // nel frattempo è stata cambiata pagina
  const { persone = [], stagioni = [], locandina_tmdb, locandina_url, ...campi } = film;
  m = { tipo: mio.tipo, id: null, film: campi, persone, stagioni: stagioni.map(conUid), aperte: new Set(), immagini: new Map(), passo: 2, sempreSporco: true,
        supporti: [conUid({ tipo: 'DVD', numero_dischi: 1, posizione })] };
  if (locandina_url) m.immagini.set('locandina', { vista: locandina_url, tmdb: locandina_tmdb });
  disegnaModulo();
}

function disegnaModulo() {
  m.modulo = true;
  $('#contenuto').innerHTML = `
    <div id="passi"></div>
    <form id="modulo" novalidate>
      <div data-passo="2">
        <section class="blocco blocco-film">
          <div id="riqLocandina"></div>
          <div class="campi">
            ${campo('titolo', { classe: 'intero', obbligatorio: true })}
            ${campo('titolo_originale', { classe: 'intero' })}
            ${campo('anno', { classe: 'stretto', extra: 'inputmode="numeric" maxlength="4"' })}
            ${eSerie() ? '' : campo('durata_min', { classe: 'stretto', extra: 'inputmode="numeric"' })}
            <div class="campo stretto"><label for="f-voto">Il tuo voto</label><select id="f-voto" data-campo="voto">${voti(m.film.voto)}</select>
              <div class="errore" data-errore="voto"></div></div>
            ${campo('nazione')}
            <div class="campo intero"><span class="etichetta" id="l-genere">Genere (anche più di uno)</span>
              <input type="hidden" id="f-genere" data-campo="genere" value="${esc(m.film.genere ?? '')}">
              <div class="generi" id="generi" role="group" aria-labelledby="l-genere"></div>
              <small id="generiScelti" aria-live="polite"></small>
              <div class="errore" data-errore="genere"></div></div>
          </div>
        </section>
        <section class="blocco"><h2>Trama e note</h2><div class="campi">
          ${campo('trama', { area: true, classe: 'intero' })}${campo('note', { area: true, classe: 'intero' })}</div></section>
      </div>
      <section class="blocco" data-passo="3"><h2>Dove si trova</h2><div id="supporti"></div>
        <button type="button" class="btn" data-fai="aggiungi-disco">${icona('plus')}Aggiungi un disco</button></section>
      <div data-passo="2">
        ${eSerie() ? `<section class="blocco"><h2>Stagioni ed episodi</h2><p class="vuoto">Togli le stagioni che non hai.</p><div id="stagioni"></div>
          <button type="button" class="btn" data-fai="aggiungi-stagione">${icona('plus')}Aggiungi una stagione</button></section>` : ''}
        <section class="blocco"><h2>Regia e cast</h2><div id="persone"></div>
          <button type="button" class="btn" data-fai="aggiungi-persona">${icona('plus')}Aggiungi una persona</button></section>
        <section class="blocco"><h2>Altri dati</h2><div class="campi">
          ${eSerie() ? campo('produzione') : campo('data_uscita') + campo('secondo_titolo') + campo('produzione') + campo('distribuzione')}</div></section>
      </div>
      ${m.id ? `<section class="blocco"><h2>Eliminazione</h2><button type="button" class="btn pericolo" data-fai="elimina">${icona('trash')}${t_().elimina}</button></section>` : ''}
      <div class="barra-salva">
        <div class="errore" data-errore="" role="alert"></div>
        <button type="button" class="btn" data-fai="indietro"></button>
        <button class="btn primario" id="salva"></button>
      </div>
    </form>`;
  ridisegnaLocandina();
  disegnaGeneri();
  disegnaSupporti();
  disegnaPersone();
  disegnaStagioni();
  mostraPasso();
  m.campiIniziali = leggiCampi();
  m.supportiIniziali = JSON.stringify(leggiSupporti());
  m.personeIniziali = JSON.stringify(leggiPersone());
  m.stagioniIniziali = JSON.stringify(leggiStagioni());
  m.iniziale = impronta();
  collega($('#modulo'));
  window.scrollTo(0, 0);
  $('#f-titolo').focus({ preventScroll: true });
}

const ridisegnaLocandina = () => { $('#riqLocandina').innerHTML = riquadroImmagine('locandina', m.film.locandina, 'Locandina'); };

function mostraPasso() {
  if (m.passo) {
    $('#passi').innerHTML = passi();
    $$('[data-passo]').forEach((e) => { e.hidden = Number(e.dataset.passo) !== m.passo; });
  }
  $('[data-fai="indietro"]').innerHTML = m.passo ? `${icona('back')}Indietro` : 'Annulla';
  $('#salva').innerHTML = m.passo === 2 ? 'Avanti' : `${icona('check')}${m.id ? 'Salva le modifiche' : 'Aggiungi alla collezione'}`;
}

function vaiAlPasso(n) {
  m.passo = n;
  mostraPasso();
  window.scrollTo(0, 0);
  (n === 3 ? $('[data-s="posizione"]') : $('#f-titolo'))?.focus({ preventScroll: true });
}

/** Esc e pulsante Annulla/Indietro. */
export function annulla() {
  if (m.salvataggio) return;
  if (m.passo === 3) return vaiAlPasso(2);
  if (m.passo === 1) return vaiA(m.tipo);
  if (m.id) return vaiA(m.tipo, { id: m.id });
  vaiA('aggiungi', { tipo: m.tipo, titolo: m.film.tmdb_id ? m.film.titolo : '' });
}

/* ---------- Azioni ---------- */
const AZIONI = {
  indietro: annulla,
  elimina,
  genere(b) {
    const { g } = b.dataset, scelti = generiScelti();
    $('#f-genere').value = (scelti.includes(g) ? scelti.filter((x) => x !== g) : [...scelti, g]).join(', ');
    disegnaGeneri();
    $$('#generi button').find((x) => x.dataset.g === g)?.focus();
  },
  'togli-immagine'(b) {
    const { immagine } = b.closest('.immagine').dataset;
    m.immagini.set(immagine, { vista: '', togli: true });
    ridisegnaImmagine(immagine);
  },
  async 'aggiungi-disco'() {
    const mio = m;
    const posizione = m.supporti.length ? '' : await chiama('posizione_suggerita');
    if (m !== mio) return;
    sincronizza();
    m.supporti.push(conUid({ tipo: 'DVD', numero_dischi: 1, posizione }));
    disegnaSupporti();
    $$('#supporti [data-s="posizione"]').at(-1).focus();
  },
  'togli-disco'(b) {
    sincronizza();
    const { uid } = b.closest('fieldset').dataset;
    m.supporti = m.supporti.filter((s) => s.uid !== uid);
    m.immagini.delete(uid);
    disegnaSupporti();
    $('[data-fai="aggiungi-disco"]').focus();
  },
  'aggiungi-stagione'() {
    sincronizza();
    const s = conUid({ numero: Math.max(0, ...m.stagioni.map((x) => Number(x.numero) || 0)) + 1, titolo: '', anno: '', episodi: [] });
    s.titolo = `Stagione ${s.numero}`;
    m.stagioni.push(s);
    m.aperte.add(s.uid);
    disegnaStagioni();
    $$('#stagioni [data-st="titolo"]').at(-1).focus();
  },
  'togli-stagione'(b) {
    sincronizza();
    m.stagioni.splice(Number(b.closest('details').dataset.i), 1);
    disegnaStagioni();
    $('[data-fai="aggiungi-stagione"]').focus();
  },
  'aggiungi-episodio'(b) {
    sincronizza();
    const i = Number(b.closest('details').dataset.i), ep = m.stagioni[i].episodi;
    ep.push({ numero: Math.max(0, ...ep.map((x) => Number(x.numero) || 0)) + 1, titolo: '' });
    disegnaStagioni();
    $$(`#stagioni details[data-i="${i}"] [data-ep="titolo"]`).at(-1).focus();
  },
  'togli-episodio'(b) {
    sincronizza();
    const i = Number(b.closest('details').dataset.i);
    m.stagioni[i].episodi.splice(Number(b.closest('.riga-episodio').dataset.j), 1);
    disegnaStagioni();
    $(`#stagioni details[data-i="${i}"] [data-fai="aggiungi-episodio"]`).focus();
  },
  'aggiungi-persona'() {
    sincronizza();
    m.persone.push({ nome: '', ruolo: 'Attore', personaggio: '' });
    disegnaPersone();
    $$('#persone [data-p="nome"]').at(-1).focus();
  },
  'togli-persona'(b) {
    sincronizza();
    m.persone.splice(Number(b.closest('.riga-persona').dataset.i), 1);
    disegnaPersone();
    $('[data-fai="aggiungi-persona"]').focus();
  },
};

function collega(form) {
  form.addEventListener('submit', (e) => { e.preventDefault(); if (m.passo === 2) avanti(); else salva(); });
  // Invio in un campo non deve salvare per sbaglio: si salva solo con il pulsante
  form.addEventListener('keydown', (e) => { if (e.key === 'Enter' && e.target.matches('input, select')) e.preventDefault(); });
  form.addEventListener('input', (e) => { if (e.target.dataset.s === 'posizione') controllaPosizione(e.target); });
  form.addEventListener('change', (e) => {
    if (e.target.type === 'file' && e.target.files[0]) usaImmagine(e.target.closest('.immagine').dataset.immagine, e.target.files[0]);
  });
  form.addEventListener('click', (e) => {
    const b = e.target.closest('[data-fai]');
    if (b && !m.salvataggio) AZIONI[b.dataset.fai](b);
  });
}

function ridisegnaImmagine(chiave) {
  if (chiave === 'locandina') return ridisegnaLocandina();
  sincronizza();
  disegnaSupporti();
}

function usaImmagine(chiave, file) {
  const mio = m, r = new FileReader();
  r.onload = () => {
    if (m !== mio) return;
    m.immagini.set(chiave, { vista: r.result, dati: r.result });
    ridisegnaImmagine(chiave);
  };
  r.onerror = () => messaggio('Non riesco a leggere questo file.', 'avviso');
  r.readAsDataURL(file);
}

document.addEventListener('paste', (e) => {
  if (!m?.modulo || m.salvataggio || $('dialog[open]')) return;
  const file = [...(e.clipboardData?.files ?? [])].find((f) => f.type.startsWith('image/'));
  if (!file) return;
  e.preventDefault();
  // Al passo 3, o dentro un disco, l'immagine è la foto della copertina; altrimenti è la locandina
  const uid = document.activeElement?.closest('fieldset[data-uid]')?.dataset.uid ?? (m.passo === 3 ? m.supporti[0]?.uid : null);
  if (uid || m.passo !== 3) usaImmagine(uid ?? 'locandina', file);
});

function mostraErrori(errori) {
  $$('#modulo [data-errore]').forEach((e) => { e.textContent = ''; });
  $$('#modulo [aria-invalid]').forEach((e) => e.removeAttribute('aria-invalid'));
  const dischi = leggiSupporti();
  let primo = null;
  for (const [chiave, testo] of Object.entries(errori)) {
    const k = chiave.replace(/^supporti\.(\d+)/, (_, i) => dischi[i]?.uid ?? '');
    const el = $$('#modulo [data-errore]').find((x) => x.dataset.errore === k) ?? $('#modulo .barra-salva .errore');
    el.textContent = testo;
    const chiuso = el.closest('details');
    if (chiuso) chiuso.open = true;
    const c = el.closest('.campo, .riga-persona, .riga-episodio, .immagine')?.querySelector('input, select, textarea');
    c?.setAttribute('aria-invalid', 'true');
    primo ??= c;
  }
  if (!primo) return;
  const passo = Number(primo.closest('[data-passo]')?.dataset.passo);
  if (m.passo && passo && passo !== m.passo) { m.passo = passo; mostraPasso(); }
  primo.focus({ preventScroll: true });
  primo.scrollIntoView({ block: 'center' });
}

function avanti() {
  const vuoto = !$('#f-titolo').value.trim();
  mostraErrori(vuoto ? { titolo: 'Il titolo è obbligatorio.' } : {});
  if (!vuoto) vaiAlPasso(3);
}

/** Solo quello che è cambiato: il resto della scheda non viene toccato. */
function raccogli() {
  const campi = leggiCampi(), supporti = leggiSupporti(), persone = leggiPersone();
  const dati = Object.fromEntries(Object.entries(campi).filter(([k, v]) => !m.id || v !== m.campiIniziali[k]));
  if (m.film.tmdb_id && !m.id) dati.tmdb_id = m.film.tmdb_id;
  const conImmagine = (o, chiave, nome) => {
    const i = m.immagini.get(chiave);
    if (!i) return o;
    return { ...o, ...(i.togli ? { [`${nome}_togli`]: true } : i.tmdb ? { [`${nome}_tmdb`]: i.tmdb } : { [`${nome}_nuova`]: i.dati }) };
  };
  if (!m.id || supporti.some((s) => m.immagini.has(s.uid)) || JSON.stringify(supporti) !== m.supportiIniziali) {
    dati.supporti = supporti.map(({ uid, ...s }) => conImmagine(s, uid, 'copertina'));
  }
  if (!m.id || JSON.stringify(persone) !== m.personeIniziali) dati.persone = persone;
  if (eSerie()) {
    const stagioni = leggiStagioni();
    if (!m.id || JSON.stringify(stagioni) !== m.stagioniIniziali) dati.stagioni = stagioni;
  }
  return conImmagine(dati, 'locandina', 'locandina');
}

async function salva() {
  if (m.salvataggio) return;
  const b = $('#salva'), dati = raccogli();
  m.salvataggio = true;
  b.disabled = true;
  b.textContent = 'Salvo…';
  const r = await chiama(`salva_${m.tipo}`, m.id, dati)
    .catch(() => ({ ok: false, errori: { '': 'Il salvataggio non è riuscito. Riprova.' } }));
  m.salvataggio = false;
  if (!r.ok) {
    b.disabled = false;
    mostraPasso();
    return mostraErrori(r.errori);
  }
  const fatto = m.id ? 'Salvato' : t_().aggiunto, { tipo } = m;
  m = null;
  messaggio(r.avviso ?? fatto, r.avviso ? 'avviso' : 'ok');
  vaiA(tipo, { id: r.id, aggiornato: true });
}

async function elimina() {
  const { id, film, tipo } = m, T = t_();
  if (!await conferma({ titolo: `Eliminare «${film.titolo}»?`, si: T.eliminaSi, no: 'Non eliminare', pericolo: true,
    testo: `${T.avviso} Prima viene fatta una copia di sicurezza dell'archivio.` })) return;
  try { await chiama(`elimina_${tipo}`, id); }
  catch { return messaggio('L\'eliminazione non è riuscita.', 'avviso'); }
  m = null;
  messaggio(T.eliminato);
  vaiA(tipo, { aggiornato: true });
}
