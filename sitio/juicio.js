'use strict';
/* El mismo juicio de juicio.py, para que el celular juzgue sin servidor. Las reglas y los textos deben ser iguales: pruebas/parejos.py lo comprueba. */
const Juicio = R => {
  const DESDE = 7, HASTA = 365, MIN_N = 8, MIN_CANALES = 3, X = p => new RegExp(p), largo = t => [...t].length;
  const plano = t => String(t ?? '').toLowerCase().replace(/’/g, "'").normalize('NFD').replace(/\p{M}/gu, ''), palabras = t => plano(t).match(/[a-z0-9]+/g) || [];
  const TEMAS = Object.entries(R.temas).map(([k, p]) => [k, X(p)]), CONCEPTOS = Object.entries(R.conceptos).map(([k, p]) => [k, X(p)]), ANGULOS = R.angulos.map(a => [a.k, a.re.map(X)]);
  const IDIOMAS = Object.entries(R.idiomas).map(([k, v]) => [k, new Set(v.split(' '))]), NOMBRE = { ...Object.fromEntries(R.angulos.map(a => [a.k, a.nombre])), otro: 'Sin ángulo claro' };
  const temas = t => { t = plano(t); return TEMAS.filter(([, r]) => r.test(t)).map(a => a[0]) }, conceptos = t => { t = plano(t); return CONCEPTOS.filter(([, r]) => r.test(t)).map(a => a[0]) }, angulo = t => { t = plano(t); return (ANGULOS.find(([, r]) => r.every(x => x.test(t))) || ['otro'])[0] };
  const mil = n => String(n).replace(/\B(?=(\d{3})+$)/g, ','), num = n => (n >= 1e6 ? (n / 1e6).toFixed(1).replace('.0', '') + ' millones de' : n >= 1e4 ? Math.floor(n / 1e3 + .5) + ' mil' : mil(n)) + ' vistas', vz = v => v >= 10 ? mil(Math.floor(v + .5)) : String(v), cien = x => Math.floor(100 * x + .5);
  const revento = a => !!(a.veces && a.veces >= 2 && a.vistas >= 5000), cuantos = L => L.filter(revento).length, comun = (a, b) => a.some(x => b.includes(x));
  const forma = k => k != 'quepasaria' && k != 'escalas';
  function idioma(t, canal = '?') { if (/[\u0400-\u04ff]/.test(t)) return 'ru'; const w = palabras(t), n = IDIOMAS.map(([k, v]) => [k, w.filter(x => v.has(x)).length]), m = Math.max(...n.map(x => x[1])), g = n.filter(x => x[1] == m).map(x => x[0]); return !m || (g.length > 1 && g.includes(canal)) ? canal : g[0] }
  function fila(a) { const t = temas(a.titulo), m = t.filter(forma); return { ...a, idioma: idioma(a.titulo, a.idioma || '?'), tema: t[0] || 'fuera', materia: m[0] || t[0] || 'fuera', conceptos: conceptos(a.titulo), angulo: angulo(a.titulo) } }
  const cuentan = V => V.filter(a => a.veces != null && a.tema != 'fuera' && a.dias >= DESDE && a.dias <= HASTA && !a.gancho);
  function duda(B, campo, p0) {
    const G = {}; for (const a of B) (G[a[campo]] ??= []).push(a); const g = Object.values(G), N = B.length, d = N ? N - g.reduce((s, x) => s + x.length ** 2, 0) / N : 0, v = p0 * (1 - p0);
    const t = d > 0 ? (g.reduce((s, x) => s + x.length * (cuantos(x) / x.length - p0) ** 2, 0) - (g.length - 1) * v) / d : 0; return t > 0 ? Math.min(400, Math.max(20, v / t)) : 400;
  }
  const tasa = (L, base, k) => (cuantos(L) + k * base) / (L.length + k);
  function aprende(V) { const B = cuentan(V), p0 = B.length ? cuantos(B) / B.length : 0; return { B, p0, kt: duda(B, 'materia', p0), ka: duda(B, 'angulo', p0) } }
  function estima(M, cs, te, an) {
    const { B, p0 } = M, t = B.filter(a => a.materia == te), c = cs.length ? B.filter(a => comun(cs, a.conceptos)) : t, pt = tasa(t, p0, M.kt), pc = cs.length ? tasa(c, pt, M.kt) : pt, pa = an != 'otro' ? tasa(B.filter(a => a.angulo == an), p0, M.ka) : p0, x = c.filter(a => a.angulo == an);
    return { p: p0 ? tasa(x, Math.min(.9, pc * pa / p0), M.ka) : 0, pc, pa, tema: c, juntos: x };
  }
  const VACIAS = new Set(R.vacias), COSAS = new Set(R.cosas), UNION = new Set(R.union), [HALLAZGO, GIRO, EXAGERA, SOLO_TEMA, TENSION, SUSTANTIVO] = ['hallazgo', 'giro', 'exagera', 'solo_tema', 'tension', 'sustantivo'].map(k => X(R[k]));
  const VEREDICTO = { hazla: 'Hazla', angulo: 'Cámbiale el ángulo', no: 'No la hagas', nose: 'No sé, faltan datos' }, PAQUETE = { no_asi: 'No lo uses así', corrige: 'Corrígelo antes', duda: 'No puedo juzgarlo completo', pasa: 'Pasa la revisión rápida' };
  const singulares = w => [w, ...(w.length > 3 && w.endsWith('s') ? [w.slice(0, -1)] : []), ...(w.length > 4 && w.endsWith('es') ? [w.slice(0, -2)] : [])], raiz = w => w.length > 4 ? w.replace(/(es|s)$/, '') : w;
  const utiles = t => palabras(t).filter(w => !UNION.has(w) && !VACIAS.has(w) && w.length > 2), cosas = t => palabras(t).filter(w => singulares(w).some(x => COSAS.has(x)) && !VACIAS.has(w)), nombra = t => !!(cosas(t).length || conceptos(t).length || temas(t).some(forma));
  const es_precedente = a => a.veces != null && a.veces >= 5 && a.vistas >= 20000, cmp = (a, b) => a < b ? -1 : a > b ? 1 : 0, porVistas = (a, b) => b.vistas - a.vistas || cmp(a.id, b.id), canales = L => new Set(L.map(a => a.canal)).size;
  function parecidos(t, V) {
    const cs = conceptos(t), an = angulo(t), w = new Set(utiles(t).map(raiz)), s = [];
    for (const a of V) { if (a.tema == 'fuera') continue; const c = cs.filter(k => a.conceptos.includes(k)).length, p = [...new Set(utiles(a.titulo).map(raiz))].filter(x => w.has(x)).length; if (c || p >= 2) s.push([3 * c + p + (an != 'otro' && a.angulo == an ? 2 : 0), a]) }
    return s.sort((x, y) => y[0] - x[0] || porVistas(x[1], y[1])).map(x => x[1]);
  }
  function juzga(texto, V, M, tope = 'media') {
    M ||= aprende(V); const p0 = M.p0, normal = cien(p0), an = angulo(texto), t0 = temas(texto), te = t0.filter(forma)[0] || t0[0] || null; let cs = conceptos(texto); const c2 = cs.filter(c => !R.generales.includes(c)); if (c2.length) cs = c2; const hay = cs.length > 0;
    const mismo = V.filter(a => hay ? comun(cs, a.conceptos) : te && a.materia == te), z = estima(M, cs, te, an), S = z.tema, J = z.juntos, nc = canales(S), de = hay ? cs.slice(0, 2).join(' y ') : 'este tema';
    const pre = an != 'otro' && an != 'charla' ? mismo.filter(a => es_precedente(a) && a.angulo == an).sort(porVistas) : [], pc = canales(pre), esp = mismo.filter(a => a.idioma == 'es' && a.angulo == an && a.vistas >= 20000).sort(porVistas), lleno = hay && canales(esp.filter(a => a.vistas >= 50000)) >= 2, T = [];
    for (const k of [...ANGULOS.map(a => a[0]), 'otro']) { const L = S.filter(a => a.angulo == k), P = mismo.filter(a => a.angulo == k && es_precedente(a)).sort(porVistas); if (L.length || P.length) T.push({ k, nombre: NOMBRE[k], n: L.length, r: cuantos(L), canales: canales(L), prueba: P[0]?.id ?? null, pruebas: canales(P) }) }
    T.sort((a, b) => b.pruebas - a.pruebas || b.r - a.r || b.n - a.n || cmp(a.k, b.k)); const otro = hay ? T.find(t => t.pruebas && ![an, 'otro', 'charla', 'explica'].includes(t.k)) : null, ej = otro && mismo.find(a => a.id == otro.prueba);
    const n = S.length, r = cuantos(S), nj = J.length, rj = cuantos(J), poco = n < MIN_N || nc < MIN_CANALES;
    const v = an == 'charla' ? 'no' : !te && !hay ? 'nose' : lleno ? 'angulo' : pre.length && (hay || (pc >= 3 && rj >= p0 * nj)) ? 'hazla' : otro && (an == 'otro' || an == 'explica') ? 'angulo' : !poco && !T.some(t => t.pruebas) && r / n <= .6 * p0 && (an == 'otro' || an == 'explica' || nj >= 3) ? 'no' : 'nose';
    let seg = (v == 'hazla' && pc >= 2 && rj * 2 >= nj) || (v == 'no' && n >= 20) || (v == 'angulo' && lleno) ? 'media' : 'baja'; if (tope == 'alta' && seg == 'media' && pc >= 3) seg = 'alta';
    const q = [], casos = n => `${n} video${n == 1 ? '' : 's'}`, rev = n => !n ? 'ninguno reventó' : n == 1 ? 'reventó 1' : `reventaron ${n}`;
    if (an == 'charla') q.push('Es una transmisión, una plática o un video para relajarse, no una historia.');
    if (pre.length && (hay || v == 'hazla')) q.push(`${hay ? 'Ya funcionó' : 'No es el mismo asunto, pero con este tema y ángulo ya funcionó'}: «${pre[0].titulo}» hizo ${num(pre[0].vistas)}, ${vz(pre[0].veces)} veces lo normal de su canal.` + (pc > 1 ? ` Hay ${pre.length} casos así en ${pc} canales.` : ' Es un solo canal: pudo ser suerte.'));
    if (lleno) q.push(`En español ya hay varios fuertes con este mismo ángulo. El más visto tiene ${num(esp[0].vistas)}.`);
    if (v == 'angulo' && !lleno) q.push(`Con ${de}, el ángulo que sí tiene pruebas es «${otro.nombre}»: «${ej.titulo}» hizo ${num(ej.vistas)}, ${vz(ej.veces)} veces lo normal de su canal.`);
    if (an == 'otro' && v != 'nose') q.push('No le encuentro un ángulo claro: dice el tema, pero no qué pasó ni qué pregunta contesta.');
    if (nj && an != 'otro') q.push(`${pre.length && pre[0].gancho ? 'Sin contar ese, con' : 'Con'} ${de} y el ángulo «${NOMBRE[an]}» hay ${casos(nj)}: ${rev(rj)}.` + (nj < MIN_N ? ' Son muy pocos para sacar una regla.' : ''));
    if (n) q.push(`Sobre ${de} hay ${casos(n)} de ${nc} ${nc == 1 ? 'canal' : 'canales'}: ${rev(r)}. Lo normal es ${normal} de cada 100.`);
    if (!te && !hay) q.push('No reconozco de qué trata. Escríbela con el nombre del planeta, la nave o la cosa.'); else if (!n && !pre.length) q.push(`No hay suficientes datos sobre ${de} en los canales que reviso.`); else if (v == 'nose') q.push(poco || nj < MIN_N ? 'No hay suficientes datos para decir que sí o que no.' : 'Los números salen parecidos a los de cualquier video: no alcanzan para decidir.');
    const peor = an != 'otro' ? mismo.filter(a => a.angulo == an && a.veces != null && a.veces < 1 && a.dias >= DESDE).sort((a, b) => a.veces - b.veces || cmp(a.id, b.id))[0] : null;
    const contra = v == 'hazla' && peor ? `El mismo ángulo también falló: «${peor.titulo}» hizo ${num(peor.vistas)}, menos de lo normal de su canal.` : v == 'hazla' && pc < 2 ? 'La prueba viene de un solo canal. Un video puede reventar por la miniatura, la fecha o la suerte.' : v == 'angulo' && lleno ? `Llegas tarde: el espacio ya lo tiene «${esp[0].titulo}».` : v == 'angulo' ? 'Con el tema solo, nadie sabe por qué debería entrar a tu video.' : v == 'no' ? 'Que otros hayan fallado no prueba que tu versión falle.' : v == 'nose' ? 'Sin casos parecidos, hacerla es apostar tiempo de producción a ciegas.' : 'Lo que le funcionó a otros canales no garantiza que le funcione a uno chico.';
    const cambiaria = v == 'hazla' ? 'Ver dos videos más, de otros canales, con este ángulo y por debajo de lo normal.' : v == 'no' || v == 'nose' ? 'Encontrar un caso en otro canal con este mismo asunto y ángulo que haya hecho 5 veces lo normal.' : lleno ? 'Que me muestres qué dice tu video que no digan los que ya existen.' : 'Que el título diga qué pasó o qué consecuencia tuvo, no solo el tema.';
    const falla = { giro: 'Que el video cuente el hallazgo y deje la consecuencia para el final. La gente entra por las dos.', misterio: 'Que el misterio no se conteste o se conteste con «no se sabe» hasta el final.', nave: 'Salir tarde: estos temas se enfrían en días.', peligro: 'Exagerar el peligro. Si el video lo desmiente, la gente se va.', quepasaria: 'Repetir los mismos pasos que ya hicieron otros canales.', escala: 'Que sea una tabla de tamaños sin una pregunta que lleve al final.', hallazgo: 'Quedarse en la noticia, sin decir por qué importa.' }[an] || 'Que se quede en explicación general y no se note qué tiene de nuevo.';
    const ne = mismo.filter(a => a.idioma == 'es').length, sabe = te || hay, competencia = (esp.length ? `En español hay ${casos(esp.length)} con este mismo ángulo y 20 mil vistas o más. El mayor es «${esp[0].titulo}», con ${num(esp[0].vistas)}.` : ne ? `En español encontré ${casos(ne)} sobre ${de}, pero ninguno con este ángulo y 20 mil vistas.` : sabe ? `No encontré videos en español sobre ${de}.` : 'No puedo comparar sin saber de qué trata.') + (sabe ? ' Solo reviso algunos canales: búscalo también en YouTube.' : '');
    return { texto, veredicto: v, dice: VEREDICTO[v], seguridad: seg, tema: te, conceptos: cs, angulo: an, angulo_nombre: NOMBRE[an], razones: q.slice(0, 3), contra, cambiaria, falla, competencia, angulos: T, n, r, nj, rj, normal, p: Math.round(z.p * 1e4) / 1e4,
      medido: [`${casos(n)} del mismo asunto y ${nj} con el mismo ángulo.`, `${casos(pre.length)} con prueba fuerte: 5 veces lo normal y 20 mil vistas.`, 'La competencia en español de los canales que reviso.'], opinion: ['Qué ángulo tiene tu idea: lo decido por palabras y puedo equivocarme.', 'Que a ti te vaya parecido. Eso no se puede medir antes.', ...(v == 'angulo' && !lleno ? ['Cambiar de ángulo es consejo mío: en mis pruebas, los videos sin ángulo claro no salieron peor que los demás.'] : [])], parecidos: parecidos(texto, V).slice(0, 5).map(a => a.id), otro: otro ? otro.k : null };
  }
  function revisa(idea, titulo, mini, V) {
    [idea, titulo, mini] = [idea, titulo || idea, mini].map(x => String(x ?? '').trim()); const C = [], todo = titulo + ' ' + mini, pon = (k, estado, por, cambio = '') => C.push({ k, nombre: R.rubrica.find(x => x.k == k).nombre, estado, por, cambio });
    const wm = palabras(mini), um = utiles(mini), rt = new Set(utiles(titulo).map(raiz)), sirve = [...cosas(idea), ...cosas(titulo)].find(w => !rt.has(raiz(w))), letra = sirve && ((idea + ' ' + titulo).match(/[\p{L}\p{N}_]+/gu).find(m => plano(m) == sirve) || sirve).toUpperCase();
    const pregunta = /posible|podria|quiza|\bpista|senal|\bsi\b|\?/.test(plano(idea + ' ' + titulo)), prop = letra ? (pregunta ? `«¿${letra}?»` : `«${letra}»`) : '';
    if (!wm.length) pon('sola', 'nose', 'No escribiste el texto de la miniatura.', 'Escríbelo para poder revisarlo.');
    else if (nombra(mini)) pon('sola', 'bien', `Nombra algo concreto: «${mini}».`);
    else if (um.some(w => SUSTANTIVO.test(w) && w.length > 5)) pon('sola', 'nose', 'No puedo juzgar esto: no conozco esas palabras.', 'Enséñale solo la miniatura a alguien y pregúntale de qué trata.');
    else pon('sola', 'falla', `En «${mini}» no reconozco de qué cosa habla. Sin el título, la reacción es «¿qué cosa?».`, prop ? `Pon la cosa en la miniatura. Por ejemplo ${prop}: sale de tu idea y no repite el título.` : 'Pon en la miniatura el nombre de la cosa que se ve, y quítalo del título.');
    const an = angulo(titulo), p = plano(todo), pt = plano(titulo), flojo = ['otro', 'explica', 'charla'].includes(an);
    if (!nombra(todo)) pon('curiosidad', 'falla', 'Hay misterio, pero no dice sobre qué.', 'Di en el título de qué planeta, nave o cosa hablas.');
    else if (SOLO_TEMA.test(pt) || utiles(titulo).length < 2) pon('curiosidad', 'falla', 'Es un tema, no una pregunta. No dice qué pasó ni qué voy a descubrir.', 'Cambia el tema por un hecho: qué encontraron, qué falló o qué cambió.');
    else if (TENSION.test(p) || HALLAZGO.test(p) || GIRO.test(p) || !flojo) pon('curiosidad', 'bien', 'Hay algo concreto que contestar' + (flojo ? '.' : `: ${NOMBRE[an].toLowerCase()}.`));
    else pon('curiosidad', 'nose', 'No puedo juzgar esto: no detecto cuál es la pregunta.', 'Escribe en una frase la pregunta que el video contesta. Si no sale, falta ángulo.');
    const rep = um.find(w => rt.has(raiz(w)));
    if (!wm.length) pon('completan', 'nose', 'Falta el texto de la miniatura.');
    else if (rep) pon('completan', 'falla', `Los dos dicen «${rep}». La miniatura gasta espacio repitiendo.`, `Quita «${rep}» de uno de los dos.` + (prop ? ` La miniatura podría decir ${prop}.` : ''));
    else if (C[0].estado != 'bien') pon('completan', 'nose', 'No se repiten, pero no sé si se completan mientras la miniatura no nombre algo.');
    else pon('completan', 'bien', 'No se repiten: cada uno dice algo distinto.');
    const ex = p.match(EXAGERA), nums = todo.match(/\d[\d.,]*/g);
    if (ex) pon('verdad', 'falla', `Promete de más: «${ex[0]}».`, 'Di solo lo que está comprobado. Si es una posibilidad, dilo como posibilidad.');
    else { const q = [...(HALLAZGO.test(pt) ? ['que el hallazgo es real y quién lo publicó'] : []), ...(GIRO.test(pt) ? ['que la consecuencia sí pasó y por eso'] : []), ...(nums ? [`el número ${nums[0]}`] : [])]; pon('verdad', 'pendiente', 'Radar no puede comprobar hechos. Falta revisar ' + (q.length ? q.join(', ') : 'cada afirmación con su fuente') + ', y que el video lo muestre en el primer minuto.', 'Busca la fuente original antes de producir.') }
    const cs = conceptos(titulo + ' ' + idea), E = V.filter(a => a.idioma == 'es' && a.tema != 'fuera'); let igual = null, cerca = -1;
    for (const a of E) { const x = new Set(utiles(a.titulo).map(raiz)), i = [...x].filter(w => rt.has(w)).length, j = i / Math.max(1, x.size + rt.size - i); if (j > cerca || (j == cerca && a.id > igual.id)) { igual = a; cerca = j } }
    const mm = an == 'otro' ? [] : E.filter(a => comun(cs, a.conceptos) && a.angulo == an && a.vistas >= 20000).sort(porVistas);
    if (igual && cerca >= .5) pon('distinta', 'falla', `Es casi igual a «${igual.titulo}», de ${igual.canal}.`, 'Cambia el hecho principal del título, no solo las palabras.');
    else if (!cs.length) pon('distinta', 'nose', 'No puedo juzgar esto: no reconozco el asunto para compararlo.', 'Búscalo en YouTube en español.');
    else if (mm.length) pon('distinta', 'nose', `Ya hay ${mm.length} en español con el mismo asunto y ángulo. El mayor: «${mm[0].titulo}», con ${num(mm[0].vistas)}.`, 'Míralo y escribe qué dice tu video que ese no diga.');
    else pon('distinta', 'bien', 'No encontré uno en español con el mismo asunto y ángulo. Solo reviso algunos canales.');
    const m = [...titulo.matchAll(/[\p{L}\p{N}_]+/gu)].find(m => nombra(m[0])), d = m ? largo(titulo.slice(0, m.index)) : null, lt = largo(titulo), mal = [];
    if (wm.length > 4) mal.push([`la miniatura tiene ${wm.length} palabras`, 'Déjala en 4 palabras o menos.']); else if (largo(mini) > 24) mal.push(['el texto de la miniatura es largo', 'Usa palabras más cortas.']);
    if (lt > 60) mal.push([`el título tiene ${lt} letras y se corta`, 'Bájalo a 60 letras o menos.']); else if (d != null && d > 40) mal.push(['lo importante del título queda al final', 'Pon el nombre de la cosa en las primeras 45 letras.']);
    if (mal.length) pon('celular', 'falla', mal[0][0][0].toUpperCase() + mal[0][0].slice(1) + (mal[1] ? ` y ${mal[1][0]}` : '') + '.', mal.map(m => m[1]).join(' ')); else if (!wm.length) pon('celular', 'nose', 'Falta el texto de la miniatura.'); else pon('celular', 'bien', `Miniatura de ${wm.length} ${wm.length == 1 ? 'palabra' : 'palabras'} y título de ${lt} letras.`);
    const F = Object.fromEntries(C.filter(c => c.estado == 'falla').map(c => [c.k, c])), dudas = C.filter(c => c.estado == 'nose' && (c.k == 'sola' || c.k == 'curiosidad')), k = ['sola', 'verdad', 'curiosidad', 'completan', 'celular', 'distinta'].find(k => F[k]), v = F.sola || F.verdad ? 'no_asi' : k ? 'corrige' : dudas.length ? 'duda' : 'pasa', peor = F[k] || dudas[0] || null;
    return { veredicto: v, dice: PAQUETE[v], peor: peor ? peor.nombre : null, por: peor ? peor.por : 'No le encontré fallas que se puedan revisar con reglas. Eso no es una aprobación: falta comprobar los datos y la revisión a fondo.', cambio: peor ? peor.cambio : 'Pásalo a la revisión a fondo con Claude.', puntos: C,
      contra: peor ? peor.por : 'No encontré una falla con reglas, pero las reglas no entienden el sentido. Puede sonar plano o raro y yo no lo noto.', cambiaria: 'Enseñar solo la miniatura, tres segundos, a tres personas. Lo que digan ellas pesa más que esta revisión.' };
  }
  return { fila, aprende, estima, juzga, revisa, revento, NOMBRE, VEREDICTO, PAQUETE, num, vz };
};
if (typeof module != 'undefined') module.exports = Juicio;
