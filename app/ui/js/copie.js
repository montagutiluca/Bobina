// Copie di sicurezza nella pagina Impostazioni, e ripristino (anche al primo avvio, senza archivio).
import { chiama } from './ponte.js';
import { $, esc, num, icona, messaggio, conferma, stato } from './comune.js';

const MOTIVI = {
  giornaliera: 'Copia del giorno',
  'prima-di-eliminare': 'Prima di eliminare un titolo',
  'prima-delle-persone': 'Prima di aggiornare attori e registi',
  'prima-di-ripristinare': 'Prima di un ripristino',
  'prima-di-aggiornare': 'Prima di un aggiornamento di Bobina',
};
const PRIME = 5;   // le altre si aprono con «Mostra tutte»
const motivo = (m) => MOTIVI[m] ?? (m[0].toUpperCase() + m.slice(1)).replaceAll('-', ' ');
const giorno = (iso) => new Date(iso).toLocaleDateString('it-IT', { day: 'numeric', month: 'long', year: 'numeric' });
const ora = (iso) => new Date(iso).toLocaleTimeString('it-IT', { hour: '2-digit', minute: '2-digit' });

export const riquadro = () => `
  <section class="blocco" id="copie"><h2>Copie di sicurezza</h2>
    <p><strong>Tutta la collezione in un file.</strong> Film, serie, attori e immagini finiscono in un solo file compresso (.7z).
       Salvalo su una chiavetta o su un altro disco: serve se il computer si guasta o se lo cambi.</p>
    <p class="piccolo">${stato.info.ultima_copia_completa ? `Ultima esportazione: ${giorno(stato.info.ultima_copia_completa)}.` : 'Non hai ancora esportato la collezione.'}</p>
    <div class="azioni"><button class="btn primario" data-copia>${icona('save')}Esporta la collezione</button>
      <button class="btn" data-da-file>${icona('folder')}Importa una collezione</button></div>
    <h3>Copie automatiche</h3>
    <p>Bobina copia l'archivio, senza le immagini, prima della prima modifica di ogni giorno e prima delle operazioni importanti.
       Tiene le ultime 10 copie di ogni tipo.</p>
    <div id="automatiche"></div>
  </section>`;

/** Finestra di avanzamento: resta aperta finché il Python non ha finito. Restituisce la sua risposta. */
async function conAvanzamento(titolo, metodo) {
  const d = document.createElement('dialog');
  d.className = 'dialogo avanza';
  d.setAttribute('aria-labelledby', 'dlgAvanza');
  d.innerHTML = `<h2 id="dlgAvanza">${esc(titolo)}</h2><progress aria-label="Avanzamento"></progress><p data-conto>Un momento…</p>
    <div class="azioni"><button class="btn" data-ferma>${icona('x')}Ferma</button></div>`;
  d.addEventListener('cancel', (e) => e.preventDefault());   // Esc non deve nascondere un lavoro in corso
  $('[data-ferma]', d).addEventListener('click', (e) => { e.currentTarget.disabled = true; chiama('copia_ferma'); });
  let finito = false;
  (async function leggi() {
    while (!finito) {
      const c = await chiama('copia_stato').catch(() => null);
      if (finito) return;
      if (c) {                       // prima c'è la finestra di Windows per scegliere il file
        if (!d.isConnected) { document.body.append(d); d.showModal(); }
        if (c.totale) {
          Object.assign($('progress', d), { max: c.totale, value: c.fatti });
          const mb = (n) => num(Math.round(n / 1048576));
          $('[data-conto]', d).textContent = c.fatti < c.totale ? `${mb(c.fatti)} di ${mb(c.totale)} MB` : 'Controllo il file…';
        }
      }
      await new Promise((r) => setTimeout(r, 300));
    }
  })();
  try { return await chiama(metodo); }
  catch { return { ok: false, errore: 'Qualcosa è andato storto. I tuoi dati non sono stati toccati.' }; }
  finally { finito = true; if (d.isConnected) { d.close(); d.remove(); } }
}

function esito(r, fatto) {
  if (r.ok) messaggio(fatto);
  else if (r.annullato) messaggio('Non ho fatto nulla', 'avviso');
  else errore(r.errore);
  return r.ok;
}

/** Gli errori restano finché non vengono letti. */
export function errore(testo) {
  const d = document.createElement('dialog');
  d.className = 'dialogo';
  d.setAttribute('aria-labelledby', 'dlgErrore');
  d.innerHTML = `<h2 id="dlgErrore">Non ci sono riuscito</h2><p>${esc(testo)}</p><div class="azioni"><button class="btn primario" autofocus>Ho capito</button></div>`;
  $('button', d).addEventListener('click', () => d.close());
  d.addEventListener('close', () => d.remove());
  document.body.append(d);
  d.showModal();
}

/** `riapri` viene chiamata quando l'archivio è cambiato. */
export async function daFile(riapri) {
  if (esito(await conAvanzamento('Importo la collezione', 'ripristina_da_file'), 'Collezione importata')) await riapri();
}

async function disegnaAutomatiche(tutte = false) {
  const copie = await chiama('copie_di_sicurezza');
  const el = $('#automatiche');
  if (!el) return;
  if (!copie.length) { el.innerHTML = '<p class="piccolo">Non ce ne sono ancora.</p>'; return; }
  el.innerHTML = `<ul class="copie">${(tutte ? copie : copie.slice(0, PRIME)).map((c) => `
      <li><span><strong>${giorno(c.quando)}</strong>, ore ${ora(c.quando)}<small>${esc(motivo(c.motivo))}</small></span>
        <button class="btn" data-torna="${esc(c.nome)}" data-quando="${giorno(c.quando)}, ore ${ora(c.quando)}"
          aria-label="Ripristina la copia del ${giorno(c.quando)}, ore ${ora(c.quando)}">${icona('back')}Ripristina</button></li>`).join('')}</ul>
    ${!tutte && copie.length > PRIME ? `<button class="btn" data-tutte>Mostra tutte (${copie.length})</button>` : ''}`;
}

export function attiva({ riapri, ridisegna }) {
  const SALVA = 'Prima però Bobina salva l\'archivio di adesso, così puoi tornare indietro.';
  const AVVISO = `Le modifiche fatte dopo quella copia spariscono. ${SALVA}`;
  disegnaAutomatiche();
  $('#copie').addEventListener('click', async (e) => {
    const b = e.target.closest('button');
    if (!b) return;
    if ('tutte' in b.dataset) { await disegnaAutomatiche(true); $(`#automatiche li:nth-child(${PRIME + 1}) button`)?.focus(); }
    if ('copia' in b.dataset) {
      b.disabled = true;
      const r = await conAvanzamento('Esporto la collezione', 'copia_completa');
      b.disabled = false;
      if (esito(r, 'Collezione esportata')) { await ridisegna(); $('[data-copia]')?.focus({ preventScroll: true }); }
    }
    if ('daFile' in b.dataset && await conferma({ titolo: 'Importare una collezione?', testo: `La collezione del file prende il posto di quella di adesso: non si sommano. ${SALVA}`, si: 'Scegli il file' }))
      await daFile(riapri);
    if (b.dataset.torna && await conferma({ titolo: `Tornare al ${b.dataset.quando}?`, testo: AVVISO, si: 'Ripristina' })) {
      const r = await chiama('ripristina_copia', b.dataset.torna).catch(() => ({ ok: false, errore: 'Qualcosa è andato storto.' }));
      if (esito(r, 'Ho rimesso i dati della copia')) await riapri();
    }
  });
}
