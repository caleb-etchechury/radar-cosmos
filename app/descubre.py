"""Busca canales fuera de la lista fija con la vía oficial de YouTube (YouTube Data API v3, search.list). Opcional: necesita YT_API_KEY.
Cuota gratuita (documentación vigente, revisada el 25 dic 2026): search.list tiene su propia bolsa de 100 llamadas al día; cada una cuesta 1.
De la búsqueda solo se usa el canal. Las vistas se leen de la lista pública (RSS) de cada canal, igual que con los demás:
así no se gastan más llamadas ni se guardan estadísticas de la API, que por sus reglas no se pueden conservar más de 30 días."""
import hashlib, json, os, re, urllib.error, urllib.parse, urllib.request
from datetime import datetime, timedelta, timezone
import juicio

URL = 'https://www.googleapis.com/youtube/v3/search'; MAXIMO = 60  # canales nuevos que sigue a la vez
FALTA = 'Falta la clave de YouTube: por ahora solo reviso la lista fija de canales.'


def clave(): return os.environ.get('YT_API_KEY', '').strip()
def tope_dia(): return min(100, int(os.environ.get('YT_TOPE_DIA') or 40))
def huella(i): return hashlib.sha256(i.encode()).hexdigest()[:16]


def abre(url, cab):
    with urllib.request.urlopen(urllib.request.Request(url, headers=cab), timeout=20) as r: return r.read(4_000_000)


def busca(q, idioma, ahora):
    """Una llamada. La clave va en el encabezado, nunca en la dirección, para que no quede escrita en registros."""
    p = dict(part='snippet', type='video', maxResults=50, order='relevance', videoDuration='medium', relevanceLanguage=idioma, q=q, publishedAfter=(ahora - timedelta(days=180)).strftime('%Y-%m-%dT%H:%M:%SZ'))
    d = json.loads(abre(URL + '?' + urllib.parse.urlencode(p), {'X-Goog-Api-Key': clave(), 'Accept': 'application/json'})); return sorted({x['snippet']['channelId'] for x in d.get('items', []) if x.get('snippet', {}).get('channelId')})


def consultas(V):
    """Asunto + ángulo, en español e inglés. Primero los asuntos con más pruebas recientes."""
    f = {k: 0 for k in juicio.R['conceptos']}
    for a in V:
        if juicio.es_precedente(a) and a['dias'] <= 120:
            for k in a['conceptos']: f[k] += 1
    return [(q[i].format(k if i == 0 else juicio.R['en_ingles'].get(k, k)), ('es', 'en')[i]) for k in sorted(f, key=lambda k: (-f[k], k)) for q in juicio.R['busquedas'].values() for i in (0, 1)]


# películas, juegos y música traen palabras del espacio, pero no son documentales
FICCION = re.compile(r'full movie|pel[ií]cula completa|short film|cortometraje|tr[aá]iler|teaser|gameplay|soundtrack|lyric|official (music )?video|fan ?film', re.I)


def canal_chico(v, minimo=10):
    """¿Tiene un video muy por encima de lo suyo? Devuelve el más fuerte. Solo canales cuyo video normal hace menos de 10 mil vistas."""
    c = [a for a in v if a.get('veces') is not None and a['n'] >= 5 and a['mediana'] <= 10000 and a['veces'] >= minimo and a['vistas'] >= 20000 and a['tema'] != 'fuera' and a.get('angulo') != 'charla' and not FICCION.search(a['titulo']) and a['dias'] <= juicio.HASTA]
    return max(c, key=lambda a: a['veces'], default=None)


def corre(V, lee, guarda, canal, mide, fijos, omitir=(), ahora=None):
    """Devuelve (canales nuevos, aviso). «canal» lee la lista pública y «mide» calcula cuántas veces superó lo normal."""
    D = lee('descubiertos', {}) or {}
    if not clave(): return D, FALTA
    ahora = ahora or datetime.now(timezone.utc); dia = (ahora - timedelta(hours=8)).date().isoformat()  # la cuota se reinicia a medianoche del Pacífico
    C = lee('yt', {}) or {}; hoy = ahora.date().isoformat(); viejo = lambda f, n: (ahora.date() - datetime.fromisoformat(f).date()).days >= n
    C['pedidas'] = {q: f for q, f in C.get('pedidas', {}).items() if not viejo(f, 7)}; C['vistos'] = {i: f for i, f in C.get('vistos', {}).items() if not viejo(f, 14)}  # caché: no repite búsquedas en 7 días ni canales en 14
    if C.get('dia') != dia: C.update(dia=dia, gastadas=0)
    aviso, ids = None, []
    for q, l in [x for x in consultas(V) if f'{x[1]}:{x[0]}' not in C['pedidas']][:max(0, min(8, tope_dia() - C['gastadas']))]:  # ocho por vuelta, para repartir el día
        C['gastadas'] += 1
        try: ids += busca(q, l, ahora); C['pedidas'][f'{l}:{q}'] = hoy
        except urllib.error.HTTPError as e:
            aviso = 'La clave de YouTube no funciona. Revísala.' if e.code in (400, 401) else 'YouTube no dejó buscar más por hoy. Mañana sigo.' if e.code in (403, 429) else 'YouTube no contestó la búsqueda.'
            if e.code in (403, 429): C['gastadas'] = tope_dia()
            break
        except Exception: aviso = 'YouTube no contestó la búsqueda.'; break
    for i in [i for i in dict.fromkeys(ids) if i not in fijos and i not in D and i not in C['vistos'] and huella(i) not in omitir][:120]:
        c, v, e = canal(dict(id=i, nombre=None, idioma='?'))
        if e: continue
        C['vistos'][i] = hoy; mide(c, v); a = canal_chico(v)
        if a: D[i] = dict(nombre=v[0]['canal'], idioma=a['idioma'], fecha=hoy, normal=a['mediana'], gancho=a['id'], titulo=a['titulo'], vistas=a['vistas'], veces=a['veces'])
    if len(D) > MAXIMO: D = dict(sorted(D.items(), key=lambda x: x[1]['fecha'], reverse=True)[:MAXIMO])
    guarda('yt', C); guarda('descubiertos', D); return D, aviso
