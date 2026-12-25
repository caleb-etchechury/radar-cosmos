"""Busca videos que superan lo normal de su canal y noticias. Solo fuentes públicas RSS: gratis y sin clave."""
import hashlib, html, io, json, os, re, sqlite3, statistics as st, urllib.request, xml.etree.ElementTree as ET
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
from pathlib import Path
from PIL import Image, ImageFilter, ImageStat
import descubre, juicio, memoria

BASE = Path(__file__).resolve().parent.parent
DATOS = Path(os.environ.get('RADAR_DATOS') or BASE / 'datos')
CANALES = BASE / 'radar' / 'canales.json'; RIVALES = BASE / 'radar' / 'rivales.json'
UA = {'User-Agent': 'Mozilla/5.0 RSS reader'}
NOTICIAS = [('NASA', 'https://www.nasa.gov/feed/'), ('ESA', 'https://www.esa.int/rssfeed/Our_Activities/Space_Science'),
            ('Space.com', 'https://www.space.com/feeds/all'), ('Phys.org', 'https://phys.org/rss-feed/space-news/'),
            ('Phys.org Física', 'https://phys.org/rss-feed/physics-news/')]

AMPLIOS = set(juicio.R['amplios']); temas, conceptos = juicio.temas, juicio.conceptos  # las reglas viven en reglas.json


def baja(u, n=8_000_000):
    with urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=15) as r:
        return r.read(n)


def db():
    DATOS.mkdir(exist_ok=True)
    c = sqlite3.connect(DATOS / 'radar.sqlite', timeout=20)
    c.executescript('''create table if not exists foto(dia text,id text,canal text,titulo text,vistas int,hora text,primary key(dia,id));
    create table if not exists guardado(clave text primary key,valor text);''')
    memoria.prepara(c)
    return c


def guarda(k, v):
    c = db()
    with c: c.execute('replace into guardado values(?,?)', (k, json.dumps(v, ensure_ascii=False)))
    c.close()


def lee(k, d=None):
    c = db(); r = c.execute('select valor from guardado where clave=?', (k,)).fetchone(); c.close()
    return json.loads(r[0]) if r else d


def canal(c):
    try: x = baja('https://www.youtube.com/feeds/videos.xml?channel_id=' + c['id']).decode('utf8')
    except Exception as e: return c, [], str(e)
    r, hoy = [], datetime.now(timezone.utc); nombre = c.get('nombre') or html.unescape((re.search(r'<name>(.*?)</name>', x) or ['', 'Sin nombre'])[1])
    for e in x.split('<entry>')[1:]:
        try:
            if '/shorts/' in e: continue
            g = lambda p: re.search(p, e).group(1)
            f = datetime.fromisoformat(g(r'<published>(.*?)</published>'))
            r.append(dict(id=g(r'<yt:videoId>([\w-]+)<'), titulo=html.unescape(g(r'<media:title>(.*?)</media:title>')), vistas=int(g(r'views="(\d+)"')), fecha=f.date().isoformat(), pub=f.isoformat(), dias=(hoy - f).days, canal=nombre))
        except AttributeError: continue
    return c, r, None


def noticias():
    def una(f):
        n, u = f
        try: raiz = ET.fromstring(baja(u))
        except Exception as e: return [], (n, str(e))
        s = []
        for i in raiz.iter('item'):
            t = html.unescape((i.findtext('title') or '').strip()); d = re.sub('<[^>]+>', '', html.unescape(i.findtext('description') or '')).strip()
            enlace = (i.findtext('link') or '').strip()
            try: f = parsedate_to_datetime(i.findtext('pubDate')).date().isoformat()
            except Exception: f = ''
            k = temas(t)
            if k and enlace.startswith('https://') and not re.search(r'mid-credits|\bmovie|box office|\bdeals?\b|streaming|lego|season \d|episode|trailer|telescope deal|best .* 20\d\d', t, re.I):
                s.append(dict(fuente=n, titulo=t, resumen=d[:260], enlace=enlace, fecha=f, tema=k[0], conceptos=conceptos(t)))
        return s[:14], None
    s, f = [], []
    with ThreadPoolExecutor(5) as p:
        for a, e in p.map(una, NOTICIAS):
            s += a
            if e: f.append(e)
    return sorted(s, key=lambda a: a['fecha'], reverse=True), f


def mide(im):
    """Medidas simples a tamaño de Sugeridos. Describen la imagen; no predicen clics."""
    im = im.convert('RGB').resize((168, 94), Image.LANCZOS); g = im.convert('L')
    b = g.filter(ImageFilter.FIND_EDGES).crop((1, 1, 167, 93)); es = b.crop((128, 74, 166, 92))
    return dict(brillo=round(ImageStat.Stat(g).mean[0] / 2.55), contraste=round(ImageStat.Stat(g).stddev[0], 1), detalle=round(ImageStat.Stat(b).mean[0], 1),
                color=round(ImageStat.Stat(im.convert('HSV')).mean[1] / 2.55), esquina=round(ImageStat.Stat(es).mean[0] / max(ImageStat.Stat(b).mean[0], 1), 2))


def referencias(v):
    """Mide miniaturas de videos que reventaron, para comparar. Guarda solo las medidas, no las imágenes."""
    def una(a):
        try: return dict(id=a['id'], **mide(Image.open(io.BytesIO(baja(f"https://i.ytimg.com/vi/{a['id']}/mqdefault.jpg")))))
        except Exception: return None
    with ThreadPoolExecutor(8) as p: return [r for r in p.map(una, v) if r]


def mide_canal(c, v):
    """Cuántas veces superó cada video lo normal de su canal: la mitad de sus otros largos hizo más, la mitad menos."""
    for a in v:
        o = [b['vistas'] for b in v if b is not a and b['dias'] >= 3]; m = int(st.median(o)) if len(o) >= 5 else None
        a.update(juicio.fila(dict(a, idioma=c['idioma'])), mediana=m, n=len(o), veces=round(a['vistas'] / max(m, 1), 1) if m is not None else None)


def actualiza():
    hoy = datetime.now(timezone.utc); dia = hoy.date().isoformat(); V, fallas = [], []; fijos = json.loads(CANALES.read_text('utf8')); R = json.loads(RIVALES.read_text('utf8')); D0 = lee('descubiertos', {}) or {}
    with ThreadPoolExecutor(10) as p:
        for c, v, err in p.map(canal, fijos + [dict(id=i, nombre=d['nombre'], idioma=d['idioma']) for i, d in D0.items()]):
            if err: fallas.append([c['nombre'], err]); continue
            mide_canal(c, v); V += [dict(a, gancho=True) if a['id'] == D0.get(c['id'], {}).get('gancho') else a for a in v]
    if not V: raise RuntimeError('No se pudo leer ningún canal. Revisa tu internet.')
    # canales nuevos fuera de la lista: entran desde esta misma búsqueda
    omitir = R.get('omitir') or ([descubre.huella(R['propio'])] if R.get('propio') else []); D, aviso = descubre.corre(V, lee, guarda, canal, mide_canal, {c['id'] for c in fijos}, omitir, hoy)
    for i in [i for i in D if i not in D0]:
        c, v, err = canal(dict(id=i, nombre=D[i]['nombre'], idioma=D[i]['idioma']))
        if not err: mide_canal(c, v); V += [dict(a, gancho=a['id'] == D[i]['gancho']) for a in v]
    c = db(); antes = {i: dict(primero=t) for i, t in c.execute('select id,titulo0 from video')}
    for i, t, vi in c.execute('select id,max(t),vistas from punto join video using(v) where t<? group by v', (memoria.horas(hoy) - 7,)): antes[i]['ultimo'] = (t, vi)
    with c:
        memoria.fotografia(c, V, hoy); memoria.adelgaza(c, hoy); memoria.juzga_estrenos(c, V, dia); pub = dict(c.execute('select id,pub from video').fetchall())
        for a in V:
            if a['dias'] <= 45 and (z := memoria.arranque(memoria.serie(c, a['id']), pub.get(a['id']))): a['arranque'] = z
    marca = memoria.marcador(c, V); c.close()
    esp = [a for a in V if a['idioma'] == 'es']
    for a in V:
        z = antes.get(a['id'])
        if z:
            if 'ultimo' in z: a['por_dia'] = int(max(0, a['vistas'] - z['ultimo'][1]) / ((memoria.horas(hoy) - z['ultimo'][0]) / 24))
            if z['primero'] != a['titulo']: a['titulo_antes'] = z['primero']
        # hueco: comparte el concepto más concreto que tenga
        q = set(a['conceptos']); q = (q - AMPLIOS) or q
        ig = sorted([b for b in esp if b['id'] != a['id'] and q & set(b['conceptos'])], key=lambda b: -b['vistas'])
        a['es'] = dict(buscable=bool(q), por=sorted(q), cuantos=len(ig), mejores=[dict(id=b['id'], titulo=b['titulo'], canal=b['canal'], vistas=b['vistas'], veces=b['veces'], dias=b['dias']) for b in ig[:3]])
    rev = sorted([a for a in V if a['veces'] and a['veces'] >= 2 and a['dias'] <= 45 and a['vistas'] >= 5000 and a['tema'] != 'fuera'], key=lambda a: -a['veces'])
    # por tema: de los videos de los últimos 45 días que se pueden medir, cuántos reventaron
    ids = {a['id'] for a in rev}; T = {}
    for a in V:
        if a['dias'] > 45 or a['veces'] is None or a['tema'] == 'fuera': continue
        z = T.setdefault(a['tema'], dict(fuera=[0, 0], es=[0, 0]))['es' if a['idioma'] == 'es' else 'fuera']; z[0] += 1; z[1] += a['id'] in ids
    # lo mismo por concepto (Marte, Starship...): sirve para saber si una noticia trata de algo que sí jala
    PC = {}
    for a in V:
        if a['dias'] > 45 or a['veces'] is None: continue
        for k in a['conceptos']:
            z = PC.setdefault(k, dict(fuera=[0, 0], es=[0, 0], mejor=None)); q = z['es' if a['idioma'] == 'es' else 'fuera']; q[0] += 1; q[1] += a['id'] in ids
            if a['idioma'] != 'es' and (not z['mejor'] or a['vistas'] > z['mejor']['vistas']): z['mejor'] = dict(titulo=a['titulo'], canal=a['canal'], vistas=a['vistas'])
    for k, z in PC.items():  # lo más visto en español, de cualquier fecha que muestre el canal
        e = [a for a in esp if k in a['conceptos']]; z['en_es'] = max(({'titulo': a['titulo'], 'canal': a['canal'], 'vistas': a['vistas']} for a in e), key=lambda a: a['vistas'], default=None)
    # duelo: el rival principal y el canal propio
    rid = {c['nombre'] for c in fijos if c['id'] == R['rival']}
    _, mios, err = canal(dict(id=R['propio'], nombre='Mi canal')) if R.get('propio') else (0, [], None)
    if err: fallas.append(['Mi canal', err])
    orden = lambda v: sorted(v, key=lambda a: a['fecha'], reverse=True)
    duelo = dict(rival=orden([a for a in V if a['canal'] in rid]), propio=orden(mios))
    M = lee('minis_rival', {}) or {}  # avisa si el rival cambia una miniatura
    for a in duelo['rival']:
        try: h = hashlib.sha1(baja(f"https://i.ytimg.com/vi/{a['id']}/maxresdefault.jpg")).hexdigest()
        except Exception: continue
        z = M.get(a['id'], dict(h=h))
        if z['h'] != h: z = dict(h=h, cambio=dia)
        if z.get('cambio'): a['mini_cambio'] = z['cambio']
        M[a['id']] = z
    guarda('minis_rival', M)
    N, fn = noticias(); fallas += [list(f) for f in fn]
    if not os.environ.get('RADAR_NUBE'): guarda('refs', referencias(sorted(rev, key=lambda a: -a['vistas'])[:48]))
    # nuevo = apareció en la lista hace menos de un día (la primera búsqueda no cuenta)
    P = lee('primera_vez', {}) or {}; ya = bool(P); nuevos = 0; viejo = lee('radar') or {}
    if not ya: P = {a['id']: '2000-01-01T00:00:00+00:00' for a in viejo.get('revientan', [])}; ya = bool(P)
    for a in rev:
        if a['id'] not in P: P[a['id']] = hoy.isoformat() if ya else '2000-01-01T00:00:00+00:00'; nuevos += ya
        a['nuevo'] = (hoy - datetime.fromisoformat(P[a['id']])).total_seconds() < 86400
    guarda('primera_vez', P)
    guarda('base', [{k: a.get(k) for k in ('id', 'titulo', 'canal', 'idioma', 'vistas', 'dias', 'pub', 'veces', 'mediana', 'tema', 'materia', 'conceptos', 'angulo', 'gancho')} for a in V if a['tema'] != 'fuera'])
    r = dict(hora=hoy.isoformat(), nuevos=nuevos, canales=len({a['canal'] for a in V}), canales_es=len({a['canal'] for a in esp}), videos=len(V), revientan=rev, temas=T, por_concepto=PC, duelo=duelo, noticias=N, fallas=fallas, marcador=marca, nuevos_canales=sorted(D.values(), key=lambda d: d['fecha'], reverse=True), aviso_descubrir=aviso)
    guarda('radar', r); return r


if __name__ == '__main__':
    r = actualiza(); print(r['canales'], 'canales', r['videos'], 'videos', len(r['revientan']), 'revientan', len(r['noticias']), 'noticias', r['fallas'])
    for a in r['revientan'][:60]: print(f"{a['veces']:>7}x {a['vistas']:>10,} {a['dias']:>2}d {a['idioma']} {a['tema']:<10} {a['canal'][:20]} | {a['titulo'][:70]} || es:{a['es']['por']} {a['es']['cuantos']} {a['es']['mejores'][0]['vistas'] if a['es']['mejores'] else ''}")
