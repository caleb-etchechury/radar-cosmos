"""Memoria de Radar: fotos de vistas por 180 días y un marcador de aciertos y fallas.
Cada video nuevo se juzga solo por su título, antes de saber cómo le fue. A los 7, 14 y 30 días se compara con lo que pasó."""
import json
from datetime import datetime, timedelta, timezone
import juicio

GUARDA = 180; PLAZOS = (7, 14, 30)


def prepara(c):
    c.executescript('''create table if not exists video(v integer primary key,id text unique,canal text,titulo text,titulo0 text,pub int);
    create table if not exists punto(v int,t int,vistas int,primary key(v,t)) without rowid;
    create table if not exists juicio(id text primary key,dia text,tipo text,texto text,veredicto text,seguridad text,angulo text,materia text,conceptos text,normal int,video text,vistas int);''')
    # la primera vez trae las fotos viejas; la tabla anterior se queda intacta por si hay que regresar de versión
    if not c.execute('select 1 from video limit 1').fetchone():
        for d, i, n, t, vi, h in c.execute('select dia,id,canal,titulo,vistas,hora from foto order by dia').fetchall():
            c.execute('insert or ignore into video(id,canal,titulo,titulo0) values(?,?,?,?)', (i, n, t, t)); c.execute('replace into punto select v,?,? from video where id=?', (horas(datetime.fromisoformat(h)), vi, i))


def horas(d): return int(d.timestamp() // 3600)


def fotografia(c, V, ahora):
    t = horas(ahora)
    for a in V:
        pub = horas(datetime.fromisoformat(a['pub'])) if a.get('pub') else None
        c.execute('insert into video(id,canal,titulo,titulo0,pub) values(?,?,?,?,?) on conflict(id) do update set titulo=excluded.titulo,canal=excluded.canal,pub=coalesce(excluded.pub,pub)', (a['id'], a['canal'], a['titulo'], a['titulo'], pub))
        c.execute('replace into punto select v,?,? from video where id=?', (t, a['vistas'], a['id']))


def adelgaza(c, ahora):
    """Primeros 4 días de vida: todas las fotos. Primer mes de vida y últimos 10 días: una al día. Lo demás: una por semana. Más de 180 días: se va."""
    t = horas(ahora); c.execute('delete from punto where t<?', (t - GUARDA * 24,))
    # se borra una foto si hay otra más nueva del mismo video en el mismo día (o semana)
    vida = 'coalesce(t-(select pub from video where video.v=punto.v),9999)'; otra = lambda n: f'exists(select 1 from punto p where p.v=punto.v and p.t>punto.t and p.t<(punto.t/{n}+1)*{n})'
    c.execute(f'delete from punto where {otra(24)} and ({vida}>96 or t<?)', (t - 35 * 24,)); c.execute(f'delete from punto where {otra(168)} and t<? and {vida}>31*24', (t - 240,))
    c.execute('delete from video where v not in (select v from punto)'); c.execute('delete from juicio where dia<? and tipo="estreno"', ((ahora - timedelta(days=GUARDA)).date().isoformat(),))


def serie(c, vid): return c.execute('select t,vistas from punto where v=(select v from video where id=?) order by t', (vid,)).fetchall()


def vistas_en(P, t):
    """Vistas en la hora t, entre la foto de antes y la de después. Si no hay fotos cerca, no inventa."""
    a = [p for p in P if p[0] <= t]; b = [p for p in P if p[0] >= t]
    if a and a[-1][0] == t: return a[-1][1]
    if a and b and b[0][0] - a[-1][0] <= 8 * 24: (t0, v0), (t1, v1) = a[-1], b[0]; return int(v0 + (v1 - v0) * (t - t0) / (t1 - t0))
    return None


def arranque(P, pub):
    """Vistas por día en los primeros días (la foto más cercana al día 3, entre el 1 y el 4). Mide el empujón, no el total."""
    p = [x for x in P if pub is not None and 24 <= x[0] - pub <= 96]
    if not p: return None
    t, v = min(p, key=lambda x: abs(x[0] - pub - 72)); return dict(por_dia=int(v / (t - pub) * 24), dias=round((t - pub) / 24, 1))


def anota(c, tipo, j, dia, video=None, vistas=None, clave=None):
    """El primer juicio es el que cuenta: no se reescribe."""
    c.execute('insert or ignore into juicio values(?,?,?,?,?,?,?,?,?,?,?,?)', (clave or f'{tipo}:{video}', dia, tipo, None if tipo == 'estreno' else j['texto'][:200], j['veredicto'], j['seguridad'], j['angulo'], j['tema'], json.dumps(j['conceptos'], ensure_ascii=False), j['normal'], video, vistas))


def juzga_estrenos(c, V, dia):
    """Juzga los videos recién salidos sin usar nada de su propio canal."""
    ya = {i for i, in c.execute("select video from juicio where tipo='estreno'")}; n = 0; MM = {}
    for a in V:
        if a['dias'] > 3 or a['id'] in ya or a['tema'] == 'fuera' or a.get('gancho'): continue
        if a['canal'] not in MM: W = [b for b in V if b['canal'] != a['canal']]; MM[a['canal']] = W, juicio.aprende(W)
        W, M = MM[a['canal']]; anota(c, 'estreno', juicio.juzga(a['titulo'], W, M), dia, a['id'], a['vistas']); n += 1
    return n


def marcador(c, V):
    """Qué dijo Radar y qué pasó. Se compara con lo normal: decir «no» casi siempre acierta, porque casi ningún video revienta."""
    m = {a['id']: a['mediana'] for a in V if a.get('mediana') is not None}; pub = dict(c.execute('select id,pub from video').fetchall()); r = {}
    for p in PLAZOS:
        F = {k: [0, 0] for k in juicio.VEREDICTO}
        for vid, v in c.execute("select video,veredicto from juicio where tipo='estreno'").fetchall():
            if vid not in m or pub.get(vid) is None: continue
            x = vistas_en(serie(c, vid), pub[vid] + p * 24)
            if x is None: continue
            F[v][0] += 1; F[v][1] += x >= 2 * max(m[vid], 1) and x >= 5000
        r[str(p)] = F
    d = c.execute("select min(dia),count(*) from juicio where tipo='estreno'").fetchone()
    # lo que recomendó por su nombre: cómo siguió ese video y cómo les fue a los nuevos con el mismo asunto y ángulo
    R = []
    for i, dia, tipo, tx, v, s, an, te, cs, nor, vid, vi in c.execute("select * from juicio where tipo!='estreno' order by dia desc,id limit 40").fetchall():
        cs = set(json.loads(cs)); t0 = horas(datetime.fromisoformat(dia + 'T12:00:00+00:00')); P = serie(c, vid) if vid else []
        N = [a for a in V if a.get('pub') and a['pub'][:10] > dia and a['dias'] >= 7 and a.get('veces') is not None and a['angulo'] == an and (cs & set(a['conceptos']) if cs else a['materia'] == te)]
        R.append(dict(dia=dia, tipo=tipo, texto=tx, veredicto=v, video=vid, vistas=vi, luego={str(p): vistas_en(P, t0 + p * 24) for p in PLAZOS} if vid else {}, nuevos=len(N), reventaron=sum(map(juicio.revento, N))))
    return dict(desde=d[0], juzgados=d[1], plazos=r, recomendados=R)


def tope(M):
    """Radar solo puede decir «seguridad alta» cuando su propio marcador lo respalda."""
    F = (M or {}).get('plazos', {}).get('30') or {}; n = sum(f[0] for f in F.values()); h = F.get('hazla', [0, 0]); return 'alta' if n >= 60 and h[0] >= 20 and h[1] / h[0] >= 1.5 * sum(f[1] for f in F.values()) / n else 'media'
