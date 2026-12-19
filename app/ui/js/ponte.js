// Chiamate al Python: nella finestra usa window.pywebview.api,
// nel browser di sviluppo (python -m bobina.sviluppo) usa POST /api/<metodo>.

const pronto = new Promise((risolvi) => {
  if (window.pywebview?.api) return risolvi('finestra');
  window.addEventListener('pywebviewready', () => risolvi('finestra'), { once: true });
  // nessun pywebview dopo un attimo: siamo nel browser di sviluppo
  setTimeout(() => risolvi(window.pywebview?.api ? 'finestra' : 'http'), 400);
});

export async function chiama(metodo, ...argomenti) {
  const modo = await pronto;
  if (modo === 'finestra') return window.pywebview.api[metodo](...argomenti);
  const r = await fetch(`/api/${metodo}`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(argomenti),
  });
  if (!r.ok) throw new Error(`${metodo}: ${r.status}`);
  return r.json();
}
