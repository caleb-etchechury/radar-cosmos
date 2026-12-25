"""Corre en internet cada 3 horas: busca, decide qué vale un aviso y prepara los datos de la app del celular."""
import json, os, sys, time, urllib.request
from datetime import datetime, timedelta, timezone
from pathlib import Path
os.environ['RADAR_NUBE'] = '1'
AQUI = Path(__file__).resolve().parent; sys.path.insert(0, str(AQUI / 'app'))
import ideas, juicio, memoria, radar

SITIO = AQUI / 'sitio'; TEMA = os.environ.get('NTFY_TEMA', '').strip(); URL = os.environ.get('SITIO_URL', '').rstrip('/') + '/'
CENTRO = timezone(timedelta(hours=-6)); DESDE, HASTA = 8, 22  # avisa solo de 8 a. m. a 10 p. m., hora del centro de México


def num(n): return f'{n / 1e6:.1f}'.replace('.0', '') + ' millones' if n >= 1e6 else f'{round(n / 1e3)} mil' if n >= 1e4 else f'{n:,}'
def veces(v): return str(round(v)) if v >= 10 else f'{v:g}'
def hueco(a): e = a['es']; return a['idioma'] == 'en' and e['buscable'] and (not e['mejores'] or e['mejores'][0]['vistas'] < a['vistas'] / 5)
def hace(d): return 'hoy' if d < 1 else 'hace 1 día' if d == 1 else f'hace {d} días'


def manda(titulo, texto, enlace, prioridad=3):
    d = json.dumps(dict(topic=TEMA, title=titulo, message=texto, click=enlace, priority=prioridad)).encode()
    for i in range(3):
        try:
            with urllib.request.urlopen(urllib.request.Request(os.environ.get('NTFY_URL', 'https://ntfy.sh/'), data=d, headers={'Content-Type': 'application/json'}), timeout=15): return True
        except Exception as e: print('aviso falló:', type(e).__name__, getattr(e, 'code', '')); time.sleep(4 * (i + 1) if not os.environ.get('PRUEBA') else 0)
    return False


def decide(r, ya):
    """Lo que vale interrumpirte: video nuevo del rival, o algo reciente que revienta fuera y falta en español."""
    s = [dict(id='r' + a['id'], tipo='rival', v=a['id'], titulo='Órbita subió un video', texto=a['titulo'], peso=1e9) for a in r['duelo']['rival'] if a['dias'] <= 2]
    s += [dict(id='v' + a['id'], tipo='hueco', v=a['id'], titulo='Revienta afuera y falta en español', texto=f"{a['titulo']}\n{veces(a['veces'])} veces lo normal. {num(a['vistas'])} vistas, {hace(a['dias'])}.", peso=a['veces'] * a['vistas'] ** .5)
          for a in r['revientan'] if hueco(a) and a['dias'] <= 14 and a['veces'] >= 4 and a['vistas'] >= 20000]
    return sorted([x for x in s if x['id'] not in ya], key=lambda x: -x['peso'])


def corre(ahora=None):
    ahora = ahora or datetime.now(timezone.utc); r = radar.actualiza(); total = len(json.loads(radar.CANALES.read_text('utf8')))
    if r['canales'] < total * .5: raise RuntimeError(f"Solo respondieron {r['canales']} de {total} canales")
    ya = radar.lee('avisados'); primera = ya is None; ya = ya or {}; cola = radar.lee('cola', []) or []; hist = radar.lee('historial', []) or []; h = ahora.isoformat()
    # si un aviso guardado de la noche ya no revienta o envejeció, igual se manda en la mañana: son pocas horas
    for x in decide(r, ya):
        ya[x['id']] = h
        if not primera: cola.append(dict(x, hora=h)); hist.insert(0, dict(tipo=x['tipo'], v=x['v'], titulo=x['titulo'], texto=x['texto'], hora=h))
    despierto = DESDE <= ahora.astimezone(CENTRO).hour < HASTA; enviados = 0
    if TEMA and primera: manda('Radar ya está vivo', 'Te aviso cuando algo reviente afuera y falte en español, o cuando Órbita suba video.', URL)
    if TEMA and despierto:
        cola.sort(key=lambda x: -x['peso']); resto = []
        for i, x in enumerate(cola[:3]):  # máximo tres por vez; lo demás queda en la app
            if manda(x['titulo'], x['texto'], f"{URL}#v={x['v']}", 4 if x['tipo'] == 'rival' else 3): enviados += 1
            else: resto.append(x)
        cola = resto
    corte = (ahora - timedelta(days=60)).isoformat(); radar.guarda('avisados', {k: v for k, v in ya.items() if v > corte}); radar.guarda('cola', cola[:20]); radar.guarda('historial', hist[:40])
    V = radar.lee('base'); M = juicio.aprende(V); tope = memoria.tope(r['marcador']); dia = ahora.date().isoformat(); juzga = lambda t, sin=(): juicio.juzga(t, V, M, omite=sin, tope=tope)
    for a in r['revientan']: a['hueco'] = hueco(a)
    top, _ = ideas.noticias(r['noticias'], r['por_concepto'], r['temas'], ahora, juzga); F = ideas.frentes(r['revientan'], juzga); R = {a['id']: a for a in r['revientan']}
    c = radar.db()  # se apunta lo recomendado hoy, para revisar después si valió la pena
    with c:
        for L in F.values():
            for x in L[:1]: memoria.anota(c, 'video', dict(x['juicio'], texto=R[x['id']]['titulo']), dia, x['id'], R[x['id']]['vistas'])
        for n in top: memoria.anota(c, 'noticia', n['juicio'], dia, clave='noticia:' + n['enlace'])
        marca = memoria.marcador(c, V)
    c.execute('vacuum'); c.close()
    # la base completa va en renglones cortos: con ella el celular juzga una idea sin servidor
    nombres = sorted({a['canal'] for a in V}); base = [[a['id'], a['titulo'], nombres.index(a['canal']), a['idioma'], a['vistas'], a['dias'], a['veces'], int(bool(a['gancho']))] for a in V]
    d = dict(hora=r['hora'], canales=r['canales'], videos=r['videos'], revientan=r['revientan'], temas=r['temas'], rival=r['duelo']['rival'], noticias=r['noticias'], top=top, frentes=F, historial=hist[:40],
             reglas=juicio.R, nombres=nombres, base=base, marcador=marca, tope=tope, nuevos_canales=r['nuevos_canales'], aviso_descubrir=r['aviso_descubrir'])
    (SITIO / 'datos.json').write_text(json.dumps(d, ensure_ascii=False, separators=(',', ':')), 'utf8')
    print(f"{r['canales']} canales, {len(r['revientan'])} revientan, {enviados} avisos enviados, {len(cola)} en espera, {len(r['fallas'])} fallas"); return d


if __name__ == '__main__': corre()
