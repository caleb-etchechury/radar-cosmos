'use strict';
const $ = i => document.getElementById(i), e = s => String(s ?? '').replace(/[&<>"']/g, c => '&#' + c.charCodeAt(0) + ';');
const num = n => n >= 1e6 ? (n / 1e6).toFixed(1).replace('.0', '') + ' millones' : n >= 1e4 ? Math.round(n / 1e3) + ' mil' : Number(n).toLocaleString('es-MX');
const hace = d => d < 1 ? 'hoy' : d == 1 ? 'hace 1 día' : `hace ${d} días`, vz = v => v >= 10 ? Math.round(v).toLocaleString('es-MX') : v, url = u => /^https:\/\//.test(u || '') ? e(u) : '#';
const TE = { quepasaria: '¿Qué pasaría si?', escalas: 'Escalas', agujeros: 'Agujeros negros', estrellas: 'Estrellas y magnetares', vida: 'Vida', fisica: 'Física y curvatura', planetas: 'Planetas y lunas', misiones: 'Misiones' };
const NA = [['hoy', 'Hoy', 'M12 3a9 9 0 1 0 9 9M12 7.5a4.5 4.5 0 1 0 4.5 4.5M12 12l7.5-7.5'], ['temas', 'Temas', 'M5 20v-7M12 20V5M19 20v-10'], ['orbita', 'Órbita', 'M12 9a3 3 0 1 0 0 6 3 3 0 0 0 0-6M3 15c3 4 14 0 18-6-3-4-14 0-18 6'], ['guardadas', 'Guardadas', 'M6 4h12v16l-6-4-6 4z']];
const lee = (k, d) => { try { return JSON.parse(localStorage[k]) ?? d } catch { return d } }, pon = (k, v) => { try { localStorage[k] = JSON.stringify(v) } catch { } };
let D = null, S = { v: 'hoy', tema: '', idi: 'hueco', n: 10 }, G = lee('guardadas', []), inst = null, zz;
const di = t => { $('m').textContent = t; $('m').classList.add('on'); clearTimeout(zz); zz = setTimeout(() => $('m').classList.remove('on'), 3200) };
const im = i => `<span class="im"><img loading="lazy" src="https://i.ytimg.com/vi/${e(i)}/mqdefault.jpg" alt=""></span>`, grande = i => `<span class="im"><img src="https://i.ytimg.com/vi/${e(i)}/hqdefault.jpg" alt=""></span>`;
const puntos = a => Math.log10(a.vistas) * Math.log(a.veces) / (1 + a.dias / 21), todos = () => [...D.revientan, ...D.rival.filter(a => !D.revientan.some(b => b.id == a.id)), ...G];
const fila = a => `<button data-v="${e(a.id)}">${im(a.id)}<span><b>${e(a.titulo)}</b><small>${a.veces ? `<span class="n">${vz(a.veces)} veces lo normal</span><br>` : ''}${num(a.vistas)} vistas, ${hace(a.dias)}</small></span></button>`;
const lista = () => D.revientan.filter(a => (!S.tema || a.tema == S.tema) && (S.idi == 'es' ? a.idioma == 'es' : S.idi == 'hueco' ? a.hueco : a.idioma != 'es')).sort((a, b) => puntos(b) - puntos(a));
const cab = () => `<header><b>Radar</b><small>Actualizado ${new Date(D.hora).toLocaleString('es-MX', { weekday: 'short', hour: 'numeric', minute: '2-digit' })}</small></header>`;

function avisos() {
  const t = lee('tema'), app = matchMedia('(display-mode:standalone)').matches; if (lee('listo') || (!t && app)) return '';
  if (!t) return inst ? '<div class="av"><h2>Ponlo como app</h2><button class="b a" data-in>Instalar Radar</button></div>' : '';
  return `<div class="av"><h2>Activa tus avisos</h2><p class="s">Son dos pasos y solo se hace una vez.</p><ol><li>Instala la app gratuita de avisos.<br><a class="b" href="https://play.google.com/store/apps/details?id=io.heckel.ntfy" target="_blank" rel="noopener">Abrir Play Store</a></li><li>Conéctala con tu Radar y acepta las notificaciones.<br><a class="b a" href="ntfy://ntfy.sh/${e(t)}?display=Radar">Conectar avisos</a></li></ol><div class="bs">${inst ? '<button class="b" data-in>Instalar Radar como app</button>' : ''}<button class="b" data-listo>Ya quedó</button></div></div>`;
}
const VI = {
  hoy() {
    const L = [...D.revientan].filter(a => a.hueco).sort((a, b) => puntos(b) - puntos(a)), a = L[0], H = D.historial.slice(0, 5);
    return `${a ? `<button class="top" data-v="${e(a.id)}">${grande(a.id)}<span class="tag">Falta en español</span><h1>${e(a.titulo)}</h1><p class="s"><span class="n">${vz(a.veces)} veces lo normal.</span> ${num(a.vistas)} vistas, ${hace(a.dias)}. ${e(a.canal)}</p></button>` : ''}${avisos()}
    ${H.length ? `<section><h2>Últimos avisos</h2><div class="fi">${H.map(h => `<button data-v="${e(h.v)}">${im(h.v)}<span><small class="n">${e(h.titulo)}</small><b>${e(h.texto.split('\n')[0])}</b><small>${new Date(h.hora).toLocaleString('es-MX', { weekday: 'long', hour: 'numeric', minute: '2-digit' })}</small></span></button>`).join('')}</div></section>` : ''}
    <section><h2>Más ideas que faltan aquí</h2><div class="fi">${L.slice(1, 9).map(fila).join('') || '<p class="s">Hoy no hay más.</p>'}</div></section>
    <section><h2>Noticias</h2><div class="sp">${D.noticias.slice(0, 8).map(n => `<a class="no" href="${url(n.enlace)}" target="_blank" rel="noopener"><b>${e(n.titulo)}</b><small>${e(n.fuente)}, ${e(n.fecha)}</small></a>`).join('')}</div></section>`;
  },
  temas() {
    const pc = ([n, r]) => n >= 10 ? r / n * 100 : null, F = Object.keys(TE).filter(k => D.temas[k]).map(k => ({ k, f: pc(D.temas[k].fuera), s: pc(D.temas[k].es) })).sort((a, b) => (b.f ?? -1) - (a.f ?? -1)), mx = Math.max(1, ...F.flatMap(a => [a.f || 0, a.s || 0])), ba = (v, c) => `<p class="${c}">${v == null ? '<em>Muy pocos</em>' : `<u style="width:${v / mx * 100}%"></u>${Math.round(v)}`}</p>`, L = lista();
    return `<h1>¿Qué está reventando?</h1><div class="fl">${[['hueco', 'Faltan en español'], ['en', 'Todo lo de fuera'], ['es', 'En español']].map(([k, t]) => `<button data-idi="${k}" aria-pressed="${S.idi == k}">${t}</button>`).join('')}</div><div class="fl">${[['', 'Todos'], ...Object.entries(TE)].map(([k, t]) => `<button data-tema="${k}" aria-pressed="${S.tema == k}">${t}</button>`).join('')}</div>
    <div class="fi">${L.slice(0, S.n).map(fila).join('') || '<p class="s">No hay videos así con ese filtro.</p>'}</div>${L.length > S.n ? '<div class="bs"><button class="b" data-mas>Ver más</button></div>' : ''}
    <section><h2>Qué temas funcionan</h2><p class="s">De cada 100 videos, cuántos reventaron en 45 días.</p><div class="gr"><div class="le" style="display:flex"><span><i></i>De fuera</span><span class="t"><i></i>En español</span></div>${F.map(a => `<div><span>${TE[a.k]}</span><span>${ba(a.f, '')}${ba(a.s, 't')}</span></div>`).join('')}</div></section>`;
  },
  orbita: () => `<h1>Tu rival: Órbita</h1><p class="s" style="margin-top:8px">Sus videos largos, del más nuevo al más viejo.</p><div class="fi">${D.rival.map(a => `<button data-v="${e(a.id)}">${im(a.id)}<span><b>${e(a.titulo)}</b><small><span class="n">${num(a.vistas)}</span> vistas, ${hace(a.dias)}${a.por_dia != null ? `<br>Gana ${num(a.por_dia)} al día` : ''}${a.mini_cambio ? '<br>Le cambió la miniatura' : ''}${a.titulo_antes ? '<br>Le cambió el título' : ''}</small></span></button>`).join('')}</div>`,
  guardadas: () => `<h1>Tus ideas guardadas</h1>${G.length ? `<div class="fi">${G.map(fila).join('')}</div>` : '<p class="s" style="margin-top:10px">Todavía no guardas ninguna. Abre un video y toca «Guardar».</p>'}<p class="s" style="margin-top:22px">Se guardan solo en este celular.</p>`
};
const encargo = a => `Actúa como estratega de YouTube con mucha experiencia y como guionista de documentales del espacio en español. Este video está funcionando fuera y quiero decidir hoy si hago mi propia versión.

Video: «${a.titulo}» de ${a.canal || 'Órbita'}
https://www.youtube.com/watch?v=${a.id}
${a.veces ? `Tiene ${num(a.vistas)} vistas, ${vz(a.veces)} veces lo normal de su canal, ${hace(a.dias)}.` : `Tiene ${num(a.vistas)} vistas, ${hace(a.dias)}.`}
${a.es?.mejores?.length ? `Lo más parecido que encontré en español: «${a.es.mejores[0].titulo}» de ${a.es.mejores[0].canal}, ${num(a.es.mejores[0].vistas)} vistas.` : ''}

No copies el video: busca un ángulo propio. Investiga en internet y comprueba los datos. Dame:
1. Veredicto honesto: hazlo, cámbiale el ángulo o mejor no, y por qué.
2. Mi ángulo propio en una frase y qué es verdad y qué no.
3. Tres títulos de 60 letras o menos, sin emojis.
4. Dos ideas de miniatura con un solo objeto enorme y 1 a 3 palabras que no repitan el título. Para cada una, un prompt para Gemini en 16:9 y sin texto en la imagen.
5. Los primeros 20 segundos del guion.
6. Fuentes confiables con enlace.`;
function detalle(id) {
  const a = todos().find(x => x.id == id); if (!a) return '<button class="at" data-atras>Volver</button><p>Ese video ya salió de la lista.</p><div class="bs"><a class="b w" target="_blank" rel="noopener" href="https://www.youtube.com/watch?v=' + e(id) + '">Verlo en YouTube</a></div>';
  const m = a.es?.mejores?.[0], g = G.some(x => x.id == id);
  return `<button class="at" data-atras>Volver</button>${grande(a.id)}<h1 style="margin-top:16px;font-size:28px">${e(a.titulo)}</h1><p class="s" style="margin-top:6px">${e(a.canal || 'Órbita')}, ${hace(a.dias)}</p>
  <div class="da"><div><strong>${num(a.vistas)}</strong><small>vistas</small></div><div>${a.veces ? `<strong>${vz(a.veces)}</strong><small>veces lo normal de su canal</small>` : `<strong>${a.por_dia != null ? num(a.por_dia) : 'Pronto'}</strong><small>vistas al día</small>`}</div></div>
  ${a.idioma == 'en' ? `<section><h2>En español</h2><p style="margin-top:6px">${!a.es?.buscable ? 'No pude comparar este tema. Búscalo antes de decidir.' : m ? `Lo más parecido es «${e(m.titulo)}», de ${e(m.canal)}, con ${num(m.vistas)} vistas.` : 'Nada parecido en los canales que reviso.'}</p></section>` : ''}
  <div class="bs"><button class="b a" data-env="${e(id)}" style="flex-basis:100%">Mandar a Claude</button><button class="b w" data-gu="${e(id)}">${g ? 'Quitar' : 'Guardar'}</button><a class="b" target="_blank" rel="noopener" href="https://www.youtube.com/watch?v=${e(id)}">Ver video</a><a class="b" target="_blank" rel="noopener" href="https://www.youtube.com/results?search_query=${encodeURIComponent((a.es?.por?.[0] || a.titulo) + ' español')}">Buscar en español</a></div><p class="s" style="margin-top:14px">«Mandar a Claude» comparte el encargo ya escrito: elige la app de Claude y envíalo.</p>`;
}
function pinta() {
  const v = new URLSearchParams(location.hash.slice(1)).get('v'); $('na').innerHTML = NA.map(([k, t, d]) => `<button data-ir="${k}" ${!v && S.v == k ? 'aria-current="page"' : ''}><svg viewBox="0 0 24 24" aria-hidden="true"><path d="${d}"/></svg>${t}</button>`).join('');
  if (D) $('ma').innerHTML = cab() + (v && /^[\w-]{6,20}$/.test(v) ? detalle(v) : VI[S.v]());
}
let y0 = 0; const quieto = f => { const y = scrollY; f(); scrollTo(0, y) };
document.addEventListener('click', async z => {
  const b = z.target.closest('button'); if (!b) return; const d = b.dataset;
  if (d.ir) { S.v = d.ir; S.n = 10; if (location.hash) history.pushState(null, '', location.pathname); pinta(); scrollTo(0, 0) }
  else if (d.v) { y0 = scrollY; location.hash = 'v=' + d.v }
  else if ('atras' in d) { if (history.state === null && history.length > 1 && y0) history.back(); else { history.replaceState(null, '', location.pathname); pinta(); scrollTo(0, 0) } }
  else if ('idi' in d) { S.idi = d.idi; S.n = 10; quieto(pinta) } else if ('tema' in d) { S.tema = d.tema; S.n = 10; quieto(pinta) } else if ('mas' in d) { S.n += 10; quieto(pinta) }
  else if ('listo' in d) { pon('listo', 1); quieto(pinta) }
  else if ('in' in d && inst) { inst.prompt(); await inst.userChoice; inst = null; quieto(pinta) }
  else if (d.gu) { const a = todos().find(x => x.id == d.gu), i = G.findIndex(x => x.id == d.gu); i < 0 ? G.unshift(a) : G.splice(i, 1); pon('guardadas', G); quieto(pinta); di(i < 0 ? 'Guardada' : 'Quitada') }
  else if (d.env) { const t = encargo(todos().find(x => x.id == d.env)); try { if (navigator.share) return await navigator.share({ text: t }) } catch (x) { if (x.name == 'AbortError') return } try { await navigator.clipboard.writeText(t); di('Encargo copiado. Pégalo en Claude.') } catch { di('No se pudo copiar') } }
});
addEventListener('hashchange', () => { toma(); pinta(); scrollTo(0, location.hash ? 0 : y0); if (!location.hash) y0 = 0 });
addEventListener('popstate', () => { if (!location.hash) pinta() });
addEventListener('beforeinstallprompt', z => { z.preventDefault(); inst = z; if (D) quieto(pinta) });
function toma() { const t = new URLSearchParams(location.hash.slice(1)).get('t'); if (t && /^[\w-]{12,64}$/.test(t)) { pon('tema', t); history.replaceState(null, '', location.pathname) } }
async function trae() { try { const r = await fetch('datos.json'); if (!r.ok) throw 0; const n = await r.json(); if (n.hora != D?.hora) { D = n; quieto(pinta) } } catch { if (!D) $('ma').innerHTML = '<p style="padding:35vh 0;text-align:center">No hay internet y todavía no guardo nada. Inténtalo otra vez.</p>' } }
toma(); pinta(); trae(); document.addEventListener('visibilitychange', () => { if (!document.hidden) trae() });
if ('serviceWorker' in navigator) navigator.serviceWorker.register('sw.js').catch(() => { });
