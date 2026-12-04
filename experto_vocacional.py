import math
import random
import sys
import time
import io
import tokenize
from pathlib import Path

import base_conocimiento as bc
from motor_inferencia import MotorInferencia, Regla, fmt_hecho


def construir_reglas():
    R = []

    R.append(Regla("A1",
                   si=(("puntaje", "?h", "?s", "?m", "?p", "?g"),
                       ("CMP", ">=", "?p", bc.UMBRAL_PCT)),
                   entonces=(("activo", "?h"),), cf_de="?g",
                   nota="puntaje >= 75 % del máximo, criterio de Herrera y Montes"))
    R.append(Regla("A2",
                   si=(("activo", "?h"), ("holland", "?h", "?t")),
                   entonces=(("tipo_holland", "?t"),),
                   nota="el hecho de interés pertenece a ese tipo de Holland"))

    for rid, pos, neg, car, nota in bc.REGLAS:
        si = tuple(("activo", h) for h in pos) + tuple(("NO", ("activo", h)) for h in neg)
        R.append(Regla(rid, si=si,
                       entonces=(("candidata", car), ("ruta", car, rid, len(pos))),
                       nota=nota))

    R.append(Regla("B1",
                   si=(("activo", "?r"), ("bloqueo", "?r", "?c")),
                   entonces=(("bloqueada", "?c"),),
                   nota="una restricción activa bloquea la carrera"))

    R.append(Regla("F1",
                   si=(("candidata", "?c"), ("NO", ("bloqueada", "?c"))),
                   entonces=(("recomendacion", "?c"),),
                   nota="candidata sin bloqueo"))
    R.append(Regla("F2",
                   si=(("candidata", "?c"),
                       ("EXISTE", ("bloqueada", "?c")),
                       ("EXISTE", ("redirige", "?c", "?a")),
                       ("NO", ("candidata", "?a")),
                       ("NO", ("bloqueada", "?a"))),
                   entonces=(("recomendacion", "?a"), ("redirigida", "?a", "?c")),
                   nota="carrera bloqueada: se redirige a la alternativa afín"))

    R.append(Regla("EV1",
                   si=(("EXISTE", ("recomendacion", "?c")),
                       ("MAXIMO", "?n", "?k", (("ruta", "?c", "?r", "?k"),))),
                   entonces=(("evidencia", "?c", "?n"),),
                   nota="cuántos hechos positivos respaldan la mejor ruta a la carrera"))
    R.append(Regla("EV2",
                   si=(("EXISTE", ("redirigida", "?a", "?c")),
                       ("MAXIMO", "?n", "?k", (("ruta", "?c", "?r", "?k"),))),
                   entonces=(("evidencia", "?a", "?n"),),
                   nota="una carrera redirigida hereda la evidencia de la bloqueada"))

    R.append(Regla("D1",
                   si=(("calib", "?i", "?v"), ("calibra", "?i", "?h"), ("usa", "?c", "?h"),
                       ("ES", "?d", ("*", bc.PESO_CALIB, ("/", ("-", "?v", 2.5), 1.5)))),
                   entonces=(("bono", "?c", "?i", "?d"),),
                   nota="el reactivo de calibración favorece a las carreras que piden ese hecho"))
    R.append(Regla("D2",
                   si=(("EXISTE", ("recomendacion", "?c")),
                       ("SUMA", "?t", "?d", (("bono", "?c", "?i", "?d"),))),
                   entonces=(("ajuste", "?c", "?t"),),
                   nota="suma de los bonos de calibración de la carrera"))
    R.append(Regla("P1",
                   si=(("calib", "?i", "?v"), ("CMP", ">=", "?v", bc.UMBRAL_PREFERENCIA),
                       ("describe", "?i", "?txt")),
                   entonces=(("preferencia", "?i", "?txt"),),
                   nota="condición de trabajo que la persona prefiere"))

    R.append(Regla("I1",
                   si=(("NO", ("recomendacion", "?c")),),
                   entonces=(("perfil_indefinido",),),
                   nota="ninguna regla produjo una recomendación"))
    puntaje = lambda h, p, sufijo: ("puntaje", h, "?s" + sufijo, "?m" + sufijo, p, "?g" + sufijo)
    R.append(Regla("IND1",
                   si=(("EXISTE", ("perfil_indefinido",)),
                       ("principal", "?h"), puntaje("?h", "?p", ""),
                       ("MAXIMO", "?max", "?q",
                        (("principal", "?x"), puntaje("?x", "?q", "2"))),
                       ("CMP", ">=", "?p", "?max")),
                   entonces=(("area_sugerida", "?h"),),
                   nota="el hecho con el puntaje más alto orienta la exploración"))
    R.append(Regla("IND2",
                   si=(("EXISTE", ("perfil_indefinido",)),
                       ("CUENTA", "?k", (("area_sugerida", "?x"),)),
                       ("CMP", "==", "?k", 1),
                       ("principal", "?h"), puntaje("?h", "?p", ""),
                       ("NO", ("area_sugerida", "?h")),
                       ("MAXIMO", "?seg", "?q",
                        (("principal", "?y"), puntaje("?y", "?q", "2"),
                         ("NO", ("area_sugerida", "?y")))),
                       ("CMP", ">=", "?p", "?seg")),
                   entonces=(("area_secundaria", "?h"),),
                   nota="si un solo hecho encabeza, también se sugiere el segundo"))

    R.append(Regla("AL1",
                   si=(("CUENTA", "?n", (("respuesta", "?i", "?v"),)),
                       ("SUMA", "?s", "?v", (("respuesta", "?i", "?v"),)),
                       ("ES", "?media", ("/", "?s", "?n")),
                       ("SUMA", "?q", "?x",
                        (("respuesta", "?i", "?v"),
                         ("ES", "?x", ("*", ("-", "?v", "?media"), ("-", "?v", "?media"))))),
                       ("CMP", "<", ("/", "?q", "?n"), bc.MIN_DESV ** 2)),
                   entonces=(("alerta", "uniforme"),),
                   nota="varianza de las respuestas menor que la mínima (respuesta automática)"))
    R.append(Regla("AL2",
                   si=(("CUENTA", "?n", (("activo", "?h"), ("principal", "?h"))),
                       ("CUENTA", "?t", (("principal", "?x"),)),
                       ("CMP", ">", ("/", "?n", "?t"), bc.MAX_ACTIVOS)),
                   entonces=(("alerta", "aquiescencia"),),
                   nota="casi todos los hechos activos (tendencia a decir que sí a todo)"))
    R.append(Regla("AL3",
                   si=(("par_control", "?a", "?b"),
                       ("respuesta", "?a", "?va"), ("respuesta", "?b", "?vb"),
                       ("CMP", ">=", ("abs", ("-", "?va", ("-", 5, "?vb"))), 2)),
                   entonces=(("alerta", "contradiccion", "?a", "?b"),),
                   nota="un reactivo y su versión invertida se contradicen"))
    return R


REGLAS_MOTOR = construir_reglas()
ESTRATOS = MotorInferencia(REGLAS_MOTOR).estrato

MENSAJES_ALERTA = {
    "uniforme": "Respuestas casi uniformes (posible respuesta automática).",
    "aquiescencia": "Casi todos los hechos quedaron activos (posible tendencia a responder que sí a todo).",
    "contradiccion": "Los reactivos {} y {} se contradicen.",
}


def validar_respuestas(resp):
    faltan = [n for n in bc.TEXTO if n not in resp]
    if faltan:
        raise ValueError(f"Faltan respuestas: {faltan[:10]}")
    malas = [n for n in bc.TEXTO
             if isinstance(resp[n], bool) or resp[n] not in (1, 2, 3, 4)]
    if malas:
        raise ValueError(f"Respuestas fuera de la escala 1-4 en los reactivos {malas[:10]}")


def cargar_hechos(m, resp):
    for h, items in bc.ITEMS.items():
        n = len(items)
        suma = sum(resp[i] for i in items)
        m.afirmar("puntaje", h, suma, 4 * n, suma / (4 * n), (suma - n) / (3 * n))
    for h in bc.PRINCIPALES:
        m.afirmar("principal", h)
    for h, t in bc.HOLLAND_DE_HECHO.items():
        m.afirmar("holland", h, t)
    for h, cs in bc.BLOQUEOS.items():
        for c in cs:
            m.afirmar("bloqueo", h, c)
    for c, alt in bc.REDIRECCION.items():
        m.afirmar("redirige", c, alt)
    for _, pos, _, car, _ in bc.REGLAS:
        for h in pos:
            m.afirmar("usa", car, h)
    for n, (_, h, desc) in bc.CALIBRACION.items():
        m.afirmar("calib", n, resp[n])
        m.afirmar("describe", n, desc)
        if h:
            m.afirmar("calibra", n, h)
    for n in bc.TEXTO:
        m.afirmar("respuesta", n, resp[n])
    for a, b in bc.PARES_CONTROL:
        m.afirmar("par_control", a, b)


def crear_sesion(resp):
    validar_respuestas(resp)
    m = MotorInferencia(REGLAS_MOTOR)
    cargar_hechos(m, resp)
    m.razonar()
    return m


def _num_carrera(c):
    return int(c[1:])


def _valor(m, predicado):
    return {h[1]: h[2] for h, _ in m.hechos(predicado)}


def resultado(m):
    pct = {h[1]: h[4] for h, _ in m.hechos("puntaje")}
    ajuste, evidencia, redirigida = (_valor(m, "ajuste"), _valor(m, "evidencia"),
                                     _valor(m, "redirigida"))
    recs = [{"carrera": h[1], "cf": cf, "ajuste": ajuste.get(h[1], 0.0),
             "puntaje": cf + ajuste.get(h[1], 0.0), "evidencia": evidencia.get(h[1], 0),
             "redirigida_de": redirigida.get(h[1])}
            for h, cf in m.hechos("recomendacion")]
    clave = lambda r: (round(r["puntaje"], 6), r["evidencia"])
    recs.sort(key=lambda r: (-clave(r)[0], -clave(r)[1], _num_carrera(r["carrera"])))
    for r in recs:
        r["empate"] = sum(clave(x) == clave(r) for x in recs) > 1
    alertas = [MENSAJES_ALERTA[h[1]].format(*h[2:]) for h, _ in m.hechos("alerta")]
    areas = ([h[1] for h, _ in m.hechos("area_sugerida")]
             + [h[1] for h, _ in m.hechos("area_secundaria")])
    return {
        "pct": pct, "recs": recs, "top3": recs[:3],
        "indefinido": m.existe("perfil_indefinido"),
        "bloqueadas": [h[1] for h, _ in m.hechos("bloqueada")],
        "holland": sorted(((h[1], cf) for h, cf in m.hechos("tipo_holland")),
                          key=lambda x: (-x[1], x[0])),
        "areas": sorted(areas, key=lambda h: (-pct[h], int(h[1:]))),
        "preferencias": [h[2] for h, _ in sorted(m.hechos("preferencia"))],
        "alertas": alertas,
    }


def puntos_faltantes(suma, maximo):
    return max(0, math.ceil(bc.UMBRAL_PCT * maximo - 1e-9) - suma)


def rutas(m, c, pct, nombres=None):
    nombre = (lambda h: nombres[h]) if nombres else (lambda h: h)
    lineas = []
    for a in sorted(m.aportes("candidata", c), key=lambda a: -a.cf):
        regla = m.por_id[a.regla]
        partes = [f"{nombre(p[1])} {pct[p[1]]:.0%}" for p in a.premisas]
        partes += [f"sin {nombre(cond[1][1])}" for cond in regla.si if cond[0] == "NO"]
        lineas.append(f"{a.regla}: " + ", ".join(partes))
    return lineas


def texto_areas(res, nombres=None):
    nombre = (lambda h: nombres[h].lower()) if nombres else (lambda h: f"{h} ({bc.HECHOS[h][1]})")
    areas = res["areas"]
    if len(areas) == len(bc.PRINCIPALES):
        return (f"Todos tus puntajes empatan en {res['pct'][areas[0]]:.0%}, así que no destaca "
                "ningún área. Conviene repetir el cuestionario con calma o hablar con un orientador.")
    lista = ", ".join(f"{nombre(h)} {res['pct'][h]:.0%}" for h in areas)
    campos = " / ".join(dict.fromkeys(bc.AREA_POR_HECHO[h] for h in areas))
    return f"Tus puntajes más altos: {lista}.\nÁrea para explorar: {campos}."


def explicar(m, res):
    out = [f"AVISO: {a} Resultado poco confiable." for a in res["alertas"]]
    if res["holland"]:
        out.append("Intereses RIASEC activos: " +
                   ", ".join(f"{t} ({cf:.0%})" for t, cf in res["holland"]))
    for c in res["bloqueadas"]:
        out.append(f"Filtro de exclusión: {bc.CARRERAS[c][0]} bloqueada por una restricción.")
    if res["preferencias"]:
        out.append("Condiciones de trabajo que prefieres: " + ", ".join(res["preferencias"]) + ".")
    if res["indefinido"]:
        out.append("Perfil indefinido: ninguna regla alcanzó el umbral.")
        out.append(texto_areas(res))
        return "\n".join(out)
    for k, r in enumerate(res["top3"], 1):
        c = r["carrera"]
        nombre, cine, _ = bc.CARRERAS[c]
        extra = f", calibración {r['ajuste']:+.2f}" if abs(r["ajuste"]) > 1e-9 else ""
        empate = "  (empate)" if r["empate"] else ""
        out.append(f"{k}. {nombre} (CINE-F {cine}) - afinidad {r['cf']:.0%}{extra}{empate}")
        origen = r["redirigida_de"]
        if origen:
            out.append(f"   redirigida desde {bc.CARRERAS[origen][0]} (bloqueada)")
        out += [f"   {linea}" for linea in rutas(m, origen or c, res["pct"])]
    if len(res["recs"]) > 3:
        out.append("Otras carreras compatibles: " +
                   ", ".join(bc.CARRERAS[r["carrera"]][0] for r in res["recs"][3:]) + ".")
    return "\n".join(out)


def normalizar_carrera(c):
    c = c.strip().upper()
    if c not in bc.CARRERAS:
        raise KeyError(f"No existe la carrera {c}. Usa C1 a C{len(bc.CARRERAS)}.")
    return c


def porque_no(m, c):
    c = normalizar_carrera(c)
    nombre = bc.CARRERAS[c][0]
    if m.existe("recomendacion", c):
        return [f"{nombre} sí está recomendada."]
    out = [f"{nombre}: no recomendada."]
    if m.existe("candidata", c):
        out.append("  Cumple una regla, pero una restricción la bloquea.")
        return out
    puntajes = {h[1]: h for h, _ in m.hechos("puntaje")}
    for r, estado in m.por_que_no("candidata", c):
        out.append(f"  {r.id}:")
        for cond, txt, ok in estado:
            if cond[0] == "NO":
                h = cond[1][1]
                marca = "cumple " if ok else "SOBRA  "
                detalle = "" if ok else f"   (la regla pide que no esté activo; tienes {puntajes[h][4]:.0%})"
                out.append(f"    {marca}NO activo({h}){detalle}")
            else:
                marca = "cumple " if ok else "FALTA  "
                detalle = ""
                if not ok:
                    _, h, suma, maximo, _, _ = puntajes[cond[1]]
                    detalle = f"   ({suma}/{maximo}; faltan {puntos_faltantes(suma, maximo)} puntos)"
                out.append(f"    {marca}{txt}{detalle}")
    return out


def aplicar_cuestionario():
    resp, actual = {}, None
    for n in sorted(bc.TEXTO):
        b = bc.bloque(n)
        if b != actual:
            actual = b
            print("\n--- " + bc.ENCABEZADOS[b] + " ---")
        while True:
            r = input(f"{n}. {bc.TEXTO[n]} [1-4]: ").strip()
            if r in ("1", "2", "3", "4"):
                resp[n] = int(r)
                break
            print("Responde con un número del 1 al 4.")
    m = crear_sesion(resp)
    res = resultado(m)
    print("\n=== Resultado ===")
    print(explicar(m, res))
    print("\nComandos: como C1 | porque C4 | traza | reglas | salir")
    while True:
        try:
            cmd = input("> ").strip().split()
        except EOFError:
            break
        if not cmd or cmd[0] == "salir":
            break
        try:
            if cmd[0] == "como" and len(cmd) > 1:
                print(*m.como("recomendacion", normalizar_carrera(cmd[1])), sep="\n")
            elif cmd[0] == "porque" and len(cmd) > 1:
                print(*porque_no(m, cmd[1]), sep="\n")
            elif cmd[0] == "traza":
                imprimir_traza(m.traza)
            elif cmd[0] == "reglas":
                print(m.listar_reglas())
            else:
                print("Comando no reconocido.")
        except KeyError as e:
            print(e.args[0])


def imprimir_traza(traza):
    for t in traza:
        nuevos = ", ".join(fmt_hecho(h) for h, nuevo, ch in t["producidos"] if nuevo or ch)
        print(f"ciclo {t['ciclo']:>3} e{t['estrato']} {t['regla']:<4} "
              f"(agenda {t['agenda']:>2}) cf {t['cf']:.2f} -> {nuevos}")


def perfil(altos=(), restriccion=False, base=1, calib=2):
    resp = {n: calib for n in bc.CALIBRACION}
    for h, items in bc.ITEMS.items():
        valor = 4 if h in altos else base
        if h in bc.RESTRICCIONES:
            valor = 4 if restriccion else 1
        for n in items:
            resp[n] = valor
    return resp


def perfil_aleatorio(rng):
    resp = {n: rng.randint(1, 4) for n in bc.CALIBRACION}
    for h, items in bc.ITEMS.items():
        nivel = rng.choice((1, 2, 2, 3, 3, 4))
        for n in items:
            resp[n] = min(4, max(1, nivel + rng.choice((-1, 0, 0, 1))))
    return resp


def contar_if(ruta):
    codigo = Path(ruta).read_text(encoding="utf-8")
    nombres = [t.string for t in tokenize.generate_tokens(io.StringIO(codigo).readline)
               if t.type == tokenize.NAME]
    return {k: nombres.count(k) for k in ("if", "elif", "else", "match", "case")}


def verificaciones():
    res_ok = []

    def caso(nombre, ok, detalle=""):
        res_ok.append((nombre, bool(ok), detalle))

    motor = Path(__file__).with_name("motor_inferencia.py")
    conteo = contar_if(motor)
    caso("El motor no usa if/elif/else/match", sum(conteo.values()) == 0, str(conteo))

    from motor_inferencia import MotorInferencia as M, Regla as Rg
    try:
        M([Rg("P", si=(("NO", ("q",)),), entonces=(("p",),)),
           Rg("Q", si=(("p",),), entonces=(("q",),))])
        caso("Rechaza una negación dentro de un ciclo", False)
    except ValueError:
        caso("Rechaza una negación dentro de un ciclo", True)

    m = M([Rg("P", si=(("NO", ("q",)),), entonces=(("p",),), prioridad=9),
           Rg("Q", si=(("r",),), entonces=(("q",),))])
    m.afirmar("r")
    m.razonar()
    caso("La negación espera a que su predicado esté completo",
         not m.existe("p") and m.existe("q"), f"estratos {m.estrato}")

    m = M([Rg("X", si=(("a", "?v"),), entonces=(("b",),), cf_de="?v"),
           Rg("Y", si=(("NO", ("b",)),), entonces=(("c",),))])
    m.afirmar("a", 0.0)
    m.razonar()
    caso("Un hecho con certeza 0 no cuenta como verdadero",
         not m.existe("b") and m.existe("c"))

    malo = perfil(("H1", "H2"))
    malo[bc.ITEMS["H2"][0]] = 7
    try:
        crear_sesion(malo)
        caso("Rechaza respuestas fuera de 1-4", False)
    except ValueError:
        caso("Rechaza respuestas fuera de 1-4", True)

    m = crear_sesion(perfil(("H3", "H10", "H4"), calib=3))
    orden = [r["carrera"] for r in resultado(m)["recs"]]
    caso("Perfil de Derecho: Derecho va primero", orden[:1] == ["C2"], str(orden))

    def afinidad_c3(rechazo):
        resp = perfil(("H8", "H11", "H1", "H4"), calib=2)
        for h in ("H8", "H11", "H1", "H4"):
            for n in bc.ITEMS[h]:
                resp[n] = 3
        resp[49] = resp[50] = rechazo
        m = crear_sesion(resp)
        return round(m.mem.cf(("recomendacion", "C3")), 3)
    sin, con = afinidad_c3(1), afinidad_c3(4)
    caso("Bloquear Medicina no sube la afinidad de Biotecnología", sin == con,
         f"sin rechazo {sin}, con rechazo {con}")

    m = crear_sesion(perfil(("H8", "H11", "H4"), True))
    caso("Medicina bloqueada se redirige a Biotecnología",
         m.existe("redirigida", "C3", "C11") and not m.existe("recomendacion", "C11"))

    m = crear_sesion(perfil(("H1", "H7"), calib=4))
    pide = {}
    for _, pos, _, car, _ in bc.REGLAS:
        pide.setdefault(car, set()).update(pos)
    ajenos = [fmt_hecho(h) for h, _ in m.hechos("bono")
              if bc.CALIBRACION[h[2]][1] not in pide[h[1]]]
    caso("La calibración solo suma a carreras que piden el hecho", not ajenos, str(ajenos))

    viejo = bc.UMBRAL_PCT
    bc.UMBRAL_PCT = 0.70
    caso("Puntos faltantes con umbral de 70 %", puntos_faltantes(8, 16) == 4,
         f"{puntos_faltantes(8, 16)} (deben ser 4: 12 - 8)")
    bc.UMBRAL_PCT = viejo

    m = crear_sesion(perfil(base=2))
    caso("Todo en 2: perfil indefinido con alerta",
         resultado(m)["indefinido"] and m.existe("alerta", "uniforme"))
    m = crear_sesion(perfil(tuple(bc.HECHOS), True))
    caso("Todo en 4: alerta de aquiescencia", m.existe("alerta", "aquiescencia"))

    resp = perfil(("H1", "H2"), calib=4)
    m = crear_sesion(resp)
    caso("Las 7 preguntas de calibración aparecen como preferencias",
         len(resultado(m)["preferencias"]) == 7)

    rng = random.Random(7)
    fallos = 0
    for _ in range(300):
        resp = perfil_aleatorio(rng)
        m = crear_sesion(resp)
        r = resultado(m)
        fallos += r["indefinido"] == bool(r["recs"])
        fallos += any(rec["carrera"] in r["bloqueadas"] for rec in r["recs"])
    caso("300 perfiles aleatorios sin contradicciones", fallos == 0, f"{fallos} fallos")
    return res_ok


def pruebas():
    print(*bc.validar_cuestionario(), sep="\n")
    bc.verificar_bc()

    print("\n=== Estratos calculados por el motor")
    por_estrato = {}
    for rid, e in ESTRATOS.items():
        por_estrato.setdefault(e, []).append(rid)
    for e in sorted(por_estrato):
        print(f"estrato {e}: {', '.join(por_estrato[e])}")

    casos = {
        "Computación (H1,H2)": perfil(("H1", "H2")),
        "Derecho (H3,H10,H4)": perfil(("H3", "H10", "H4")),
        "Biotecnología (H8,H11,H1)": perfil(("H8", "H11", "H1")),
        "Medicina (H8,H11,H4)": perfil(("H8", "H11", "H4")),
        "Medicina con aversión clínica (H8,H11,H4,H5)": perfil(("H8", "H11", "H4"), True),
        "Diseño (H12,H6)": perfil(("H12", "H6")),
        "Negocios (H13,H7,H3)": perfil(("H13", "H7", "H3")),
        "Todo en 2 (indefinido)": perfil(base=2),
        "Todo en 4 (aquiescencia)": perfil(tuple(bc.HECHOS), True),
    }
    for nombre, resp in casos.items():
        m = crear_sesion(resp)
        print(f"\n=== {nombre}   [{len(m.traza)} ciclos]")
        print(explicar(m, resultado(m)))

    print("\n=== Cadena completa de una recomendación (CÓMO)")
    m = crear_sesion(casos["Diseño (H12,H6)"])
    print(*m.como("recomendacion", "C8"), sep="\n")

    print("\n=== Por qué NO Arquitectura (revisando la memoria de trabajo)")
    m = crear_sesion(perfil(("H6", "H1"), calib=2))
    print(*porque_no(m, "C4"), sep="\n")
    print(*porque_no(m, "c5"), sep="\n")

    print("\n=== Traza del perfil Medicina con aversión (primeros y últimos disparos)")
    m = crear_sesion(casos["Medicina con aversión clínica (H8,H11,H4,H5)"])
    imprimir_traza(m.traza[:6] + m.traza[-8:])

    print("\n=== Verificaciones")
    t0 = time.time()
    resultados = verificaciones()
    for nombre, ok, detalle in resultados:
        print(f"[{'OK' if ok else 'FALLA'}] {nombre}" + (f"  -> {detalle}" if detalle else ""))
    aprobadas = sum(ok for _, ok, _ in resultados)
    print(f"{aprobadas}/{len(resultados)} verificaciones aprobadas ({time.time() - t0:.1f} s)")


if __name__ == "__main__":
    modo = sys.argv[1] if len(sys.argv) > 1 else ""
    if modo == "aplicar":
        aplicar_cuestionario()
    elif modo == "reglas":
        print(MotorInferencia(REGLAS_MOTOR).listar_reglas())
    else:
        pruebas()
