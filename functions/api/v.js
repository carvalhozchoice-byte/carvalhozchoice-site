// Versão atual do site (resumo do index.html), pra página saber se tem preço novo sem baixar tudo.
export async function onRequestGet({ request, env }) {
  const h = { 'content-type': 'application/json', 'cache-control': 'no-store' };
  try {
    const r = await env.ASSETS.fetch(new Request(new URL('/', request.url)));
    const d = await crypto.subtle.digest('SHA-1', await r.arrayBuffer());
    const v = [...new Uint8Array(d)].slice(0, 8).map(x => x.toString(16).padStart(2, '0')).join('');
    return new Response(JSON.stringify({ v }), { headers: h });
  } catch {
    return new Response(JSON.stringify({ v: null }), { status: 503, headers: h });
  }
}
