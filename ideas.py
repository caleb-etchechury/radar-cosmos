"""Elige qué conviene grabar: tres frentes (documental, «¿Qué pasaría si?», escalas) y las tres noticias con más potencial.
Son estimaciones con números reales de YouTube, no promesas de vistas."""
import math, re
import radar

num = lambda n: (f'{n / 1e6:.1f}'.replace('.0', '') + ' millones de vistas' if n >= 1e6 else f'{round(n / 1e3)} mil vistas' if n >= 1e4 else f'{n:,} vistas')
vz = lambda v: f'{round(v):,}' if v >= 10 else f'{v:g}'
hace = lambda d: 'hoy' if d < 1 else 'hace 1 día' if d == 1 else f'hace {d} días'
puntos = lambda a: math.log10(max(a['vistas'], 10)) * math.log(max(a['veces'], 1.01)) / (1 + a['dias'] / 21)

ESCALAS = re.compile(r"\bsizes?\b|true scale|\bscale of|comparison|(largest|biggest) .*(universe|star|black hole|planet|galax)|every (black hole|planet|star)|distint(as|os) (distancias|tama)|m[aá]s grande del|comparaci[oó]n|tama[ñn]os?\b|\bescala\b|en el lugar de la luna", re.I)
NO_SIRVE = re.compile(r"\bwatch\b|\blive\b|en vivo|\[4k\]|livestream|podcast|\bshorts?\b|full episode|compilation|to sleep|para dormir", re.I)


def tipo(a):
    if ESCALAS.search(a['titulo']): return 'escalas'
    return 'quepasaria' if a['tema'] == 'quepasaria' else 'documental'


def por_video(a, t):
    p = [f"Hizo {vz(a['veces'])} veces lo normal de su canal: {num(a['vistas'])}, {hace(a['dias'])}."]
    if a.get('serie', 1) > 1: p.append(f"No es un caso único: ese canal ya lleva {a['serie']} videos de este tipo que reventaron.")
    e = a['es']; m = e['mejores'][0] if e['mejores'] else None
    if a['idioma'] == 'es': p.append('Ojo: ya existe en español. Solo vale con un ángulo distinto.')
    elif not e['buscable']: p.append('No pude comparar este tema en español. Hay que buscarlo antes de grabar.')
    elif not m: p.append('No encontré nada parecido en los canales en español que reviso.')
    elif m['vistas'] < a['vistas'] / 5: p.append(f"En español casi no está: lo más visto que encontré tiene {num(m['vistas'])}.")
    elif set(e['por']) <= radar.AMPLIOS: p.append(f"Sobre {e['por'][0].lower()} en general ya hay videos fuertes en español, el mayor con {num(m['vistas'])}. Hay que revisar si alguno cuenta este mismo caso.")
    else: p.append(f"Ojo: en español ya hay uno fuerte, «{m['titulo']}», con {num(m['vistas'])}. Necesitas otro ángulo.")
    return p


def corto(j): return {k: j[k] for k in ('texto', 'veredicto', 'dice', 'seguridad', 'angulo', 'angulo_nombre', 'tema', 'conceptos', 'normal', 'contra')}


def frentes(rev, juzga):
    """Hasta tres opciones por frente, una por canal, para no repetir la misma serie. Lo que Radar juzga como «No la hagas» no se propone."""
    s = {}
    for t in ('documental', 'quepasaria', 'escalas'):
        c = [a for a in rev if tipo(a) == t and not NO_SIRVE.search(a['titulo']) and a['vistas'] >= 20000 and (a['idioma'] != 'es' or t == 'escalas')]
        peso = lambda a: puntos(a) * (1.25 if a['es']['buscable'] and (not a['es']['mejores'] or a['es']['mejores'][0]['vistas'] < a['vistas'] / 5) else 1) * (.7 if a['idioma'] == 'es' else 1)
        o, vistos = [], set()
        for a in sorted(c, key=peso, reverse=True):
            if a['canal'] in vistos: continue
            j = juzga(a['titulo'], {a['id']})  # sin contarse a sí mismo: ¿hay más pruebas que este video?
            if j['veredicto'] == 'no': continue
            vistos.add(a['canal']); o.append(dict(a, juicio=corto(j), serie=sum(b['canal'] == a['canal'] for b in c)))
            if len(o) == 3: break
        s[t] = [dict(id=a['id'], por=por_video(a, t), juicio=a['juicio']) for a in o]
    return s


RUTINA = re.compile(r"photo of the day|picture of the day|\bapod\b|on this day|livestream|watch live|coverage|what to expect|\bblog\b|sols \d|\bwinners?\b|how to (see|watch)|make room|space out in|welcome bepi|years? of (nasa|esa|prodex)|prodex|star wars|dune|avengers|golden age|advice on|tanking test|latest updates|short stack|full moon|supermoon|meteor shower|night sky", re.I)
TECNICO = re.compile(r"thin film|film thickness|spin into|qubit|nanoscale|nanopart|cancer|tumor|simulations? can|twisted|fiber|fibre|photons?|quantum (interface|device|defect|magnet)|detector|electron beam|polymer|catalyst|superoxide|crystal|vortice|whirlwind|coronagraph|instruments?\b|farming", re.I)
GANCHOS = [(re.compile(r, re.I), w, f) for r, w, f in [
    (r"myster|puzzl|unexplain|baffl|strange|weird|no one knows", 1.4, 'Trae un misterio, y un misterio sostiene un video completo.'),
    (r"alien|life\b|biosignature|habitable|interstellar object", 1.4, 'Toca la pregunta que más jala: si hay algo o alguien más allá.'),
    (r"\bfirst\b|never before|record|longest|oldest|earliest|farthest|largest|biggest|closest", .8, 'Es un récord o una primera vez: se entiende en una frase.'),
    (r"solves?|discover|reveals?|unveils?|found|finds|detect|spotted", .6, 'Hay un hallazgo concreto que mostrar.'),
    (r"crash|destroy|dying|dead\b|goodbye|final|lost|danger|collid|explo|swallow|disappear", .8, 'Tiene un final o un peligro real, no solo datos.'),
    (r"\d{2,}", .2, None)]]
BASURA = set('the and for with from into that this have has had its are was were been than then they their our your you what when how why who will can could may might about after before over under near more most less just new now one two all not but out off your says shows using used use nasa esa space spacex team scientists astronomers researchers mission years year day days time first'.split())


def claves(t): return {w for w in re.findall(r"[a-z][a-z'-]{3,}|\d{3,}", t.lower().replace('’', "'")) if w not in BASURA}


def junta(N):
    """Une la misma noticia contada por varios medios."""
    g = []
    for n in N:
        k = claves(n['titulo'])
        for x in g:
            if any(len(k & claves(m['titulo'])) >= max(3, .4 * min(len(k), len(claves(m['titulo'])))) for m in x): x.append(n); break
        else: g.append([n])
    return g


def noticias(N, PC, T, hoy, juzga):
    r = []
    for x in junta([n for n in N if not RUTINA.search(n['titulo'])]):
        n = max(x, key=lambda n: (sum(w for p, w, _ in GANCHOS if p.search(n['titulo'])), -len(n['titulo']))); t = n['titulo']; por = []
        try: d = (hoy.date() - __import__('datetime').date.fromisoformat(n['fecha'])).days
        except ValueError: d = 30
        if d > 21: continue
        cs = [c for c in {c for m in x for c in m['conceptos']} if c in PC and PC[c]['fuera'][0] >= 4]
        c = max(cs, key=lambda c: (c not in radar.AMPLIOS, (PC[c]['fuera'][1] + .5) / (PC[c]['fuera'][0] + 3)), default=None); p = 0
        if c:
            z = PC[c]; a, b = z['fuera']; m = z['mejor']; e = z['en_es']; tasa = (b + .5) / (a + 3); p += 5 * tasa + .55 * max(0, math.log10(max(m['vistas'], 10)) - 4)
            por.append(f"{c} {'sí jala' if tasa >= .2 else 'jala poco últimamente'}: {b} de {a} videos recientes de fuera reventaron. El más visto tiene {num(m['vistas'])}.")
            if not e or e['vistas'] < m['vistas'] / 5: p += 1; por.append(f"En español hay poco: lo más visto que encontré tiene {num(e['vistas'])}." if e else 'No encontré ningún video de esto en los canales en español que reviso.')
            else: por.append(f"Ojo: en español ya hay competencia. El más visto tiene {num(e['vistas'])}.")
        else:
            a, b = T.get(n['tema'], {}).get('fuera', [0, 0]); tasa = (b + .5) / (a + 3) if a else .1; p += 2.2 * tasa
            por.append(f"De su tema general, {b} de {a} videos recientes de fuera reventaron. De este caso exacto no tengo números: es una apuesta." if a else 'No tengo números de este tema: es una apuesta.')
        g = [(w, f) for q, w, f in GANCHOS if q.search(t)]; p += min(2.4, sum(w for w, _ in g)); f = next((f for w, f in sorted(g, key=lambda x: -x[0]) if f), None)
        if f: por.insert(0, f)
        med = {re.sub(' Física$', '', m['fuente']) for m in x}
        if len(med) > 1: p += .5 * (len(med) - 1); por.append(f"La cuentan {len(med)} medios distintos: {', '.join(sorted(med))}.")
        if TECNICO.search(t): p -= 2.2
        p -= d * .06
        r.append(dict(titulo=t, resumen=n['resumen'], enlace=n['enlace'], fuente=n['fuente'], fecha=n['fecha'], concepto=c, tema=n['tema'], por=por, puntos=round(p, 2), otras=[dict(fuente=m['fuente'], enlace=m['enlace']) for m in x if m is not n][:3]))
    r.sort(key=lambda a: -a['puntos']); s, ya = [], set()
    for a in r:  # tres asuntos distintos
        k = a['concepto'] or a['titulo']
        if k in ya: continue
        j = juzga(a['titulo'])
        if j['veredicto'] == 'no': continue
        ya.add(k); s.append(dict(a, juicio=corto(j)))
        if len(s) == 3: break
    return s, r
