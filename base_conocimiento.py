from itertools import product

HECHOS = {
    "H1": ("APT", "Razonamiento lógico-matemático y cálculo cuantitativo",
           "H&M: aptitud de Cálculo (Cl)"),
    "H2": ("INT", "Desarrollo de software, algoritmos y tecnología digital",
           "Holland I (O*NET: tecnologías de la información). H&M no tiene escala equivalente"),
    "H3": ("APT", "Habilidad verbal, redacción y argumentación",
           "H&M: aptitud Verbal (V)"),
    "H4": ("INT", "Servicio social, empatía y ayuda interpersonal",
           "H&M: interés Servicio Social (SS); Holland S"),
    "H5": ("RES", "Aversión a ambientes clínicos, hospitales y fluidos biológicos",
           "[DISEÑO] criterio de exclusión; sin escala en las fuentes"),
    "H6": ("APT", "Capacidad espacial y representación tridimensional",
           "H&M: Mecánico Constructiva (parcial). Las fuentes no traen escala 'espacial'"),
    "H7": ("INT", "Preferencia por procesos estructurados, orden y administración",
           "H&M: Organización y Oficina (Og); Holland C"),
    "H8": ("INT", "Investigación científica y experimentación",
           "H&M: interés Científico (Ct); Holland I"),
    "H9": ("APT", "Destreza técnica, manual y manejo de mecanismos/herramientas",
           "H&M: Destreza Manual (DM) y Mecánico Constructiva (MC); Holland R"),
    "H10": ("INT", "Interés en leyes, marco normativo y pensamiento crítico",
            "Holland E (O*NET agrupa derecho en Enterprising). H&M sin escala equivalente"),
    "H11": ("INT", "Ciencias naturales y seres vivos (biología, plantas, animales, campo)",
            "H&M: Aire Libre (Al, parcial); Holland R (plantas/animales) e I (biología)"),
    "H12": ("INT", "Interés artístico-plástico: formas, colores, diseño",
            "H&M: Artístico Plástica (AP); Holland A"),
    "H13": ("INT", "Interés ejecutivo-persuasivo: dirigir, vender, negociar",
            "H&M: Ejecutivo Persuasivo (EP); Holland E"),
}

CARRERAS = {
    "C1": ("Ingeniería en Computación / Sistemas", "0613", "06 TIC"),
    "C2": ("Licenciatura en Derecho", "0421", "04 Administración de empresas y derecho"),
    "C3": ("Ingeniería Biotecnológica", "051 (confirmar 0511/0512 en CMPE 2016)",
           "05 Ciencias naturales, matemática y estadística"),
    "C4": ("Arquitectura", "0731", "07 Ingeniería, industria y construcción"),
    "C5": ("Licenciatura en Contaduría Pública", "0411", "04 Administración de empresas y derecho"),
    "C6": ("Licenciatura en Negocios Internacionales", "041 (detallado por confirmar)",
           "04 Administración de empresas y derecho"),
    "C7": ("Ingeniería Agrónoma", "0811", "08 Agricultura, silvicultura, pesca y veterinaria"),
    "C8": ("Licenciatura en Diseño Gráfico", "0211", "02 Artes y humanidades"),
    "C9": ("Licenciatura en Psicología", "0313", "03 Ciencias sociales, periodismo e información"),
    "C10": ("Licenciatura en Filosofía y Letras", "0288 (0223 + 0232)", "02 Artes y humanidades"),
    "C11": ("Medicina", "0912 (no verificado en esta revisión)", "09 Salud y bienestar"),
}

REGLAS = [
    ("R1", ("H1", "H2"), (), "C1",
     "Holland I (analista de sistemas, TI); H&M Cl. H9 sale: CINE 0613 es software, no hardware"),
    ("R2", ("H3", "H10", "H4"), (), "C2",
     "Holland E (derecho) + S; H&M V. [DISEÑO] H4 como tercera condición"),
    ("R3", ("H8", "H11", "H1"), (), "C3",
     "Holland I (biólogo, químico); H&M Ct y Cl. La exclusión de Medicina va en BLOQUEOS"),
    ("R4", ("H6", "H1", "H9"), (), "C4",
     "H&M Mecánico Constructiva ('proyectar objetos'); CINE 0731 en campo 07"),
    ("R4b", ("H6", "H12", "H1"), (), "C4",
     "[DISEÑO] ruta creativa: H&M AP + Holland A (diseño aplicado). Validar con experto"),
    ("R5", ("H1", "H7"), ("H2",), "C5",
     "Holland C (numérico, ordenado). [DISEÑO] NO H2 sirve de desempate con C1"),
    ("R6", ("H13", "H7", "H3"), (), "C6",
     "Holland E (negocios, ventas, administración); H&M EP. Reemplaza H4 por H13"),
    ("R7", ("H11", "H9"), ("H7",), "C7",
     "H&M Al + DM; Holland R (plantas, animales, aire libre). [DISEÑO] NO H7"),
    ("R8", ("H12", "H6"), (), "C8",
     "Holland A (artista gráfico); H&M AP; CINE 0211 incluye diseño gráfico"),
    ("R8b", ("H12", "H2"), (), "C8",
     "CINE 0211 incluye gráficos por computadora y diseño de medios interactivos"),
    ("R9", ("H4", "H3", "H8"), (), "C9",
     "H&M SS, V y Ct; Holland S + I (CINE 0313: mente y conducta)"),
    ("R10", ("H3", "H10"), ("H1",), "C10",
     "H&M V; CINE 0223 filosofía. [DISEÑO] H10 y NO H1"),
    ("R11", ("H8", "H11", "H4"), (), "C11",
     "Holland I (médico) + S. H5 la bloquea mediante BLOQUEOS y redirige a C3"),
]

BLOQUEOS = {"H5": ("C11",)}
REDIRECCION = {"C11": "C3"}

CUESTIONARIO = {
    "H1": [
        (1, "¿Qué tan hábil eres para resolver problemas matemáticos complejos o ecuaciones?"),
        (2, "¿Qué tan fácil te resulta identificar patrones lógicos o secuencias numéricas?"),
        (3, "¿Qué tan rápido comprendes conceptos cuantitativos, estadísticas y análisis de datos?"),
        (4, "Ante un problema lógico difícil, ¿qué tanta confianza tienes para resolverlo?"),
    ],
    "H3": [
        (5, "¿Qué tan hábil te consideras para redactar ensayos con coherencia y vocabulario amplio?"),
        (6, "¿Qué tan hábil eres para defender tu punto de vista con argumentos ordenados en una discusión?"),
        (7, "¿Qué tan buena es tu comprensión lectora al analizar textos densos o filosóficos?"),
        (8, "¿Qué tan claro eres al explicar ideas difíciles, por escrito o en voz alta?"),
    ],
    "H6": [
        (9, "¿Qué tan fácil puedes imaginar cómo se vería un objeto 3D si lo rotaras?"),
        (10, "¿Qué tan hábil eres para interpretar planos arquitectónicos o esquemas geométricos?"),
        (11, "¿Qué tan bien estimas a simple vista las medidas y proporciones de un espacio o un objeto?"),
        (12, "Al entrar a un espacio vacío, ¿qué tan fácil visualizas cómo distribuir estructuras?"),
    ],
    "H9": [
        (13, "¿Qué tan hábil eres para utilizar herramientas manuales o instrumentos de medición?"),
        (14, "Cuando un aparato falla, ¿qué tan fácil deduces qué pieza está fallando?"),
        (15, "¿Qué tanta precisión manual tienes para armar maquetas o circuitos físicos?"),
        (16, "¿Qué tan fácil comprendes el funcionamiento físico de motores o mecanismos?"),
    ],
    "H2": [
        (17, "¿Qué tanto te gustaría aprender lenguajes de programación para crear aplicaciones?"),
        (18, "¿Qué tanto disfrutas explorar cómo funcionan las redes, los sistemas o la ciberseguridad?"),
        (19, "¿Qué tanto interés sientes por entender cómo funcionan los algoritmos?"),
        (20, "¿Qué tanto te gustaría trabajar en un entorno digital resolviendo fallos de código?"),
    ],
    "H4": [
        (21, "¿Qué tanto disfrutas escuchar problemas personales para brindar apoyo y orientación?"),
        (22, "¿Qué tanto te gustaría participar en proyectos comunitarios o de bienestar social?"),
        (23, "¿Qué tanta satisfacción sientes al enseñar, capacitar o guiar a otras personas?"),
        (24, "¿Qué tanto prefieres un trabajo centrado en el trato humano directo y empático?"),
    ],
    "H7": [
        (25, "¿Qué tanto disfrutas organizar información en hojas de cálculo o controlar presupuestos?"),
        (26, "¿Qué tanto disfrutas llevar registros ordenados y exactos de documentos, inventarios o cuentas?"),
        (27, "¿Qué tanta comodidad sientes trabajando bajo normas y procedimientos claros?"),
        (28, "¿Qué tanto te gusta revisar datos o documentos para encontrar errores o inconsistencias?"),
    ],
    "H8": [
        (29, "¿Qué tanto te apasiona realizar experimentos en laboratorios de ciencias?"),
        (30, "¿Qué tanta curiosidad sientes por descubrir por qué ocurren los fenómenos y cuáles son sus causas?"),
        (31, "¿Qué tanto disfrutas leer divulgación científica o sobre nuevos descubrimientos?"),
        (32, "¿Qué tanto te gustaría descubrir nuevos materiales, fármacos o leyes naturales?"),
    ],
    "H10": [
        (33, "¿Qué tanto te interesa conocer cómo funcionan las leyes, los juicios y los derechos?"),
        (34, "¿Qué tanto disfrutas analizar problemáticas políticas, sociales o debates éticos?"),
        (35, "¿Qué tanto te gustaría representar legalmente a personas o redactar contratos?"),
        (36, "¿Qué tanto disfrutas razonar si una norma o una decisión es justa y está bien fundamentada?"),
    ],
    "H11": [
        (37, "¿Qué tanto interés sientes por estudiar los seres vivos, la genética o los ecosistemas?"),
        (38, "¿Qué tanto te interesa entender cómo crecen y se desarrollan las plantas, los cultivos o los animales?"),
        (39, "¿Qué tanto te importa cuidar el medio ambiente y los recursos naturales?"),
        (40, "¿Qué tanto te gustaría mejorar cómo se producen los alimentos?"),
    ],
    "H12": [
        (41, "¿Qué tanto disfrutas dibujar, pintar o diseñar composiciones visuales?"),
        (42, "¿Qué tanto te gusta combinar colores, formas y letras para que algo se vea bien?"),
        (43, "¿Qué tanto te gustaría crear carteles, logotipos o piezas gráficas?"),
        (44, "¿Qué tanto disfrutas editar imágenes, video o diseños en programas digitales?"),
    ],
    "H13": [
        (45, "¿Qué tanto te gusta convencer a otras personas de apoyar una idea o un proyecto?"),
        (46, "¿Qué tanto disfrutarías vender un producto o servicio, o negociar un acuerdo?"),
        (47, "¿Qué tanto te gustaría dirigir y coordinar a un grupo para lograr una meta?"),
        (48, "¿Qué tanto te llama la atención analizar mercados, oportunidades de negocio o comercio entre países?"),
    ],
    "H5": [
        (49, "¿Qué tanta incomodidad o rechazo te provoca ver sangre, heridas o fluidos corporales?"),
        (50, "¿Qué tanto te desagrada trabajar en hospitales o clínicas atendiendo emergencias?"),
    ],
}

CALIB_TEXTOS = [
    ("¿Qué tanto prefieres un trabajo al aire libre o en el campo, en lugar de una oficina?",
     "H11", "trabajo al aire libre o en el campo"),
    ("¿Qué tan bien manejas la presión, los plazos ajustados y las situaciones de emergencia?",
     None, "manejas bien la presión y las emergencias"),
    ("¿Qué tanto prefieres trabajar de forma autónoma, decidiendo tú cómo hacer las cosas?",
     None, "trabajo autónomo"),
    ("¿Qué tanto prefieres trabajar en equipo, repartiendo tareas y decidiendo en grupo?",
     None, "trabajo en equipo"),
    ("¿Qué tanto te gustaría que tu trabajo incluya trato directo con animales?",
     "H11", "trato directo con animales"),
    ("¿Qué tanta tolerancia tienes al riesgo económico, como invertir en un negocio sin ganancia segura?",
     "H13", "toleras el riesgo económico"),
    ("¿Qué tanto te sientes cómodo leyendo y escribiendo grandes cantidades de texto cada semana?",
     "H3", "leer y escribir mucho"),
]
UMBRAL_PREFERENCIA = 3

ITEMS = {h: [n for n, _ in lista] for h, lista in CUESTIONARIO.items()}
TEXTO = {n: t for lista in CUESTIONARIO.values() for n, t in lista}
CALIBRACION = {}
for _i, (_t, _h, _d) in enumerate(CALIB_TEXTOS):
    _n = 51 + _i
    CALIBRACION[_n] = (_t, _h, _d)
    TEXTO[_n] = _t
_SIGUIENTE = max(TEXTO) + 1

ENCABEZADOS = {
    "APT": "APTITUDES: qué tan hábil eres (1 = nada, 2 = poco, 3 = bastante, 4 = mucho)",
    "INT": "INTERESES: qué tanto te gusta (1 = nada, 2 = poco, 3 = bastante, 4 = mucho)",
    "RES": "RECHAZOS (1 = nada, 2 = poco, 3 = bastante, 4 = mucho)",
    "CAL": "TU TRABAJO IDEAL (1 = nada, 2 = poco, 3 = bastante, 4 = mucho)",
}


def bloque(n):
    if n in CALIBRACION:
        return "CAL"
    return next(HECHOS[h][0] for h, its in ITEMS.items() if n in its)


def validar_cuestionario():
    problemas = []
    if sorted(TEXTO) != list(range(1, _SIGUIENTE)):
        problemas.append("La numeración no es continua desde 1.")
    for h in HECHOS:
        esperado = 2 if h in RESTRICCIONES else 4
        if len(ITEMS.get(h, [])) != esperado:
            problemas.append(f"{h}: {len(ITEMS.get(h, []))} reactivos (se esperaban {esperado}).")
    if len(set(TEXTO.values())) != len(TEXTO):
        problemas.append("Hay reactivos con texto repetido.")
    orden = [bloque(n) for n in sorted(TEXTO)]
    saltos = sum(1 for x, y in zip(orden, orden[1:]) if x != y)
    if saltos > 3:
        problemas.append("Los bloques de la escala están mezclados.")
    for n, (_, h, _) in CALIBRACION.items():
        if h is not None and h not in HECHOS:
            problemas.append(f"El reactivo {n} apunta a un hecho que no existe ({h}).")
    return problemas or ["Cuestionario consistente: %d reactivos." % len(TEXTO)]


UMBRAL_PCT = 0.75
RESTRICCIONES = tuple(h for h, d in HECHOS.items() if d[0] == "RES")
PRINCIPALES = tuple(h for h in HECHOS if h not in RESTRICCIONES)
PESO_CALIB = 0.03
MAX_ACTIVOS = 0.70
MIN_DESV = 0.35
PARES_CONTROL = []

AREA_POR_HECHO = {
    "H1": "ciencias exactas e ingeniería", "H2": "tecnologías de la información",
    "H3": "humanidades y comunicación", "H4": "ciencias sociales y de la conducta",
    "H6": "diseño y construcción", "H7": "negocios y administración",
    "H8": "ciencias naturales", "H9": "ingenierías y oficios técnicos",
    "H10": "derecho y ciencias sociales", "H11": "ciencias de la vida y agropecuarias",
    "H12": "artes y diseño", "H13": "negocios y gestión",
}


HOLLAND_DE_HECHO = {
    "H2": "I", "H4": "S", "H7": "C", "H8": "I",
    "H10": "E", "H11": "R", "H12": "A", "H13": "E",
}

NOMBRE_CORTO = {
    "H1": "Razonamiento lógico-matemático", "H2": "Tecnología y programación",
    "H3": "Habilidad verbal", "H4": "Servicio social y empatía",
    "H5": "Rechazo a ambientes clínicos", "H6": "Capacidad espacial",
    "H7": "Orden y administración", "H8": "Curiosidad científica",
    "H9": "Destreza técnica y manual", "H10": "Leyes y pensamiento crítico",
    "H11": "Ciencias naturales y seres vivos", "H12": "Interés artístico",
    "H13": "Liderazgo y negocios",
}

def verificar_bc():
    print("== Verificación de la base de conocimiento ==")
    hechos_princ = list(PRINCIPALES)

    for rid, pos, neg, car, _ in REGLAS:
        if set(pos) & set(neg):
            print(f"[contradicción interna] {rid} pide {set(pos) & set(neg)} y su negación")

    for i, a in enumerate(REGLAS):
        for b in REGLAS[i + 1:]:
            if a[3] != b[3]:
                continue
            A, B = (set(a[1]), set(a[2])), (set(b[1]), set(b[2]))
            if A == B:
                print(f"[duplicada] {a[0]} = {b[0]}")
            elif A[0] <= B[0] and A[1] <= B[1]:
                print(f"[subsumida] {b[0]} queda cubierta por {a[0]} (misma carrera)")
            elif B[0] <= A[0] and B[1] <= A[1]:
                print(f"[subsumida] {a[0]} queda cubierta por {b[0]} (misma carrera)")

    con_regla = {r[3] for r in REGLAS}
    for c in CARRERAS:
        if c not in con_regla:
            print(f"[carrera sin regla] {c}")
    usados = {h for r in REGLAS for h in r[1] + r[2]} | set(BLOQUEOS)
    for h in HECHOS:
        if h not in usados:
            print(f"[hecho sin uso] {h}")

    excluyentes, compatibles = [], []
    for i, a in enumerate(REGLAS):
        for b in REGLAS[i + 1:]:
            if a[3] == b[3]:
                continue
            choque = (set(a[1]) & set(b[2])) | (set(b[1]) & set(a[2]))
            (excluyentes if choque else compatibles).append((a[0], b[0]))
    print(f"[solapamiento] {len(compatibles)} pares de reglas pueden activarse a la vez; "
          f"{len(excluyentes)} son mutuamente excluyentes: {excluyentes}")

    sin_regla, conteo = 0, {}
    total = 0
    for combo in product([False, True], repeat=len(hechos_princ)):
        base = dict(zip(hechos_princ, combo))
        for h5 in (False, True):
            v = dict(base, H5=h5)
            total += 1
            bloqueadas = {c for r_, cs in BLOQUEOS.items() if v[r_] for c in cs}
            act = [r[3] for r in REGLAS
                   if all(v[h] for h in r[1]) and not any(v[h] for h in r[2])]
            act = [REDIRECCION.get(c, c) if c in bloqueadas else c for c in act]
            act = [c for c in act if c not in bloqueadas]
            if not act:
                sin_regla += 1
            conteo[len(set(act))] = conteo.get(len(set(act)), 0) + 1
    print(f"[cobertura] de {total} combinaciones de hechos, {sin_regla} "
          f"({sin_regla / total:.0%}) no activan ninguna regla (perfil indefinido)")
    print("[distribución] carreras activadas por combinación:",
          dict(sorted(conteo.items())))

    positivos = {h for r in REGLAS for h in r[1]}
    for n, (_, h, _) in CALIBRACION.items():
        if h is not None and h not in positivos:
            print(f"[calibración] el reactivo {n} apunta a {h}, que ninguna regla pide")
