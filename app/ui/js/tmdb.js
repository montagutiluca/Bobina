// Ricerca su TMDb, usata sia da "Aggiungi" sia da "Completa con TMDb".
import { chiama } from './ponte.js';
import { $, esc, icona, normale, stato, vaiA } from './comune.js';
import { elencoFilm } from './film.js';
import { elencoSerie } from './serie.js';

/** Titolo già in collezione che corrisponde a un risultato (stesso codice TMDb, o stesso titolo e anno). */
export function giaPresente(r, tipo = 'film', escluso = null) {
  const nomi = [r.titolo, r.titolo_originale].filter(Boolean).map(normale);
  return (tipo === 'serie' ? elencoSerie() : elencoFilm()).find((f) => f.id !== escluso && (
    (r.tmdb_id && f.tmdb_id === r.tmdb_id) ||
    ([f.titolo, f.titolo_originale].some((t) => t && nomi.includes(normale(t))) &&
      (!f.anno || !r.anno || Math.abs(f.anno - r.anno) <= 1))));
}

/**
 * Disegna la ricerca dentro `el`. scegli(film) riceve i dati completi del film scelto.
 * titolo/anno precompilano la ricerca; escluso = id del film che si sta modificando.
 */
export function ricercaTmdb(el, { titolo = '', anno = '', tipo = 'film', escluso = null, scegli }) {
  const serie = tipo === 'serie';
  const apriImpostazioni = () => { el.closest('dialog')?.close(); vaiA('impostazioni'); };
  if (!stato.info.chiave_tmdb) {
    el.innerHTML = `<div class="avviso"><h2>Manca la chiave di TMDb</h2>
      <p>Per cercare film e serie su Internet serve una chiave gratuita. Si inserisce una volta sola.</p>
      <button class="btn primario" data-chiave>${icona('settings')}Apri le Impostazioni</button></div>`;
    $('[data-chiave]', el).addEventListener('click', apriImpostazioni);
    return;
  }
  el.innerHTML = `
    <form class="cerca-tmdb">
      <label class="campo"><span>${serie ? 'Titolo della serie TV' : 'Titolo del film'}</span><input name="titolo" required value="${esc(titolo)}" autocomplete="off" spellcheck="false"></label>
      <label class="campo stretto"><span>Anno (se lo sai)</span><input name="anno" inputmode="numeric" maxlength="4" pattern="[0-9]{4}" title="Quattro cifre, per esempio 1999" value="${esc(anno ?? '')}" autocomplete="off"></label>
      <button class="btn primario">${icona('search')}Cerca</button>
    </form>
    <div class="esiti" aria-live="polite"></div>
    <p class="crediti">Dati e immagini da TMDb. Questo prodotto usa le API di TMDb, ma non è approvato né certificato da TMDb.</p>`;
  const form = $('form', el), esiti = $('.esiti', el);
  const campoTitolo = form.elements.titolo, campoAnno = form.elements.anno;
  let giro = 0, risultati = [];
  const errore = (r) => {
    esiti.innerHTML = `<div class="nessuno">${icona('alert')} ${esc(r.errore)}${r.chiave ? '<br><button class="btn" data-chiave>Apri le Impostazioni</button>' : ''}</div>`;
    $('[data-chiave]', esiti)?.addEventListener('click', apriImpostazioni);
  };
  const attesa = (t) => { esiti.innerHTML = `<p class="caricamento">${t}</p>`; };

  async function cerca() {
    const q = campoTitolo.value.trim();
    if (!q) return;
    const mio = ++giro;
    attesa('Cerco su TMDb…');
    const r = await chiama('cerca_tmdb', q, Number(campoAnno.value) || null, tipo)
      .catch(() => ({ ok: false, errore: 'La ricerca non è riuscita. Riprova.' }));
    if (mio !== giro) return;      // nel frattempo è partita un'altra ricerca
    if (!r.ok) return errore(r);
    risultati = r.dati;
    if (!risultati.length) {
      esiti.innerHTML = `<div class="nessuno">${serie ? 'Nessuna serie trovata' : 'Nessun film trovato'} per «${esc(q)}».<br>Prova con meno parole, senza l'anno o con il titolo originale.</div>`;
      return;
    }
    esiti.innerHTML = `<ul class="risultati-tmdb">${risultati.map((f, i) => {
      const doppio = giaPresente(f, tipo, escluso);
      return `<li><button type="button" class="risultato" data-i="${i}">
        ${f.locandina ? `<img src="${esc(f.locandina)}" alt="" loading="lazy">` : `<span class="senza">${icona(serie ? 'tv' : 'film')}</span>`}
        <span class="testi"><strong>${esc(f.titolo)}${f.anno ? ` <span class="anno">(${f.anno})</span>` : ''}</strong>
          ${f.titolo_originale && f.titolo_originale !== f.titolo ? `<em>${esc(f.titolo_originale)}</em>` : ''}
          ${doppio ? `<span class="gia">${icona('alert')}Ce l'hai già${doppio.posizione ? `: posizione ${esc(doppio.posizione)}` : ''}</span>` : ''}
          <span class="sunto">${esc(f.trama)}</span></span></button></li>`;
    }).join('')}</ul>`;
  }
  form.addEventListener('submit', (e) => { e.preventDefault(); cerca(); });
  esiti.addEventListener('click', async (e) => {
    const b = e.target.closest('.risultato');
    if (!b) return;
    const mio = ++giro, f = risultati[b.dataset.i];
    attesa(serie ? 'Scarico la scheda con tutti gli episodi…' : 'Scarico la scheda del film…');
    const r = await chiama(serie ? 'serie_tmdb' : 'film_tmdb', f.tmdb_id).catch(() => ({ ok: false, errore: 'Lo scaricamento non è riuscito. Riprova.' }));
    if (mio !== giro || !el.isConnected) return;
    if (!r.ok) return errore(r);
    scegli(r.dati);
  });
  campoTitolo.focus();
  if (titolo) cerca();
}
