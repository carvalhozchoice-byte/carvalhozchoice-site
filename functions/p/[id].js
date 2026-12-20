// Link de produto com prévia (foto, nome e preço) pro WhatsApp, Instagram e Google.
// carvalhozchoice.pages.dev/p/123 mostra a prévia pros robôs e leva a pessoa pra /#/p/123.
const MLI = /^\d+-ML[ABU]\d+_\d+$/;
const esc = s => String(s == null ? '' : s).replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
const val = v => parseFloat(String(v || '').replace(/\./g, '').replace(',', '.')) || 0;

// Acha o objeto do produto dentro de "const P=[...]" sem ler o catálogo inteiro.
function findP(html, id) {
  const i = html.search(new RegExp('\\{"id": ?"' + id + '"'));
  if (i < 0) return null;
  let depth = 0, inStr = false;
  for (let j = i; j < html.length; j++) {
    const c = html[j];
    if (inStr) { if (c === '\\') j++; else if (c === '"') inStr = false; continue; }
    if (c === '"') inStr = true;
    else if (c === '{') depth++;
    else if (c === '}' && --depth === 0) { try { return JSON.parse(html.slice(i, j + 1)); } catch { return null; } }
  }
  return null;
}

export async function onRequestGet({ params, request, env }) {
  const id = String(params.id || '').replace(/[^0-9]/g, '').slice(0, 5);
  const origin = new URL(request.url).origin;
  if (!id) return Response.redirect(origin + '/', 302);
  const go = '/#/p/' + id;
  let p = null, html = '';
  try { html = await (await env.ASSETS.fetch(new Request(origin + '/'))).text(); p = findP(html, id); } catch {}
  if (!p) return Response.redirect(origin + go, 302);

  const k = p.img || '';
  let image = origin + '/img/og.jpg';
  if (MLI.test(k)) image = 'https://http2.mlstatic.com/D_NQ_NP_2X_' + k + '-F.jpg';
  else if (k) { const m = html.match(new RegExp('"' + k.replace(/[^\w-]/g, '') + '": ?"(\\w+)"')); image = origin + '/img/' + k + '.' + (m ? m[1] : 'jpg'); }

  const mv = p.vmed && p.vmed.v ? val(p.vmed.v) : 0; /* 20/12: só média de outras lojas */
  const o = mv > val(p.price) ? Math.round((1 - val(p.price) / mv) * 100) : 0;
  const title = p.name + ' · R$ ' + p.price + (o ? ' (-' + o + '%)' : '');
  const pitch = String(p.pitch || 'Oferta garimpada no Mercado Livre pelo Carvalhoz Choice.').replace(/^./, c => c.toUpperCase()).replace(/([.!?]\s+)(\p{Ll})/gu, (m, x, y) => x + y.toUpperCase());
  const desc = (o && !/R\$/.test(pitch) ? 'Por R$ ' + p.price + ', em outras lojas uns R$ ' + p.vmed.v + '. ' : '') + pitch.replace(/\bde R\$ ?[\d.]+(,\d{2})? por R\$ ?([\d.]+(,\d{2})?)/gi, 'por R$ $2');
  const url = origin + '/p/' + id;

  const page = `<!doctype html><html lang="pt-BR"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>${esc(title)}</title>
<meta name="description" content="${esc(desc)}">
<link rel="canonical" href="${esc(url)}">
<meta property="og:type" content="product">
<meta property="og:site_name" content="Carvalhoz Choice">
<meta property="og:title" content="${esc(title)}">
<meta property="og:description" content="${esc(desc)}">
<meta property="og:image" content="${esc(image)}">
<meta property="og:url" content="${esc(url)}">
<meta property="og:locale" content="pt_BR">
<meta property="product:price:amount" content="${val(p.price).toFixed(2)}">
<meta property="product:price:currency" content="BRL">
<meta name="twitter:card" content="summary_large_image">
<meta name="twitter:title" content="${esc(title)}">
<meta name="twitter:description" content="${esc(desc)}">
<meta name="twitter:image" content="${esc(image)}">
<script>location.replace(${JSON.stringify(go)})</script>
</head><body style="font-family:system-ui,sans-serif;padding:24px">
<p><a href="${esc(go)}">${esc(p.name)} · R$ ${esc(p.price)}</a></p>
</body></html>`;
  return new Response(page, { headers: { 'content-type': 'text/html; charset=utf-8', 'cache-control': 'public, max-age=600' } });
}
