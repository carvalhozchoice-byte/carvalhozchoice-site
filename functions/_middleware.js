// 20/12: põe na página a versão do index.html que ela é (mesmo resumo do /api/v).
// Assim o app instalado sabe que está velho mesmo quando abriu de um cache antigo.
export async function onRequest({ request, next }) {
  const res = await next();
  const ct = res.headers.get('content-type') || '';
  if (request.method !== 'GET' || res.status !== 200 || !ct.includes('text/html')) return res;
  const u = new URL(request.url);
  if (u.pathname !== '/' && u.pathname !== '/index.html') return res;
  const buf = await res.arrayBuffer();
  const d = await crypto.subtle.digest('SHA-1', buf);
  const v = [...new Uint8Array(d)].slice(0, 8).map(x => x.toString(16).padStart(2, '0')).join('');
  let html = new TextDecoder().decode(buf);
  // média de outras lojas automática (tools/media.py grava dados/medias.json no GitHub 4 vezes por dia, sem novo deploy)
  let vm = '';
  try {
    const r = await fetch('https://raw.githubusercontent.com/carvalhozchoice-byte/carvalhozchoice-site/main/dados/medias.json', { cf: { cacheTtl: 300, cacheEverything: true } });
    if (r.ok) { const t = await r.text(); JSON.parse(t); vm = '<script>window.CC_VMED=' + t.replace(/</g, '\\u003c') + '</script>'; }
  } catch (e) {}
  html = html.replace('<head>', '<head><meta name="cc-v" content="' + v + '">' + vm);
  const h = new Headers(res.headers);
  h.delete('content-length');
  h.set('cache-control', 'no-cache');
  return new Response(html, { status: res.status, headers: h });
}
