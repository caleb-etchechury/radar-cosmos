"""El juicio de Radar: separa tema y ángulo, los mide con videos reales y da un veredicto por idea.
Mide «de cada 100, cuántos reventaron» y acerca al promedio lo que tiene pocos casos. No predice vistas ni clics."""
import json, math, re, unicodedata
from pathlib import Path

R = json.loads((Path(__file__).resolve().parent / 'reglas.json').read_text('utf8'))
DESDE, HASTA = 7, 365  # días: antes de 7 el video no ha tenido tiempo; después de un año cuenta otra época
MIN_N, MIN_CANALES = 8, 3


def plano(t): return ''.join(c for c in unicodedata.normalize('NFD', str(t or '').lower().replace('’', "'")) if not unicodedata.combining(c))


def palabras(t): return re.findall(r'[a-z0-9]+', plano(t))


TEMAS = [(k, re.compile(p, re.A)) for k, p in R['temas'].items()]; CONCEPTOS = [(k, re.compile(p, re.A)) for k, p in R['conceptos'].items()]
ANGULOS = [(a['k'], [re.compile(p, re.A) for p in a['re']]) for a in R['angulos']]; IDIOMAS = {k: set(v.split()) for k, v in R['idiomas'].items()}; NOMBRE = {a['k']: a['nombre'] for a in R['angulos']} | {'otro': 'Sin ángulo claro'}


def temas(t): t = plano(t); return [k for k, r in TEMAS if r.search(t)]
def conceptos(t): t = plano(t); return [k for k, r in CONCEPTOS if r.search(t)]
def angulo(t): t = plano(t); return next((k for k, r in ANGULOS if all(x.search(t) for x in r)), 'otro')
def num(n): return (f'{n / 1e6:.1f}'.replace('.0', '') + ' millones de' if n >= 1e6 else f'{int(n / 1e3 + .5)} mil' if n >= 1e4 else f'{n:,}') + ' vistas'
def vz(v): return f'{int(v + .5):,}' if v >= 10 else f'{v:g}'
def cien(x): return int(100 * x + .5)
def revento(a): return bool(a.get('veces') and a['veces'] >= 2 and a['vistas'] >= 5000)




def idioma(t, canal='?'):
    """Un canal en español puede traer títulos en inglés o ruso: manda el título, y si no se distingue, el canal."""
    if re.search('[\u0400-\u04ff]', t): return 'ru'
    w = palabras(t); n = {k: sum(x in v for x in w) for k, v in IDIOMAS.items()}; m = max(n.values()); g = [k for k in n if n[k] == m]
    return canal if not m or (len(g) > 1 and canal in g) else g[0]


def fila(a):
    """Agrega a un video su tema, de qué trata y su ángulo. «materia» es de qué habla; «¿qué pasaría si?» y «escalas» son formas de contarlo."""
    t = temas(a['titulo']); m = [k for k in t if k not in ('quepasaria', 'escalas')]
    return dict(a, tema=t[0] if t else 'fuera', idioma=idioma(a['titulo'], a.get('idioma', '?')), materia=(m or t or ['fuera'])[0], conceptos=conceptos(a['titulo']), angulo=angulo(a['titulo']))


def cuentan(V):
    """Videos con los que se sacan las cuentas. El que hizo descubrir un canal no entra: lo encontramos porque reventó."""
    return [a for a in V if a.get('veces') is not None and a['tema'] != 'fuera' and DESDE <= a['dias'] <= HASTA and not a.get('gancho')]


def duda(B, campo, p0):
    """A cuántos videos «normales» equivale la duda. Sale de los datos: si los grupos casi no se distinguen entre sí, manda el promedio."""
    G = {}
    for a in B: G.setdefault(a[campo], []).append(revento(a))
    N = len(B); d = N - sum(len(g) ** 2 for g in G.values()) / N if N else 0; v = p0 * (1 - p0)
    t = (sum(len(g) * (sum(g) / len(g) - p0) ** 2 for g in G.values()) - (len(G) - 1) * v) / d if d > 0 else 0
    return min(400, max(20, v / t)) if t > 0 else 400


def tasa(L, base, k): return (sum(map(revento, L)) + k * base) / (len(L) + k)


def aprende(V):
    B = cuentan(V); p0 = sum(map(revento, B)) / len(B) if B else 0; return dict(B=B, p0=p0, kt=duda(B, 'materia', p0), ka=duda(B, 'angulo', p0))


def estima(M, cs, te, an):
    """Tema, luego concepto, luego ángulo, luego los dos juntos. Cada paso parte del anterior."""
    B, p0 = M['B'], M['p0']; t = [a for a in B if a['materia'] == te]; c = [a for a in B if set(cs) & set(a['conceptos'])] if cs else t
    pt = tasa(t, p0, M['kt']); pc = tasa(c, pt, M['kt']) if cs else pt; pa = tasa([a for a in B if a['angulo'] == an], p0, M['ka']) if an != 'otro' else p0
    x = [a for a in c if a['angulo'] == an]; return dict(p=tasa(x, min(.9, pc * pa / p0), M['ka']) if p0 else 0, pc=pc, pa=pa, tema=c, juntos=x)


VACIAS, COSAS, UNION = set(R['vacias']), set(R['cosas']), set(R['union']); HALLAZGO, GIRO = re.compile(R['hallazgo'], re.A), re.compile(R['giro'], re.A)
APUNTA, EXAGERA, SOLO_TEMA, TENSION, SUSTANTIVO = (re.compile(R[k], re.A) for k in ('apunta', 'exagera', 'solo_tema', 'tension', 'sustantivo'))
VEREDICTO = dict(hazla='Hazla', angulo='Cámbiale el ángulo', no='No la hagas', nose='No sé, faltan datos')
PAQUETE = dict(no_asi='No lo uses así', corrige='Corrígelo antes', duda='No puedo juzgarlo completo', pasa='Pasa la revisión rápida')
NOTA = 'Radar compara con lo que ya pasó. No predice vistas ni clics.'


def singulares(w): return {w} | ({w[:-1]} if len(w) > 3 and w.endswith('s') else set()) | ({w[:-2]} if len(w) > 4 and w.endswith('es') else set())
def raiz(w): return re.sub(r'(es|s)$', '', w) if len(w) > 4 else w
def utiles(t): return [w for w in palabras(t) if w not in UNION and w not in VACIAS and len(w) > 2]
def cosas(t): return [w for w in palabras(t) if singulares(w) & COSAS and w not in VACIAS]
def nombra(t): return bool(cosas(t) or conceptos(t) or [k for k in temas(t) if k not in ('quepasaria', 'escalas')])
def es_precedente(a): return a.get('veces') is not None and a['veces'] >= 5 and a['vistas'] >= 20000


def parecidos(t, V, omite=()):
    cs, an, w = set(conceptos(t)), angulo(t), {raiz(x) for x in utiles(t)}; s = []
    for a in V:
        if a['id'] in omite or a['tema'] == 'fuera': continue
        c = len(cs & set(a['conceptos'])); p = len(w & {raiz(x) for x in utiles(a['titulo'])})
        if c or p >= 2: s.append((3 * c + p + (2 if an != 'otro' and a['angulo'] == an else 0), a['vistas'], a['id'], a))
    return [x[3] for x in sorted(s, key=lambda x: (-x[0], -x[1], x[2]))]


def juzga(texto, V, M=None, omite=(), tope="media"):
    """Veredicto de una idea. Primero busca pruebas concretas (mismo asunto y mismo ángulo), luego mira los promedios, y al final argumenta en contra."""
    M = M or aprende(V); p0 = M['p0']; normal = cien(p0); cs, te, an = conceptos(texto), [k for k in temas(texto) if k not in ('quepasaria', 'escalas')] or temas(texto), angulo(texto)
    V = [a for a in V if a['id'] not in omite]; M = dict(M, B=[a for a in M['B'] if a['id'] not in omite]) if omite else M; te = te[0] if te else None; cs = [c for c in cs if c not in R['generales']] or cs
    mismo = [a for a in V if (set(cs) & set(a['conceptos']) if cs else te and a['materia'] == te)]; z = estima(M, cs, te, an); S, J = z['tema'], z['juntos']; canales = {a['canal'] for a in S}
    de = ' y '.join(cs[:2]) if cs else 'este tema'
    pre = sorted([a for a in mismo if es_precedente(a) and a['angulo'] == an and an not in ('otro', 'charla')], key=lambda a: (-a['vistas'], a['id'])); pc = {a['canal'] for a in pre}
    esp = sorted([a for a in mismo if a['idioma'] == 'es' and a['angulo'] == an and a['vistas'] >= 20000], key=lambda a: (-a['vistas'], a['id'])); lleno = bool(cs) and len({a['canal'] for a in esp if a['vistas'] >= 50000}) >= 2
    # cómo le ha ido a cada ángulo con este mismo asunto
    T = []
    for k in [a[0] for a in ANGULOS] + ['otro']:
        L = [a for a in S if a['angulo'] == k]; P = sorted([a for a in mismo if a['angulo'] == k and es_precedente(a)], key=lambda a: (-a['vistas'], a['id']))
        if L or P: T.append(dict(k=k, nombre=NOMBRE[k], n=len(L), r=sum(map(revento, L)), canales=len({a['canal'] for a in L}), prueba=P[0]['id'] if P else None, pruebas=len({a['canal'] for a in P})))
    T.sort(key=lambda t: (-t['pruebas'], -t['r'], -t['n'], t['k'])); otro = next((t for t in T if t['pruebas'] and t['k'] not in (an, 'otro', 'charla', 'explica')), None) if cs else None; otro = otro and dict(otro, ejemplo=next(a for a in mismo if a['id'] == otro['prueba']))
    n, r, nj, rj = len(S), sum(map(revento, S)), len(J), sum(map(revento, J)); poco = n < MIN_N or len(canales) < MIN_CANALES
    # veredicto
    if an == 'charla': v = 'no'
    elif not te and not cs: v = 'nose'
    elif lleno: v = 'angulo'
    elif pre and (cs or (len(pc) >= 3 and rj >= p0 * nj)): v = 'hazla'
    elif otro and an in ('otro', 'explica'): v = 'angulo'
    elif not poco and not any(t['pruebas'] for t in T) and r / n <= .6 * p0 and (an in ('otro', 'explica') or nj >= 3): v = 'no'  # si casi nadie ha probado ese ángulo, no se descarta
    else: v = 'nose'
    seg = 'media' if (v == 'hazla' and len(pc) >= 2 and rj * 2 >= nj) or (v == 'no' and n >= 20) or (v == 'angulo' and lleno) else 'baja'
    if tope == 'alta' and seg == 'media' and len(pc) >= 3: seg = 'alta'
    # razones, con números
    q = []; casos = lambda n: f'{n} video' + ('' if n == 1 else 's'); rev = lambda n: 'ninguno reventó' if not n else 'reventó 1' if n == 1 else f'reventaron {n}'
    if an == 'charla': q.append('Es una transmisión, una plática o un video para relajarse, no una historia.')
    if pre and (cs or v == 'hazla'): q.append(f"{'Ya funcionó' if cs else 'No es el mismo asunto, pero con este tema y ángulo ya funcionó'}: «{pre[0]['titulo']}» hizo {num(pre[0]['vistas'])}, {vz(pre[0]['veces'])} veces lo normal de su canal." + (f' Hay {len(pre)} casos así en {len(pc)} canales.' if len(pc) > 1 else ' Es un solo canal: pudo ser suerte.'))
    if lleno: q.append(f"En español ya hay varios fuertes con este mismo ángulo. El más visto tiene {num(esp[0]['vistas'])}.")
    if v == 'angulo' and not lleno: q.append(f"Con {de}, el ángulo que sí tiene pruebas es «{otro['nombre']}»: «{otro['ejemplo']['titulo']}» hizo {num(otro['ejemplo']['vistas'])}, {vz(otro['ejemplo']['veces'])} veces lo normal de su canal.")
    if an == 'otro' and v != 'nose': q.append('No le encuentro un ángulo claro: dice el tema, pero no qué pasó ni qué pregunta contesta.')
    if nj and an != 'otro': q.append(f"{'Sin contar ese, con' if pre and pre[0].get('gancho') else 'Con'} {de} y el ángulo «{NOMBRE[an]}» hay {casos(nj)}: {rev(rj)}." + (' Son muy pocos para sacar una regla.' if nj < MIN_N else ''))
    if n: q.append(f"Sobre {de} hay {casos(n)} de {len(canales)} {'canal' if len(canales) == 1 else 'canales'}: {rev(r)}. Lo normal es {normal} de cada 100.")
    if not te and not cs: q.append('No reconozco de qué trata. Escríbela con el nombre del planeta, la nave o la cosa.')
    elif not n and not pre: q.append(f'No hay suficientes datos sobre {de} en los canales que reviso.')
    elif v == 'nose': q.append('No hay suficientes datos para decir que sí o que no.' if poco or nj < MIN_N else 'Los números salen parecidos a los de cualquier video: no alcanzan para decidir.')
    # en contra, qué lo haría cambiar, qué puede fallar
    malos = [a for a in mismo if a['angulo'] == an and a.get('veces') is not None and a['veces'] < 1 and a['dias'] >= DESDE] if an != 'otro' else []; peor = min(malos, key=lambda a: (a['veces'], a['id'])) if malos else None
    contra = f"El mismo ángulo también falló: «{peor['titulo']}» hizo {num(peor['vistas'])}, menos de lo normal de su canal." if v == 'hazla' and peor else 'La prueba viene de un solo canal. Un video puede reventar por la miniatura, la fecha o la suerte.' if v == 'hazla' and len(pc) < 2 else \
        f"Llegas tarde: el espacio ya lo tiene «{esp[0]['titulo']}»." if v == 'angulo' and lleno else 'Con el tema solo, nadie sabe por qué debería entrar a tu video.' if v == 'angulo' else \
        'Que otros hayan fallado no prueba que tu versión falle.' if v == 'no' else 'Sin casos parecidos, hacerla es apostar tiempo de producción a ciegas.' if v == 'nose' else 'Lo que le funcionó a otros canales no garantiza que le funcione a uno chico.'
    cambiaria = 'Ver dos videos más, de otros canales, con este ángulo y por debajo de lo normal.' if v == 'hazla' else 'Encontrar un caso en otro canal con este mismo asunto y ángulo que haya hecho 5 veces lo normal.' if v in ('no', 'nose') else 'Que me muestres qué dice tu video que no digan los que ya existen.' if lleno else 'Que el título diga qué pasó o qué consecuencia tuvo, no solo el tema.'
    falla = {'giro': 'Que el video cuente el hallazgo y deje la consecuencia para el final. La gente entra por las dos.', 'misterio': 'Que el misterio no se conteste o se conteste con «no se sabe» hasta el final.', 'nave': 'Salir tarde: estos temas se enfrían en días.', 'peligro': 'Exagerar el peligro. Si el video lo desmiente, la gente se va.', 'quepasaria': 'Repetir los mismos pasos que ya hicieron otros canales.', 'escala': 'Que sea una tabla de tamaños sin una pregunta que lleve al final.', 'hallazgo': 'Quedarse en la noticia, sin decir por qué importa.'}.get(an, 'Que se quede en explicación general y no se note qué tiene de nuevo.')
    ne = len([a for a in mismo if a['idioma'] == 'es']); comp = (f"En español hay {casos(len(esp))} con este mismo ángulo y 20 mil vistas o más. El mayor es «{esp[0]['titulo']}», con {num(esp[0]['vistas'])}." if esp else f'En español encontré {casos(ne)} sobre {de}, pero ninguno con este ángulo y 20 mil vistas.' if ne else f'No encontré videos en español sobre {de}.' if te or cs else 'No puedo comparar sin saber de qué trata.') + (' Solo reviso algunos canales: búscalo también en YouTube.' if te or cs else '')
    return dict(texto=texto, veredicto=v, dice=VEREDICTO[v], seguridad=seg, tema=te, conceptos=cs, angulo=an, angulo_nombre=NOMBRE[an], razones=q[:3], contra=contra, cambiaria=cambiaria, falla=falla, competencia=comp, angulos=T, n=n, r=r, nj=nj, rj=rj, normal=normal, p=round(z['p'], 4),
                medido=[f'{casos(n)} del mismo asunto y {nj} con el mismo ángulo.', f'{casos(len(pre))} con prueba fuerte: 5 veces lo normal y 20 mil vistas.', 'La competencia en español de los canales que reviso.'], opinion=['Qué ángulo tiene tu idea: lo decido por palabras y puedo equivocarme.', 'Que a ti te vaya parecido. Eso no se puede medir antes.'] + (['Cambiar de ángulo es consejo mío: en mis pruebas, los videos sin ángulo claro no salieron peor que los demás.'] if v == 'angulo' and not lleno else []), parecidos=[a['id'] for a in parecidos(texto, V)[:5]], otro=otro and otro['k'])


def revisa(idea, titulo, mini, V):
    """Revisión rápida del paquete. Son reglas: no entienden el sentido de una frase, y cuando no alcanza lo dicen."""
    idea, titulo, mini = (str(x or '').strip() for x in (idea, titulo or idea, mini)); C = []; todo = titulo + ' ' + mini
    pon = lambda k, estado, por, cambio='': C.append(dict(k=k, nombre=next(x['nombre'] for x in R['rubrica'] if x['k'] == k), estado=estado, por=por, cambio=cambio))
    wm, um = palabras(mini), utiles(mini); rt = {raiz(w) for w in utiles(titulo)}
    sirve = next((w for w in cosas(idea) + cosas(titulo) if raiz(w) not in rt), None); letra = next((m for m in re.findall(r'\w+', idea + ' ' + titulo) if plano(m) == sirve), sirve) if sirve else None
    pregunta = bool(re.search(r'posible|podria|quiza|\bpista|senal|\bsi\b|\?', plano(idea + ' ' + titulo))); prop = letra and (f'«¿{letra.upper()}?»' if pregunta else f'«{letra.upper()}»')
    arregla = f'Pon la cosa en la miniatura. Por ejemplo {prop}: sale de tu idea y no repite el título.' if prop else 'Pon en la miniatura el nombre de la cosa que se ve, y quítalo del título.'
    # 1. se entiende sola
    if not wm: pon('sola', 'nose', 'No escribiste el texto de la miniatura.', 'Escríbelo para poder revisarlo.')
    elif nombra(mini): pon('sola', 'bien', f"Nombra algo concreto: «{mini}».")
    elif any(SUSTANTIVO.search(w) and len(w) > 5 for w in um): pon('sola', 'nose', 'No puedo juzgar esto: no conozco esas palabras.', 'Enséñale solo la miniatura a alguien y pregúntale de qué trata.')
    else: pon('sola', 'falla', f'En «{mini}» no reconozco de qué cosa habla. Sin el título, la reacción es «¿qué cosa?».', arregla)
    # 2. curiosidad concreta
    an, p = angulo(titulo), plano(todo)
    if not nombra(todo): pon('curiosidad', 'falla', 'Hay misterio, pero no dice sobre qué.', 'Di en el título de qué planeta, nave o cosa hablas.')
    elif SOLO_TEMA.search(plano(titulo)) or len(utiles(titulo)) < 2: pon('curiosidad', 'falla', 'Es un tema, no una pregunta. No dice qué pasó ni qué voy a descubrir.', 'Cambia el tema por un hecho: qué encontraron, qué falló o qué cambió.')
    elif TENSION.search(p) or HALLAZGO.search(p) or GIRO.search(p) or an not in ('otro', 'explica', 'charla'): pon('curiosidad', 'bien', f"Hay algo concreto que contestar" + (f": {NOMBRE[an].lower()}." if an not in ('otro', 'explica', 'charla') else '.'))
    else: pon('curiosidad', 'nose', 'No puedo juzgar esto: no detecto cuál es la pregunta.', 'Escribe en una frase la pregunta que el video contesta. Si no sale, falta ángulo.')
    # 3. se completan
    rep = next((w for w in um if raiz(w) in rt), None)
    if not wm: pon('completan', 'nose', 'Falta el texto de la miniatura.')
    elif rep: pon('completan', 'falla', f'Los dos dicen «{rep}». La miniatura gasta espacio repitiendo.', f'Quita «{rep}» de uno de los dos.' + (f' La miniatura podría decir {prop}.' if prop else ''))
    elif C[0]['estado'] != 'bien': pon('completan', 'nose', 'No se repiten, pero no sé si se completan mientras la miniatura no nombre algo.')
    else: pon('completan', 'bien', 'No se repiten: cada uno dice algo distinto.')
    # 4. verdad: Radar no puede comprobar hechos
    ex = EXAGERA.search(p); pt = plano(titulo); num_ = re.findall(r'\d[\d.,]*', todo)
    if ex: pon('verdad', 'falla', f'Promete de más: «{ex[0]}».', 'Di solo lo que está comprobado. Si es una posibilidad, dilo como posibilidad.')
    else:
        q = (['que el hallazgo es real y quién lo publicó'] if HALLAZGO.search(pt) else []) + (['que la consecuencia sí pasó y por eso'] if GIRO.search(pt) else []) + ([f'el número {num_[0]}'] if num_ else [])
        pon('verdad', 'pendiente', 'Radar no puede comprobar hechos. Falta revisar ' + (', '.join(q) if q else 'cada afirmación con su fuente') + ', y que el video lo muestre en el primer minuto.', 'Busca la fuente original antes de producir.')
    # 5. se distingue en español
    cs = set(conceptos(titulo + ' ' + idea)); E = [a for a in V if a['idioma'] == 'es' and a['tema'] != 'fuera']; igual = max(E, key=lambda a: (len(rt & (x := {raiz(w) for w in utiles(a['titulo'])})) / max(1, len(rt | x)), a['id']), default=None)
    cerca = igual and len(rt & (x := {raiz(w) for w in utiles(igual['titulo'])})) / max(1, len(rt | x)); mm = sorted([a for a in E if cs & set(a['conceptos']) and a['angulo'] == an and an != 'otro' and a['vistas'] >= 20000], key=lambda a: (-a['vistas'], a['id']))
    if igual and cerca >= .5: pon('distinta', 'falla', f"Es casi igual a «{igual['titulo']}», de {igual['canal']}.", 'Cambia el hecho principal del título, no solo las palabras.')
    elif not cs: pon('distinta', 'nose', 'No puedo juzgar esto: no reconozco el asunto para compararlo.', 'Búscalo en YouTube en español.')
    elif mm: pon('distinta', 'nose', f"Ya hay {len(mm)} en español con el mismo asunto y ángulo. El mayor: «{mm[0]['titulo']}», con {num(mm[0]['vistas'])}.", 'Míralo y escribe qué dice tu video que ese no diga.')
    else: pon('distinta', 'bien', 'No encontré uno en español con el mismo asunto y ángulo. Solo reviso algunos canales.')
    # 6. se lee en el celular
    d = re.search(r'\w', titulo) and next((m.start() for m in re.finditer(r'\w+', titulo) if nombra(m[0])), None); mal = []
    if len(wm) > 4: mal.append((f'la miniatura tiene {len(wm)} palabras', 'Déjala en 4 palabras o menos.'))
    elif len(mini) > 24: mal.append(('el texto de la miniatura es largo', 'Usa palabras más cortas.'))
    if len(titulo) > 60: mal.append((f'el título tiene {len(titulo)} letras y se corta', 'Bájalo a 60 letras o menos.'))
    elif d is not None and d > 40: mal.append(('lo importante del título queda al final', 'Pon el nombre de la cosa en las primeras 45 letras.'))
    if mal: pon('celular', 'falla', (mal[0][0][0].upper() + mal[0][0][1:]) + (f' y {mal[1][0]}' if len(mal) > 1 else '') + '.', ' '.join(m[1] for m in mal))
    elif not wm: pon('celular', 'nose', 'Falta el texto de la miniatura.')
    else: pon('celular', 'bien', f"Miniatura de {len(wm)} {'palabra' if len(wm) == 1 else 'palabras'} y título de {len(titulo)} letras.")
    # primero el veredicto; un fallo en «se entiende sola» o en «es verdad» no se compensa
    F = {c['k']: c for c in C if c['estado'] == 'falla'}; peor = next((F[k] for k in ('sola', 'verdad', 'curiosidad', 'completan', 'celular', 'distinta') if k in F), None); dudas = [c for c in C if c['estado'] == 'nose' and c['k'] in ('sola', 'curiosidad')]
    v = 'no_asi' if 'sola' in F or 'verdad' in F else 'corrige' if F else 'duda' if dudas else 'pasa'; peor = peor or (dudas[0] if dudas else None)
    contra = peor['por'] if peor else 'No encontré una falla con reglas, pero las reglas no entienden el sentido. Puede sonar plano o raro y yo no lo noto.'
    return dict(veredicto=v, dice=PAQUETE[v], peor=peor and peor['nombre'], por=peor['por'] if peor else 'No le encontré fallas que se puedan revisar con reglas. Eso no es una aprobación: falta comprobar los datos y la revisión a fondo.', cambio=peor['cambio'] if peor else 'Pásalo a la revisión a fondo con Claude.', puntos=C, contra=contra, cambiaria='Enseñar solo la miniatura, tres segundos, a tres personas. Lo que digan ellas pesa más que esta revisión.')
