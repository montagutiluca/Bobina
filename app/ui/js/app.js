import { chiama } from './ponte.js';
import { $, $$, esc, num, icona, intestazione, stato } from './comune.js';
import * as Film from './film.js';
import * as Serie from './serie.js';
import * as Attori from './attori.js';
import * as Stampa from './stampa.js';
import * as Modulo from './modulo.js';
import * as Impostazioni from './impostazioni.js';
import { daFile, errore } from './copie.js';

/* ---------- Preferenze (tema, testo, copertine, ordine) ---------- */
const pref = {};
function applicaPreferenza(chiave, valore) {
  pref[chiave] = valore;
  if (chiave !== 'ordine') document.documentElement.dataset[chiave] = valore;
  $$(`.seg[data-pref="${chiave}"] button`).forEach((b) => b.setAttribute('aria-pressed', b.dataset.valore === valore));
}
function salva(chiave, valore) { pref[chiave] = valore; chiama('imposta_preferenza', chiave, valore); }

// I gruppi data-pref possono essere anche dentro le pagine: un solo ascoltatore su tutto il documento
document.addEventListener('click', (e) => {
  const b = e.target.closest('.seg[data-pref] button');
  if (!b) return;
  const chiave = b.closest('.seg').dataset.pref;
  applicaPreferenza(chiave, b.dataset.valore);
  salva(chiave, b.dataset.valore);
  if (chiave === 'copertine') Film.aggiornaCopertine();
});

/* ---------- Pagine ---------- */
// `elenco`: la pagina ha un elenco e delle schede; il testo completa "Torna …"
const PAGINE = {
  film: {
    titolo: 'Film', elenco: 'ai film',
    apri: ({ id }) => (id ? Film.apriScheda(id) : Film.mostraElenco({ ordine: pref.ordine, copertine: pref.copertine, salva })),
  },
  serie: { titolo: 'Serie TV', elenco: 'alle serie TV', apri: ({ id }) => (id ? Serie.apriScheda(id) : Serie.mostraElenco()) },
  attori: { titolo: 'Attori e Registi', elenco: 'ad attori e registi', apri: (d) => (d.id || d.nome ? Attori.apriScheda(d) : Attori.mostraElenco()) },
  modifica: { titolo: 'Modifica', voce: ({ tipo }) => tipo, apri: ({ id, tipo }) => Modulo.modifica(id, tipo) },
  stampa: { titolo: 'Stampa ed esporta', apri: () => Stampa.mostra() },
  aggiungi: { titolo: 'Aggiungi', apri: ({ titolo, tipo }) => Modulo.aggiungi(titolo, tipo) },
  impostazioni: { titolo: 'Impostazioni', apri: () => Impostazioni.mostra({ cambiati: () => vai('film', { aggiornato: true }), rileggi: leggiInfo }) },
};

/* Percorso: da un film si passa a un attore, poi a un altro film… «Indietro» ripercorre le schede una alla volta. */
let attuale = null;   // { nome, dati, etichetta }
let percorso = [];    // pagine precedenti, con scorrimento e linguetta aperta
const inScheda = (v) => !!(v && PAGINE[v.nome].elenco && (v.dati.id || v.dati.nome));
const chiave = (v) => `${v.nome}|${v.dati.id || v.dati.nome || ''}`;

async function vai(nome, dati = {}, tornando = false) {
  if (stato.info?.stato !== 'pronto' || !await Modulo.puoUscire()) return false;
  const p = PAGINE[nome], nuova = { nome, dati: { id: dati.id, nome: dati.nome, tipo: dati.tipo, titolo: dati.titolo } };
  if (dati.aggiornato) { [Film, Serie, Attori].forEach((x) => x.invalida()); await leggiInfo(); }
  if (!inScheda(nuova) && nome !== 'modifica') percorso = [];
  else if (!tornando && !dati.sostituisci) {
    if (attuale && PAGINE[attuale.nome].elenco && chiave(attuale) !== chiave(nuova)) 
      percorso.push({ ...attuale, scroll: window.scrollY, linguetta: $('#contenuto .tab[aria-selected="true"]')?.id });
    if (percorso.length && chiave(percorso.at(-1)) === chiave(nuova)) percorso.pop();   // di nuovo alla scheda, dopo la modifica
  }
  attuale = nuova;
  const prima = percorso.at(-1);
  stato.ritorno = inScheda(prima) ? `Torna a ${prima.etichetta}` : `Torna ${PAGINE[prima?.nome ?? nome].elenco ?? 'indietro'}`;
  const voce = p.voce?.(dati) ?? nome;
  $$('[data-pagina]').forEach((b) => (b.dataset.pagina === voce ? b.setAttribute('aria-current', 'page') : b.removeAttribute('aria-current')));
  nuova.etichetta = await p.apri(dati);
  return true;
}

async function tornaIndietro() {
  const da = attuale.dati, v = percorso.pop() ?? { nome: attuale.nome, dati: {}, scroll: 0 };
  if (!await vai(v.nome, v.dati, true)) return;
  if (v.linguetta) $('#' + v.linguetta)?.click();
  window.scrollTo(0, v.scroll);
  const origine = $$('#contenuto [data-apri]').find((x) => (da.id ? x.dataset.id === da.id : x.dataset.nome === da.nome) && x.offsetParent);
  origine?.focus({ preventScroll: true });
}

document.addEventListener('vai', (e) => vai(e.detail.pagina, e.detail));
document.addEventListener('indietro', tornaIndietro);
$('#contenuto').addEventListener('click', (e) => {
  if (e.target.closest('[data-indietro]')) return tornaIndietro();
  const b = e.target.closest('[data-apri]');
  if (b) vai(b.dataset.apri, { id: b.dataset.id, nome: b.dataset.nome });
});
$$('[data-pagina]').forEach((b) => b.addEventListener('click', () =>
  vai(b.dataset.pagina, b.dataset.pagina === 'aggiungi' && attuale?.nome === 'serie' ? { tipo: 'serie' } : {})));

/* ---------- Tastiera ---------- */
// Un file lasciato cadere per sbaglio non deve sostituire la pagina
['dragover', 'drop'].forEach((t) => document.addEventListener(t, (e) => e.preventDefault()));

document.addEventListener('keydown', (e) => {
  if ($('dialog[open]')) return;
  if (e.key === 'Escape' && Modulo.aperto()) { e.preventDefault(); Modulo.annulla(); return; }
  if (e.ctrlKey && e.key.toLowerCase() === 'p') {   // Ctrl+P: la scheda aperta, altrimenti la pagina di stampa
    e.preventDefault();
    if (inScheda(attuale) && $('#stampaScheda')) $('#stampaScheda').click(); else vai('stampa');
  }
  if (e.key === 'Escape' && inScheda(attuale)) { e.preventDefault(); tornaIndietro(); }
  if (e.ctrlKey && e.key.toLowerCase() === 'f') {
    e.preventDefault();
    // dalla pagina Serie TV o Attori si cerca lì, altrimenti fra i film
    const dove = ['serie', 'attori'].includes(attuale?.nome) ? attuale.nome : 'film';
    const cerca = () => { $('#cerca')?.focus(); $('#cerca')?.select(); };
    if (attuale?.nome === dove && !inScheda(attuale)) cerca();
    else vai(dove).then((ok) => ok && cerca());
  }
});

/* ---------- Avvio ---------- */
function nessunDato(info) {
  intestazione('Benvenuto');
  $('#contenuto').innerHTML = `
    <div class="avviso"><h2>Cominciamo</h2>
      <p>Bobina è vuota. Puoi cominciare una collezione nuova, oppure importarne una che hai esportato da un'altra Bobina (file .7z).</p>
      <div class="azioni"><button class="btn primario" id="nuova">${icona('plus')}Comincia una collezione nuova</button>
        <button class="btn" id="daCopia">${icona('folder')}Importa una collezione</button></div>
      <p class="piccolo">I dati staranno in <code>${esc(info.cartella_dati)}</code>.</p>
    </div>`;
  $('#nuova').addEventListener('click', async () => {
    if (await chiama('crea_archivio').catch(() => false)) await avvia();
    else errore('Non riesco a creare la collezione. Controlla che la cartella dei dati sia raggiungibile.');
  });
  $('#daCopia').addEventListener('click', () => daFile(avvia));
}

async function leggiInfo() {
  stato.info = await chiama('info');
  if (stato.info.conteggi) $$('[data-conta]').forEach((el) => (el.textContent = num(stato.info.conteggi[el.dataset.conta])));
}

async function avvia() {
  const [, p] = await Promise.all([leggiInfo(), chiama('preferenze')]);
  const { info } = stato;
  Object.entries(p).forEach(([k, v]) => applicaPreferenza(k, v));
  $('#versione').textContent = `Versione ${info.versione}`;
  if (info.stato !== 'pronto') return nessunDato(info);
  await vai('film');
}
avvia().catch((e) => {
  $('#contenuto').innerHTML = `<div class="avviso"><h2>Si è verificato un problema</h2><p>${esc(e.message)}</p></div>`;
});
