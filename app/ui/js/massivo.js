// Aggiornamento da TMDb di tutti gli attori e registi: scelta dei dati, avanzamento e riepilogo.
// Il lavoro lo fa Python in un thread: qui si chiede ogni tanto a che punto è.
import { chiama } from './ponte.js';
import { $, $$, esc, icona, num, stato, messaggio, conferma, vaiA } from './comune.js';

const CAMPI = [['foto', 'Foto'], ['data_nascita', 'Data di nascita'], ['data_morte', 'Data di morte'], ['filmografia', 'Filmografia']];
const OGNI = 700;        // millisecondi fra una lettura e l'altra

let lavoro = null;       // ultimo stato ricevuto
let inizio = 0, timer = null;
let alTermine = () => {};

/* ---------- Scelta ---------- */
export async function scegliDati() {
  if (lavoro?.attivo || $('dialog[open]')) return;
  const c = await chiama('persone_da_completare');
  if ($('dialog[open]')) return;
  const d = document.createElement('dialog');
  d.className = 'dialogo massivo';
  d.setAttribute('aria-labelledby', 'tMassivo');
  const manca = (k) => (k === 'filmografia' ? 'l\'elenco salvato viene sostituito con quello di oggi'
    : k === 'data_morte' ? 'solo per chi è scomparso'
    : c[k] ? `manca a ${num(c[k])} ${c[k] === 1 ? 'persona' : 'persone'}` : 'ce l\'hanno già tutti');
  d.innerHTML = stato.info.chiave_tmdb ? `
    <form novalidate>
      <h2 id="tMassivo">Aggiorna tutti da TMDb</h2>
      <p>Cerca su Internet i dati di ${num(c.totale)} attori e registi. Ci vuole qualche minuto, ma intanto puoi continuare a usare Bobina.</p>
      <fieldset aria-describedby="eMassivo"><legend>Che cosa aggiornare</legend>
        ${CAMPI.map(([k, t]) => `<label class="scelta"><input type="checkbox" name="campo" value="${k}" checked><span><strong>${t}</strong><small>${manca(k)}</small></span></label>`).join('')}
        <div class="errore" id="eMassivo" role="alert"></div></fieldset>
      <fieldset id="comeMassivo"><legend>Se foto o date ci sono già</legend>
        <label class="scelta"><input type="radio" name="come" value="" checked><span><strong>Tieni i miei</strong><small>aggiunge solo quello che manca</small></span></label>
        <label class="scelta"><input type="radio" name="come" value="1"><span><strong>Sostituiscili con quelli di TMDb</strong><small>ci mette di più</small></span></label></fieldset>
      <p class="nota-copia">${icona('check')}<span>Prima viene fatta una copia di sicurezza, e alla fine potrai annullare tutto.</span></p>
      <div class="azioni"><button type="button" class="btn" data-no>Annulla</button><button class="btn primario" data-si>${icona('refresh')}Avvia l'aggiornamento</button></div>
    </form>` : `
    <h2 id="tMassivo">Manca la chiave di TMDb</h2>
    <p>Per cercare i dati su Internet serve una chiave gratuita. Si inserisce una volta sola.</p>
    <div class="azioni"><button class="btn" data-no>Annulla</button><button class="btn primario" data-chiave>${icona('settings')}Apri le Impostazioni</button></div>`;
  document.body.append(d);
  d.addEventListener('close', () => d.remove());
  $('[data-no]', d).addEventListener('click', () => d.close());
  $('[data-chiave]', d)?.addEventListener('click', () => { d.close(); vaiA('impostazioni'); });
  const scelti = () => $$('[name="campo"]:checked', d).map((x) => x.value);
  d.addEventListener('change', () => {
    if (scelti().length) $('#eMassivo').textContent = '';
    $('#comeMassivo').disabled = !scelti().some((k) => k !== 'filmografia');   // la domanda riguarda solo gli altri
  });
  $('form', d)?.addEventListener('submit', async (e) => {
    e.preventDefault();
    const campi = scelti(), b = $('[data-si]', d);
    if (!campi.length) { $('#eMassivo').textContent = 'Scegli almeno una voce.'; $('[name="campo"]', d).focus(); return; }
    b.disabled = true;
    const r = await chiama('aggiorna_persone_avvia', campi, $('[name="come"]:checked', d).value === '1')
      .catch(() => ({ ok: false, errore: 'Non sono riuscito ad avviare l\'aggiornamento. Riprova.' }));
    b.disabled = false;
    if (!r.ok) { $('#eMassivo').textContent = r.errore; return; }
    d.close();
    lavoro = null; inizio = Date.now();
    await leggi();
    $('#lavoro [data-ferma]')?.focus();
  });
  d.showModal();
}

/* ---------- Avanzamento ---------- */
async function leggi() {
  clearTimeout(timer);
  const prima = lavoro;
  try { lavoro = await chiama('aggiorna_persone_stato'); }
  catch { timer = setTimeout(leggi, OGNI * 4); return; }
  disegna();
  if (lavoro?.attivo) timer = setTimeout(leggi, OGNI);
  else if (prima?.attivo) {
    messaggio(titolo(), lavoro.errore ? 'avviso' : 'ok');
    alTermine();
  }
}

const titolo = () => (lavoro.attivo ? (lavoro.fermato ? 'Mi sto fermando…' : 'Aggiorno attori e registi da TMDb')
  : lavoro.annullato ? 'Aggiornamento annullato' : lavoro.errore ? 'Aggiornamento interrotto'
  : lavoro.fermato ? 'Aggiornamento fermato' : 'Aggiornamento finito');

function quantoManca() {
  const passati = Date.now() - inizio;
  if (!inizio || lavoro.fatti < 30 || passati < 5000) return '';
  const minuti = Math.ceil(passati / lavoro.fatti * (lavoro.totale - lavoro.fatti) / 60000);
  return minuti <= 1 ? ' · manca meno di un minuto' : ` · mancano circa ${minuti} minuti`;
}

function riepilogo() {
  const persone = (n) => `${num(n)} ${n === 1 ? 'persona' : 'persone'}`;
  if (lavoro.annullato) return '<p>I dati sono tornati come prima.</p>';
  const righe = CAMPI.filter(([k]) => k in lavoro.campi).map(([k, t]) => `<div><dt>${t}</dt><dd>${num(lavoro.campi[k])}</dd></div>`).join('');
  return `${lavoro.errore ? `<p class="errore">${esc(lavoro.errore)}</p>` : ''}
    <p>Ho controllato ${persone(lavoro.fatti)} su ${num(lavoro.totale)} e ne ho aggiornate ${num(lavoro.cambiate)}.</p>
    <dl class="conti">${righe}</dl>
    ${lavoro.non_trovate ? `<p class="piccolo">Non riconosciute con certezza su TMDb, quindi non toccate: ${num(lavoro.non_trovate)}.</p>` : ''}
    ${lavoro.saltate ? `<p class="piccolo">Saltate per problemi di collegamento: ${num(lavoro.saltate)}.</p>` : ''}
    ${lavoro.annullabile ? '<p class="piccolo">Dopo «Chiudi» non si potrà più annullare.</p>' : ''}`;
}

function disegna() {
  const el = $('#lavoro');
  const b = $('#aggiornaTutti');
  if (b) b.disabled = !!lavoro?.attivo;
  if (!el) return;
  el.hidden = !lavoro;
  if (!lavoro) return;
  const fase = lavoro.attivo ? 'attivo' : lavoro.annullato ? 'annullato' : 'finito';
  if (el.dataset.fase !== fase) {       // si ridisegna solo quando cambia fase: altrimenti il pulsante perderebbe il fuoco
    const aveva = el.contains(document.activeElement);
    el.dataset.fase = fase;
    el.innerHTML = fase === 'attivo' ? `
      <div class="testo"><h2></h2><progress aria-label="Avanzamento dell'aggiornamento"></progress><p data-conto></p></div>
      <button class="btn" data-ferma>${icona('x')}Ferma</button>` : `
      <div class="testo"><h2>${icona(lavoro.errore ? 'alert' : 'check')}${titolo()}</h2>${riepilogo()}</div>
      <div class="azioni">${lavoro.annullabile ? `<button class="btn" data-annulla>${icona('back')}Annulla le modifiche</button>` : ''}
        ${lavoro.chiave ? `<button class="btn" data-chiave>${icona('settings')}Apri le Impostazioni</button>` : ''}
        <button class="btn" data-via>Chiudi</button></div>`;
    el.dataset.esito = lavoro.errore ? 'errore' : 'ok';
    if (aveva) $('[data-via], [data-ferma]', el).focus({ preventScroll: true });
  }
  if (fase !== 'attivo') return;
  $('h2', el).textContent = titolo();
  Object.assign($('progress', el), { max: lavoro.totale || 1, value: lavoro.fatti });
  $('[data-conto]', el).textContent = `${num(lavoro.fatti)} di ${num(lavoro.totale)}${lavoro.fermato ? '' : quantoManca()}. Puoi continuare a usare Bobina.`;
  $('[data-ferma]', el).disabled = lavoro.fermato;
}

/** Collega pulsante e riquadro della pagina appena disegnata. `finito` viene chiamata quando i dati sono cambiati. */
export function attivaMassivo(finito) {
  alTermine = finito;
  $('#aggiornaTutti').addEventListener('click', scegliDati);
  $('#lavoro').addEventListener('click', async (e) => {
    if (e.target.closest('[data-ferma]')) { await chiama('aggiorna_persone_ferma'); leggi(); }
    if (e.target.closest('[data-chiave]')) vaiA('impostazioni');
    if (e.target.closest('[data-via]')) {
      await chiama('aggiorna_persone_chiudi');
      lavoro = null;
      disegna();
      $('#lavoro').dataset.fase = '';
      $('#aggiornaTutti').focus({ preventScroll: true });
    }
    if (e.target.closest('[data-annulla]') && await conferma({ titolo: 'Annullare l\'aggiornamento?', si: 'Rimetti i dati di prima', no: 'Tieni i nuovi',
      testo: `I dati aggiornati tornano com'erano. Quello che hai corretto a mano dopo resta.` })) {
      const ok = await chiama('aggiorna_persone_annulla').catch(() => false);
      messaggio(ok ? 'Ho rimesso i dati di prima' : 'Non sono riuscito ad annullare.', ok ? 'ok' : 'avviso');
      await leggi();
      if (ok) alTermine();
    }
  });
  disegna();
  if (!lavoro) leggi();
}
