// Contador de cliques do Carvalhoz Choice (Cloudflare Pages Functions + KV).
// Precisa de um KV ligado ao projeto com o nome CLIQUES.
const TIPOS = new Set(['ml', 'copy', 'zap']);

export async function onRequestPost({ request, env }) {
  if (!env.CLIQUES) return new Response(null, { status: 204 });
  let b;
  try { b = JSON.parse(await request.text()); } catch { return new Response(null, { status: 400 }); }
  const id = String(b.id || ''), t = String(b.t || '');
  if (!/^\d{1,5}$/.test(id) || !TIPOS.has(t)) return new Response(null, { status: 400 });
  const k = t + ':' + id;
  const n = (parseInt(await env.CLIQUES.get(k), 10) || 0) + 1;
  await env.CLIQUES.put(k, String(n), { metadata: { n } });
  return new Response(null, { status: 204 });
}

export async function onRequestGet({ env }) {
  const h = { 'cache-control': 'no-store' };
  if (!env.CLIQUES) return Response.json({ ok: false }, { headers: h });
  const c = {};
  let cursor;
  do {
    const r = await env.CLIQUES.list({ cursor });
    for (const k of r.keys) c[k.name] = (k.metadata && k.metadata.n) || 0;
    cursor = r.list_complete ? null : r.cursor;
  } while (cursor);
  return Response.json({ ok: true, c }, { headers: h });
}
