// Voto personale nella scheda di un film o di una serie: dieci stelle, si salva con un clic.
import { chiama } from './ponte.js';
import { $, $$, icona, messaggio } from './comune.js';
import { invalida as invalidaFilm } from './film.js';
import { invalida as invalidaSerie } from './serie.js';

/** 0 negli archivi di PerCiGal 2 voleva dire "non votato". */
const contenuto = (voto) => `
  <span class="etichetta" id="l-voto">Il tuo voto</span>
  <div class="stelle" role="group" aria-labelledby="l-voto">${Array.from({ length: 10 }, (_, i) => i + 1).map((n) =>
    `<button type="button" data-voto="${n}" class="${n <= voto ? 'pieno' : ''}" aria-pressed="${n === voto}" aria-label="${n} su 10" title="${n} su 10">${icona('star')}</button>`).join('')}</div>
  ${voto ? `<span class="num">${voto}<small> / 10</small></span><button type="button" class="link" data-voto="">Togli il voto</button>`
         : '<span class="vuoto">Non votato: fai clic su una stella</span>'}`;

export const riquadroVoto = (s) => `<div class="voto" id="voto">${contenuto(s.voto)}</div>`;

export function attivaVoto(tipo, s) {
  const el = $('#voto');
  let salvo = false;
  el.addEventListener('click', async (e) => {
    const b = e.target.closest('[data-voto]');
    if (!b || salvo) return;
    const nuovo = Number(b.dataset.voto) || null, prima = s.voto || null;
    if (nuovo === prima) return;
    salvo = true;
    const r = await chiama(`salva_${tipo}`, s.id, { voto: nuovo }).catch(() => ({ ok: false }));
    salvo = false;
    if (!r.ok) return messaggio('Non sono riuscito a salvare il voto. Riprova.', 'avviso');
    s.voto = nuovo;                  // la stampa della scheda usa gli stessi dati
    (tipo === 'serie' ? invalidaSerie : invalidaFilm)();
    messaggio(!nuovo ? `Voto tolto (era ${prima})` : prima ? `Voto cambiato da ${prima} a ${nuovo}` : `Voto salvato: ${nuovo} su 10`);
    if (!el.isConnected) return;     // nel frattempo è stata cambiata pagina
    el.innerHTML = contenuto(nuovo);
    $$('.stelle button', el)[(nuovo ?? prima) - 1].focus({ preventScroll: true });
  });
}
