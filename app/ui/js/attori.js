// Pagina Attori e Registi: archivio delle persone e scheda con i film della collezione.
import { chiama } from './ponte.js';
import { $, $$, esc, num, icona, normale, img, intestazione, messaggio, conferma, vaiA } from './comune.js';
import { carta, linguette, attivaLinguette, pulsanteIndietro, riga } from './pezzi.js';
import { finestraTmdb, mostraConfronto } from './completa.js';
import { attivaMassivo } from './massivo.js';

const PASSO = 120;   // quante persone mostrare per volta
const FILTRI = [['', 'Tutti'], ['attore', 'Attori'], ['regia', 'Registi']];
const coll = new Intl.Collator('it', { sensitivity: 'base' });

let persone = null;
let vista = { testo: '', filtro: '', ordine: 'film', quante: PASSO };

export const invalida = () => { persone = null; };

const titoli = (p) => [p.film && `${num(p.film)} film`, p.serie && `${num(p.serie)} serie`].filter(Boolean).join(' · ') || 'Nessun film in collezione';

const carica = async () => { persone ??= (await chiama('elenco_persone')).map((p) => ({ ...p, _cerca: normale(p.nome) })); };

export async function mostraElenco() {
  await carica();
  intestazione('Attori e Registi', 'Le persone dei tuoi film e delle tue serie');
  $('#contenuto').innerHTML = `
    <section aria-label="Elenco persone">
      <section class="lavoro" id="lavoro" aria-label="Aggiornamento da TMDb" hidden></section>
      <div class="cerca" role="search">${icona('search')}
        <input id="cerca" type="search" autocomplete="off" spellcheck="false" placeholder="Cerca un attore o un regista…" aria-label="Cerca persone" value="${esc(vista.testo)}">
        <kbd>Ctrl + F</kbd></div>
      <div class="barra-ord senza-filtri">
        <div class="risultati" id="risultati" aria-live="polite"></div>
        <button class="btn" id="aggiornaTutti">${icona('refresh')}Aggiorna tutti da TMDb</button>
        <span class="gruppo"><span class="lbl" id="lblChi">Mostra</span>
          <div class="seg" role="group" aria-labelledby="lblChi" id="chi">${FILTRI.map(([v, t]) => `<button data-v="${v}">${t}</button>`).join('')}</div></span>
        <span class="gruppo"><label class="lbl" for="ordinePersone">Ordina per</label>
          <select class="select" id="ordinePersone"><option value="film">Più film</option><option value="nome">Nome</option></select></span>
      </div>
      <div class="cast" id="persone-elenco"></div>
      <div class="altre" id="altre"></div>
    </section>`;
  const cerca = $('#cerca');
  const cambia = (x) => { vista = { ...vista, quante: PASSO, ...x }; disegna(); };
  cerca.addEventListener('input', () => cambia({ testo: cerca.value }));
  cerca.addEventListener('keydown', (e) => { if (e.key === 'Escape' && cerca.value) { e.stopPropagation(); cerca.value = ''; cambia({ testo: '' }); } });
  $('#chi').addEventListener('click', (e) => { const b = e.target.closest('button'); if (b) cambia({ filtro: b.dataset.v }); });
  $('#ordinePersone').value = vista.ordine;
  $('#ordinePersone').addEventListener('change', (e) => cambia({ ordine: e.target.value }));
  $('#altre').addEventListener('click', (e) => {
    if (!e.target.closest('button')) return;
    const prima = vista.quante;
    cambia({ quante: prima + PASSO });
    $$('#persone-elenco .persona')[prima]?.focus({ preventScroll: true });
  });
  disegna();
  attivaMassivo(async () => {
    persone = null;
    await carica();
    if ($('#persone-elenco')) disegna();     // la pagina può essere cambiata nel frattempo
  });
  window.scrollTo(0, 0);
}

function disegna() {
  const parole = normale(vista.testo.trim()).split(/\s+/);
  const l = persone.filter((p) => (!vista.filtro || p[vista.filtro]) && parole.every((x) => p._cerca.includes(x)));
  l.sort((a, b) => (vista.ordine === 'film' ? (b.film + b.serie) - (a.film + a.serie) : 0) || coll.compare(a.nome, b.nome));
  $$('#chi button').forEach((b) => b.setAttribute('aria-pressed', b.dataset.v === vista.filtro));
  $('#risultati').textContent = l.length === 1 ? '1 persona' : `${num(l.length)} persone`;
  $('#persone-elenco').innerHTML = l.slice(0, vista.quante).map((p) => `
    <button class="persona" data-apri="attori" data-id="${esc(p.id ?? '')}" data-nome="${esc(p.nome)}">
      ${p.foto ? `<img class="foto" src="${img(p.foto, 200)}" alt="" loading="lazy">` : `<span class="foto">${icona('user')}</span>`}
      <span class="nome">${esc(p.nome)}</span><span class="ruolo">${titoli(p)}</span>
    </button>`).join('') || `<div class="nessuno">${!persone.length ? 'Non c\'è ancora nessuno: attori e registi arrivano insieme ai film.' : `Nessuna persona corrisponde${vista.testo.trim() ? ` a «${esc(vista.testo.trim())}»` : ''}.`}</div>`;
  const restano = l.length - vista.quante;
  $('#altre').innerHTML = restano > 0 ? `<button class="btn">${icona('plus')}Mostra altre ${num(Math.min(restano, PASSO))} persone</button><span class="vuoto">ne restano ${num(restano)}</span>` : '';
}

export async function apriScheda({ id, nome }) {
  const p = await chiama('scheda_persona', id || null, nome ?? null);
  if (!p) { vaiA('attori'); return ''; }
  intestazione(p.regia && !p.attore ? 'Scheda regista' : p.regia ? 'Scheda attore e regista' : 'Scheda attore');
  const n = p.film.length + p.serie.length;
  const griglia = (tipo, l) => `<div class="griglia">${l.map((t) => carta(tipo, t, 300, t.parte || null)).join('')}</div>`;
  $('#contenuto').innerHTML = `
    <section aria-label="Scheda di ${esc(p.nome)}">
    ${pulsanteIndietro()}
    <div class="hero">
      ${p.foto ? `<div class="sfondo" style="background-image:url('${img(p.foto, 200)}')"></div>` : ''}
      <div class="hero-in persona-hero">
        ${p.foto ? `<img class="locandina" src="${img(p.foto, 400)}" alt="Foto di ${esc(p.nome)}">` : `<div class="locandina vuota" role="img" aria-label="Nessuna foto">${icona('user')}</div>`}
        <div><h2>${esc(p.nome)}</h2>
          <dl class="dl">${riga('Data di nascita', p.data_nascita)}${riga('Luogo di nascita', p.luogo_nascita)}${riga('Data di morte', p.data_morte)}${riga('In collezione', titoli({ film: p.film.length, serie: p.serie.length }))}</dl>
          <div class="azioni"><button class="btn" id="modificaPersona">${icona('pencil')}Modifica</button>
            <button class="btn" id="aggiornaPersona">${icona('refresh')}Aggiorna da TMDb</button></div></div>
      </div>
    </div>
    ${linguette([
      { id: 'titoli', titolo: 'Nella tua collezione', n, html: `
        ${p.film.length ? griglia('film', p.film) : ''}
        ${p.serie.length ? `<h3 class="sezione">Serie TV</h3>${griglia('serie', p.serie)}` : ''}
        ${n ? '' : '<p class="vuoto">Nessun titolo della collezione con questa persona.</p>'}` },
      { id: 'bio', titolo: 'Biografia', html: `<p class="trama">${p.biografia ? esc(p.biografia) : '<span class="vuoto">Nessuna biografia. Puoi scriverla con «Modifica» o prenderla con «Aggiorna da TMDb».</span>'}</p>` },
      { id: 'filmografia', titolo: 'Filmografia', n: p.filmografia.length, html: p.filmografia.length ? `
        <p class="cast-nota">Comprende anche i film che non hai. Con «Aggiorna da TMDb» puoi prendere l'elenco più recente.</p>
        <ul class="filmografia">${p.filmografia.map((f) => `<li><span>${esc(f.anno ?? '')}</span><strong>${esc(f.titolo)}</strong><em>${esc(f.ruolo ?? '')}</em></li>`).join('')}</ul>` : '<p class="vuoto">Nessuna filmografia salvata.</p>' },
    ], 'Dettagli della persona')}
    </section>`;
  window.scrollTo(0, 0);
  attivaLinguette();
  $('#indietro').focus();
  $('#modificaPersona').addEventListener('click', () => modifica(p));
  $('#aggiornaPersona').addEventListener('click', () => aggiorna(p));
  return p.nome;
}

/* ---------- Modifica ---------- */
const CAMPI = [['nome', 'Nome'], ['data_nascita', 'Data di nascita'], ['luogo_nascita', 'Luogo di nascita'], ['data_morte', 'Data di morte'], ['biografia', 'Biografia']];

function modifica(p) {
  const d = document.createElement('dialog');
  d.className = 'dialogo largo';
  d.setAttribute('aria-label', `Modifica ${p.nome}`);
  let foto = null;         // null = com'è, {togli} oppure {dati}
  let salvo = false;
  d.innerHTML = `<div class="testa"><h2>Modifica ${esc(p.nome)}</h2></div>
    <form class="blocco-film" novalidate>
      <div class="immagine"><div class="anteprima" data-foto></div>
        <label class="btn">${icona('image')}Scegli una foto<input type="file" accept="image/*" class="visivo-nascosto"></label>
        <button type="button" class="btn" data-togli>${icona('x')}Togli</button><div class="errore" data-e="foto"></div></div>
      <div class="campi">
        ${CAMPI.map(([k, t]) => `<div class="campo ${k === 'nome' || k === 'biografia' ? 'intero' : ''}"><label for="p-${k}-m">${t}</label>
          ${k === 'biografia' ? `<textarea id="p-${k}-m" name="${k}" rows="9"></textarea>` : `<input id="p-${k}-m" name="${k}" autocomplete="off">`}<div class="errore" data-e="${k}"></div></div>`).join('')}
      </div>
      <div class="azioni intera"><div class="errore" data-e="" role="alert"></div>
        <button type="button" class="btn" data-no>Annulla</button><button class="btn primario" data-si>${icona('check')}Salva</button></div>
    </form>`;
  document.body.append(d);
  const form = $('form', d), campi = form.elements;
  CAMPI.forEach(([k]) => { campi[k].value = p[k] ?? ''; });
  const mostraFoto = (src) => {
    $('[data-foto]', d).innerHTML = src ? `<img src="${esc(src)}" alt="Foto">` : `<span class="senza">${icona('user')}Nessuna foto</span>`;
    $('[data-togli]', d).hidden = !src;
  };
  mostraFoto(p.foto && img(p.foto, 400));
  const cambiati = () => Object.fromEntries(CAMPI.filter(([k]) => campi[k].value.trim() !== (p[k] ?? '').trim()).map(([k]) => [k, campi[k].value]));
  const chiudi = async () => {
    if (salvo) return;
    if ((foto || Object.keys(cambiati()).length) && !await conferma({ titolo: 'Uscire senza salvare?', testo: 'Quello che hai scritto andrà perso.',
      si: 'Esci senza salvare', no: 'Continua a modificare', pericolo: true })) return;
    d.close();
  };
  d.addEventListener('cancel', (e) => { if (e.target === d) { e.preventDefault(); chiudi(); } });
  d.addEventListener('close', (e) => { if (e.target === d) d.remove(); });
  $('[data-no]', d).addEventListener('click', chiudi);
  $('[data-togli]', d).addEventListener('click', () => { foto = { togli: true }; mostraFoto(''); });
  $('input[type=file]', d).addEventListener('change', (e) => {
    const r = new FileReader();
    r.onload = () => { foto = { dati: r.result }; mostraFoto(r.result); };
    if (e.target.files[0]) r.readAsDataURL(e.target.files[0]);
  });
  form.addEventListener('submit', async (e) => {
    e.preventDefault();
    if (salvo) return;
    const dati = cambiati();
    if (foto) Object.assign(dati, foto.togli ? { foto_togli: true } : { foto_nuova: foto.dati });
    const b = $('[data-si]', d);
    salvo = b.disabled = true;
    const r = await chiama('salva_persona', p.id, p.nome, dati).catch(() => ({ ok: false, errori: { '': 'Il salvataggio non è riuscito. Riprova.' } }));
    salvo = b.disabled = false;
    $$('[data-e]', d).forEach((x) => { x.textContent = r.errori?.[x.dataset.e] ?? ''; });
    if (!r.ok) return;
    d.close();
    messaggio(r.avviso ?? 'Salvato', r.avviso ? 'avviso' : 'ok');
    vaiA('attori', { id: r.id, nome: r.nome, aggiornato: true, sostituisci: true });
  });
  d.showModal();
}

/* ---------- Aggiorna da TMDb ---------- */
async function aggiorna(p) {
  const d = finestraTmdb(`Aggiorna ${p.nome}`), corpo = $('.corpo', d);
  corpo.innerHTML = '<p class="caricamento" role="status">Cerco su TMDb…</p>';
  const r = await chiama('persona_tmdb', p.id, p.nome).catch(() => ({ ok: false, errore: 'La ricerca non è riuscita. Riprova.' }));
  if (!d.open) return;       // chiusa durante l'attesa
  if (!r.ok || !r.dati) {
    corpo.innerHTML = `<div class="nessuno">${icona('alert')} ${esc(r.ok ? 'Non ho riconosciuto questa persona su TMDb con certezza, quindi non ho cambiato nulla.' : r.errore)}
      ${r.chiave ? '<br><button class="btn" data-chiave>Apri le Impostazioni</button>' : ''}</div>`;
    $('[data-chiave]', d)?.addEventListener('click', () => { d.close(); vaiA('impostazioni'); });
    return;
  }
  const t = r.dati;
  // «06 luglio 1946» e «6 luglio 1946», o «Roma (Italia)» e «Roma, Italia», sono lo stesso dato
  const uguale = (a, b) => [a, b].map((v) => (normale(v ?? '').match(/[\p{L}\p{N}]+/gu) ?? []).map((x) => x.replace(/^0+(?=\d)/, '')).join(' ')).reduce((x, y) => x === y);
  const righe = CAMPI.filter(([k]) => t[k] && !uguale(t[k], p[k]))
    .map(([k, nome]) => ({ k, nome, prima: esc(p[k] ?? ''), dopo: esc(t[k]), vuoto: !p[k] }));
  if (t.foto_url) righe.push({ k: 'foto', nome: 'Foto', vuoto: !p.foto,
    prima: p.foto ? `<img src="${img(p.foto, 200)}" alt="Foto attuale">` : '', dopo: `<img src="${esc(t.foto_url)}" alt="Foto di TMDb">` });
  const impronta = (l) => l.map((f) => `${f.anno ?? ''}|${f.titolo}|${f.ruolo ?? ''}`).sort().join('\n');
  const riassunto = (l) => (l.length ? `${num(l.length)} film${l[0].anno ? `, il più recente del ${esc(l[0].anno)}` : ''}` : '');
  if (t.filmografia.length && impronta(t.filmografia) !== impronta(p.filmografia)) {
    righe.push({ k: 'filmografia', nome: 'Filmografia', vuoto: !p.filmografia.length, prima: riassunto(p.filmografia), dopo: riassunto(t.filmografia) });
  }
  righe.sort((x, y) => (x.k === 'biografia') - (y.k === 'biografia'));   // è lunga: in fondo, così il resto si vede subito
  mostraConfronto(d, righe, {
    nuovoCodice: p.tmdb_id !== t.tmdb_id,
    async salva(presi) {
      const dati = { tmdb_id: t.tmdb_id };
      for (const k of presi) dati[k === 'foto' ? 'foto_tmdb' : k] = k === 'foto' ? t.foto_tmdb : t[k];
      const fatto = await chiama('salva_persona', p.id, p.nome, dati);
      if (fatto.ok) vaiA('attori', { id: fatto.id, nome: fatto.nome, aggiornato: true, sostituisci: true });
      return fatto;
    },
  });
}
