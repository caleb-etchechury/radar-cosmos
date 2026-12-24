"""Busca videos que superan lo normal de su canal y noticias. Solo fuentes públicas RSS: gratis y sin clave."""
import hashlib, html, io, json, os, re, sqlite3, statistics as st, urllib.request, xml.etree.ElementTree as ET
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
from pathlib import Path
from PIL import Image, ImageFilter, ImageStat

BASE = Path(__file__).resolve().parent.parent
DATOS = Path(os.environ.get('RADAR_DATOS') or BASE / 'datos')
CANALES = BASE / 'radar' / 'canales.json'; RIVALES = BASE / 'radar' / 'rivales.json'
UA = {'User-Agent': 'Mozilla/5.0 RSS reader'}
NOTICIAS = [('NASA', 'https://www.nasa.gov/feed/'), ('ESA', 'https://www.esa.int/rssfeed/Our_Activities/Space_Science'),
            ('Space.com', 'https://www.space.com/feeds/all'), ('Phys.org', 'https://phys.org/rss-feed/space-news/'),
            ('Phys.org Física', 'https://phys.org/rss-feed/physics-news/')]

# Orden = prioridad. Sirve para inglés y español.
TEMAS = [(k, re.compile(r, re.I)) for k, r in [
    ('quepasaria', r"\bwhat if\b|what would happen|how long .*(last|survive)|qu[eé] pasar[ií]a|\by si (el|la|los|las|un|una|te|t[uú]|vivi|ca)|c[oó]mo se ver[ií]a"),
    ('escalas', r"\bsizes?\b|\bscales?\b|comparison|in half|planck|bigger than|largest|biggest|escala|tama[ñn]o|comparaci|\benorme|dimension|m[aá]s grande"),
    ('agujeros', r"black hole|agujeros? negro|quasar|cu[aá]sar|ton[ -]?618|gravastar|worm ?hole|agujeros? de gusano|agujero blanco|white hole|event horizon|horizonte de sucesos|singularit|singularidad"),
    ('estrellas', r"magnetar|neutron star|estrellas? de neutr|pulsar|p[uú]lsar|supernova|\bstars?\b|estrella|\bsun\b|\bsol\b|betelgeuse|gamma[- ]ray|little red dot|nebula|nebulosa|pl[eé]iad"),
    ('vida', r"\baliens?\b|extraterrestrial|extraterrestre|\bseti\b|signs? of life|life on|vida en|civilizat|civilizaci|fermi paradox|paradoja de fermi|biosignature"),
    ('fisica', r"warp|curvatura|speed of light|faster than light|velocidad de la luz|time travel|viaje en el tiempo|quantum|cu[aá]ntic|physic|f[ií]sica|einstein|relativ|dark (matter|energy)|(materia|energ[ií]a) oscura|antimat|big bang|multivers|gravit|\btime\b|spacetime|espacio-?tiempo|feynman|\bcern\b|particle|part[ií]cula|electr[oó]n"),
    ('planetas', r"mercur[yi]|venus|\bmars\b|\bmarte\b|jupiter|j[uú]piter|saturn|urano|uranus|neptun|plut[oó]n?\b|\bmoons?\b|\blunas?\b|europa\b|tit[aá]n\b|enceladus|enc[eé]lado|asteroid|comet|planet|bepicolombo|meteor|3i/atlas|solar system|sistema solar"),
    ('misiones', r"\bnasa\b|\besa\b|spacex|starship|voyager|webb\b|jwst|hubble|roman\b|mission|misi[oó]n|rocket|cohete|\bnaves?\b|spacecraft|apollo|artemis|telescop|astronaut|astronom|universe|universo|galax|cosmos|milky way|v[ií]a l[aá]ctea|\bspace\b|espacio")]]

# Conceptos concretos para buscar el hueco en español.
CONCEPTOS = {k: re.compile(r, re.I) for k, r in {
    'Dimorphos y DART': r"dimorphos|\bdart\b|didymos|\bhera\b|crashed into an asteroid|asteroide que (la nasa )?(golpe|desvi)", 'Mercurio': r"mercury|mercurio|bepicolombo", 'Venus': r"\bvenus\b",
    'Marte': r"\bmars\b|\bmarte\b|curiosity|perseverance", 'Júpiter': r"jupiter|j[uú]piter", 'Saturno': r"saturn", 'Urano': r"uranus|\burano\b", 'Neptuno': r"neptun", 'Plutón': r"pluto\b|plut[oó]n",
    'Europa': r"\beuropa\b", 'Titán': r"\btitan\b|tit[aá]n\b", 'Encélado': r"encelad|enc[eé]lad", 'Voyager': r"voyager", '3I/ATLAS': r"3i/?.?atlas", 'Cometas': r"\bcomet", 'Asteroides': r"asteroid",
    'Telescopio Roman': r"\broman\b", 'Pléyades': r"pleiades|pl[eé]yades", 'Agujeros negros': r"black hole|agujeros? negro", 'TON 618': r"ton[ -]?618", 'Cuásares': r"quasar|cu[aá]sar",
    'Gravastar': r"gravastar", 'Agujeros de gusano': r"worm ?hole|agujeros? de gusano", 'Agujeros blancos': r"white hole|agujeros? blanco", 'Magnetares': r"magnetar", 'Estrellas de neutrones': r"neutron star|estrellas? de neutr|p[uú]lsar",
    'Supernovas': r"supernova", 'Puntos rojos': r"little red dot|puntos? rojos?", 'Motor de curvatura': r"\bwarp\b|curvatura|alcubierre", 'Velocidad de la luz': r"(speed|limit) of light|faster than light|velocidad de la luz",
    'Viajes en el tiempo': r"time travel|viajes? en el tiempo|viajar en el tiempo", 'Materia oscura': r"dark matter|materia oscura", 'Energía oscura': r"dark energy|energ[ií]a oscura", 'Big Bang': r"big bang",
    'Multiverso': r"multivers", 'Escala de Planck': r"planck", 'Tamaño del universo': r"(size|scale|big|half).*univers|univers.*(size|scale)|(enorme|tama[ñn]o|escala).*univers|univers.*(enorme|tama[ñn]o|escala)",
    'Sin el Sol': r"sun (is )?(already )?(gone|disappear|vanish)|replace the sun|second sun|sin (el )?sol|sol desaparec|segundo sol", 'Starship': r"starship", 'Vida extraterrestre': r"\baliens?\b|extraterrestre|signs? of life|vida en",
    'Civilizaciones': r"civiliza", 'Hubble': r"hubble", 'Borde del sistema solar': r"edge of (the|our) solar|heliopaus|(borde|l[ií]mites?) del sistema solar", 'Computación cuántica': r"quantum computer|(computador|ordenador).* cu[aá]ntic",
}.items()}
AMPLIOS = {'Asteroides', 'Agujeros negros', 'Vida extraterrestre', 'Cometas', 'Marte', 'Júpiter', 'Saturno'}


def baja(u, n=8_000_000):
    with urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=15) as r:
        return r.read(n)


def temas(t): return [k for k, r in TEMAS if r.search(t)]
def conceptos(t): return [k for k, r in CONCEPTOS.items() if r.search(t)]


def db():
    DATOS.mkdir(exist_ok=True)
    c = sqlite3.connect(DATOS / 'radar.sqlite', timeout=20)
    c.executescript('''create table if not exists foto(dia text,id text,canal text,titulo text,vistas int,hora text,primary key(dia,id));
    create table if not exists guardado(clave text primary key,valor text);''')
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
    r, hoy = [], datetime.now(timezone.utc)
    for e in x.split('<entry>')[1:]:
        try:
            if '/shorts/' in e: continue
            g = lambda p: re.search(p, e).group(1)
            f = datetime.fromisoformat(g(r'<published>(.*?)</published>'))
            r.append(dict(id=g(r'<yt:videoId>([\w-]+)<'), titulo=html.unescape(g(r'<media:title>(.*?)</media:title>')), vistas=int(g(r'views="(\d+)"')), fecha=f.date().isoformat(), dias=(hoy - f).days))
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


def actualiza():
    hoy = datetime.now(timezone.utc); dia = hoy.date().isoformat(); V, fallas = [], []
    with ThreadPoolExecutor(10) as p:
        for c, v, err in p.map(canal, json.loads(CANALES.read_text('utf8'))):
            if err: fallas.append([c['nombre'], err]); continue
            for a in v:
                o = [b['vistas'] for b in v if b is not a and b['dias'] >= 3]; m = int(st.median(o)) if len(o) >= 5 else None
                k = temas(a['titulo'])
                V.append(dict(a, canal=c['nombre'], idioma=c['idioma'], mediana=m, n=len(o), veces=round(a['vistas'] / max(m, 1), 1) if m is not None else None, tema=k[0] if k else 'fuera', conceptos=conceptos(a['titulo'])))
    if not V: raise RuntimeError('No se pudo leer ningún canal. Revisa tu internet.')
    c = db(); antes = {}
    for d, i, t, vi, h in c.execute('select dia,id,titulo,vistas,hora from foto where dia<? order by dia', (dia,)):
        antes.setdefault(i, dict(primero=t))['ultimo'] = (h, vi)
    with c: c.executemany('replace into foto values(?,?,?,?,?,?)', [(dia, a['id'], a['canal'], a['titulo'], a['vistas'], hoy.isoformat()) for a in V])
    c.close()
    esp = [a for a in V if a['idioma'] == 'es']
    for a in V:
        z = antes.get(a['id'])
        if z:
            h = (hoy - datetime.fromisoformat(z['ultimo'][0])).total_seconds() / 86400
            if h > .3: a['por_dia'] = int(max(0, a['vistas'] - z['ultimo'][1]) / h)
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
    R = json.loads(RIVALES.read_text('utf8')); rid = {c['nombre'] for c in json.loads(CANALES.read_text('utf8')) if c['id'] == R['rival']}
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
    r = dict(hora=hoy.isoformat(), nuevos=nuevos, canales=len({a['canal'] for a in V}), canales_es=len({a['canal'] for a in esp}), videos=len(V), revientan=rev, temas=T, por_concepto=PC, duelo=duelo, noticias=N, fallas=fallas)
    guarda('radar', r); return r


if __name__ == '__main__':
    r = actualiza(); print(r['canales'], 'canales', r['videos'], 'videos', len(r['revientan']), 'revientan', len(r['noticias']), 'noticias', r['fallas'])
    for a in r['revientan'][:60]: print(f"{a['veces']:>7}x {a['vistas']:>10,} {a['dias']:>2}d {a['idioma']} {a['tema']:<10} {a['canal'][:20]} | {a['titulo'][:70]} || es:{a['es']['por']} {a['es']['cuantos']} {a['es']['mejores'][0]['vistas'] if a['es']['mejores'] else ''}")
