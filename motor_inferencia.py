import operator
from collections import namedtuple
from dataclasses import dataclass
from functools import reduce

EPS = 1e-9
OPERADORES = {">=": operator.ge, "<=": operator.le, ">": operator.gt,
              "<": operator.lt, "==": operator.eq, "!=": operator.ne}
FUNCIONES = {"+": operator.add, "-": operator.sub, "*": operator.mul,
             "/": operator.truediv, "min": min, "max": max, "abs": abs}
INFIJOS = ("+", "-", "*", "/")


def _elegir(condicion, si_verdadero, si_falso):
    return {True: si_verdadero, False: si_falso}[bool(condicion)]


def _nada(*_):
    return None


def _vacio(*_):
    return iter(())


def _lanzar(excepcion):
    def lanzar(*_):
        raise excepcion
    return lanzar


def _exigir(condicion, excepcion):
    _elegir(condicion, _nada, _lanzar(excepcion))()


def es_var(t):
    return isinstance(t, str) and t.startswith("?")


def clase(t):
    return _elegir(es_var(t), "var", _elegir(isinstance(t, tuple), "tupla", "constante"))


def caminar(t, s):
    while es_var(t) and t in s:
        t = s[t]
    return t


def _ligar_a(a, b, s):
    return {**s, a: b}


def _ligar_b(a, b, s):
    return {**s, b: a}


def _falla(a, b, s):
    return None


def _devolver(a, b, s):
    return s


def _paso(s, par):
    return _elegir(s is None, _falla, unificar)(par[0], par[1], s)


def _plegar(a, b, s):
    return reduce(_paso, zip(a, b), s)


def _unificar_tuplas(a, b, s):
    return _elegir(len(a) == len(b), _plegar, _falla)(a, b, s)


_UNIFICAR = {
    ("var", "var"): _ligar_a, ("var", "tupla"): _ligar_a, ("var", "constante"): _ligar_a,
    ("tupla", "var"): _ligar_b, ("constante", "var"): _ligar_b,
    ("tupla", "tupla"): _unificar_tuplas,
    ("tupla", "constante"): _falla, ("constante", "tupla"): _falla,
    ("constante", "constante"): _falla,
}


def _unificar_distintos(a, b, s):
    return _UNIFICAR[(clase(a), clase(b))](a, b, s)


def unificar(a, b, s):
    a, b = caminar(a, s), caminar(b, s)
    return _elegir(a == b, _devolver, _unificar_distintos)(a, b, s)


_APLICAR = {
    "tupla": lambda t, s: tuple(aplicar(x, s) for x in t),
    "var": lambda t, s: t,
    "constante": lambda t, s: t,
}


def aplicar(t, s):
    t = caminar(t, s)
    return _APLICAR[clase(t)](t, s)


_VARIABLES = {
    "var": lambda t: (t,),
    "tupla": lambda t: tuple(v for x in t for v in variables(x)),
    "constante": lambda t: (),
}


def variables(t):
    return _VARIABLES[clase(t)](t)


def _evaluar_compuesta(e, s):
    op, *args = e
    return FUNCIONES[op](*[evaluar_expr(a, s) for a in args])


def _sin_ligar(e, s):
    raise ValueError(f"variable sin ligar: {e}")


_EVALUAR = {"tupla": _evaluar_compuesta, "var": _sin_ligar,
            "constante": lambda e, s: e}


def evaluar_expr(e, s):
    e = caminar(e, s)
    return _EVALUAR[clase(e)](e, s)


def firma(s):
    return tuple(sorted(s.items(), key=lambda kv: kv[0]))


def _num(x):
    return _elegir(isinstance(x, float), lambda v: f"{v:.2f}", str)(x)


def _fmt_compuesta(e):
    op, *args = e
    infijo = lambda: "(" + f" {op} ".join(fmt_expr(a) for a in args) + ")"
    prefijo = lambda: f"{op}(" + ", ".join(fmt_expr(a) for a in args) + ")"
    return _elegir(op in INFIJOS, infijo, prefijo)()


def fmt_expr(e):
    return _elegir(isinstance(e, tuple), _fmt_compuesta, _num)(e)


def fmt_hecho(h):
    simple = lambda: str(h[0])
    compuesto = lambda: f"{h[0]}(" + ", ".join(_num(x) for x in h[1:]) + ")"
    return _elegir(len(h) == 1, simple, compuesto)()


def _fmt_conj(conds):
    return "[" + " Y ".join(fmt_cond(c) for c in conds) + "]"


_FMT_COND = {
    "NO": lambda c: "NO " + fmt_hecho(c[1]),
    "EXISTE": lambda c: "existe " + fmt_hecho(c[1]),
    "CMP": lambda c: f"{fmt_expr(c[2])} {c[1]} {fmt_expr(c[3])}",
    "ES": lambda c: f"{_num(c[1])} es {fmt_expr(c[2])}",
    "CUENTA": lambda c: f"{_num(c[1])} es la cantidad de {_fmt_conj(c[2])}",
    "SUMA": lambda c: f"{_num(c[1])} es la suma de {fmt_expr(c[2])} en {_fmt_conj(c[3])}",
    "MAXIMO": lambda c: f"{_num(c[1])} es el máximo de {fmt_expr(c[2])} en {_fmt_conj(c[3])}",
}


def fmt_cond(c):
    return _FMT_COND.get(c[0], fmt_hecho)(c)


@dataclass(frozen=True)
class Regla:
    id: str
    si: tuple
    entonces: tuple
    cf: float = 1.0
    cf_de: object = 1.0
    prioridad: int = 0
    nota: str = ""

    def __str__(self):
        cond = " Y ".join(fmt_cond(c) for c in self.si)
        concl = " Y ".join(fmt_hecho(c) for c in self.entonces)
        extra = _elegir(self.cf_de == 1.0, "", f" x {fmt_expr(self.cf_de)}")
        return f"{self.id}: SI {cond}\n      ENTONCES {concl}  [cf {self.cf:g}{extra}]"


def _completos(conds):
    return [(p, True) for c in conds for p, _ in predicados(c)]


_PREDICADOS = {
    "NO": lambda c: [(c[1][0], True)],
    "EXISTE": lambda c: [(c[1][0], False)],
    "CMP": lambda c: [],
    "ES": lambda c: [],
    "CUENTA": lambda c: _completos(c[2]),
    "SUMA": lambda c: _completos(c[3]),
    "MAXIMO": lambda c: _completos(c[3]),
}


def predicados(c):
    return _PREDICADOS.get(c[0], lambda c: [(c[0], False)])(c)


def estratificar(reglas):
    preds = ({p for r in reglas for c in r.si for p, _ in predicados(c)}
             | {h[0] for r in reglas for h in r.entonces})
    nivel = dict.fromkeys(preds, 0)
    limite = len(preds)
    cambio = True
    while cambio:
        cambio = False
        for r in reglas:
            requerido = max([nivel[h[0]] for h in r.entonces]
                            + [nivel[p] + completo
                               for c in r.si for p, completo in predicados(c)])
            _exigir(requerido <= limite, ValueError(
                f"La base no es estratificable: la regla {r.id} niega o agrega un "
                f"predicado que depende de su propia conclusión."))
            for h in r.entonces:
                cambio = cambio or nivel[h[0]] != requerido
                nivel[h[0]] = requerido
    por_regla = {r.id: max(nivel[h[0]] for h in r.entonces) for r in reglas}
    return por_regla, nivel


Aporte = namedtuple("Aporte", "cf premisas regla ligaduras")


def combinar(cfs):
    return reduce(lambda total, c: total + c - total * c, cfs, 0.0)


def _validar_cf(cf, origen):
    _exigir(-EPS <= cf <= 1 + EPS, ValueError(
        f"Certeza fuera de 0..1 ({cf}) en {origen}. Revisa los datos de entrada."))


class MemoriaDeTrabajo:

    def __init__(self):
        self.entradas = {}
        self.indice = {}
        self.reloj = 0

    def _nueva(self, hecho):
        self.reloj += 1
        e = {"dato": False, "cf_dato": 0.0, "aportes": {}, "cf": 0.0, "t": self.reloj}
        self.entradas[hecho] = e
        self.indice.setdefault(hecho[0], []).append(hecho)
        return e

    def _entrada(self, hecho):
        existente = lambda h: self.entradas[h]
        return _elegir(hecho in self.entradas, existente, self._nueva)(hecho)

    def _recalcular(self, e):
        nuevo = combinar([a.cf for a in e["aportes"].values()] + [e["cf_dato"]])
        cambio = abs(nuevo - e["cf"]) > EPS
        e["cf"] = nuevo
        return cambio

    def observar(self, hecho, cf=1.0):
        _validar_cf(cf, fmt_hecho(hecho))
        e = self._entrada(hecho)
        e["dato"], e["cf_dato"] = True, cf
        self._recalcular(e)

    def aportar(self, hecho, clave, aporte):
        nuevo = hecho not in self.entradas
        e = self._entrada(hecho)
        e["aportes"][clave] = aporte
        cambio = self._recalcular(e)
        avanza = cambio and not nuevo
        self.reloj += avanza
        e["t"] = _elegir(avanza, self.reloj, e["t"])
        return nuevo, cambio

    def cf(self, hecho):
        return self.entradas.get(hecho, {"cf": 0.0})["cf"]

    def t(self, hecho):
        return self.entradas[hecho]["t"]

    def vigente(self, hecho):
        return self.cf(hecho) > EPS

    def vigentes(self, predicado):
        return list(filter(self.vigente, self.indice.get(predicado, ())))


def emparejar(conds, mem, s=None, premisas=(), pesadas=()):
    s = _elegir(s is None, {}, s)
    return _elegir(len(conds) == 0, _fin, _siguiente)(conds, mem, s, premisas, pesadas)


def _fin(conds, mem, s, premisas, pesadas):
    return iter([(s, premisas, pesadas)])


def _siguiente(conds, mem, s, premisas, pesadas):
    c, resto = conds[0], conds[1:]
    return CONDICIONES.get(c[0], _cond_patron)(c, resto, mem, s, premisas, pesadas)


def _continuar(s2, resto, mem, premisas, pesadas):
    return _elegir(s2 is None, _vacio, emparejar)(resto, mem, s2, premisas, pesadas)


def _cond_patron(c, resto, mem, s, premisas, pesadas):
    for h in mem.vigentes(c[0]):
        yield from _continuar(unificar(c, h, s), resto, mem, premisas + (h,), pesadas + (h,))


def _cond_existe(c, resto, mem, s, premisas, pesadas):
    patron = c[1]
    for h in mem.vigentes(patron[0]):
        yield from _continuar(unificar(patron, h, s), resto, mem, premisas + (h,), pesadas)


def _cond_no(c, resto, mem, s, premisas, pesadas):
    patron = c[1]
    hay = any(unificar(patron, h, s) is not None for h in mem.vigentes(patron[0]))
    return _elegir(hay, _vacio, emparejar)(resto, mem, s, premisas, pesadas)


def _cond_cmp(c, resto, mem, s, premisas, pesadas):
    se_cumple = OPERADORES[c[1]](evaluar_expr(c[2], s), evaluar_expr(c[3], s))
    return _elegir(se_cumple, emparejar, _vacio)(resto, mem, s, premisas, pesadas)


def _cond_es(c, resto, mem, s, premisas, pesadas):
    return _continuar(unificar(c[1], evaluar_expr(c[2], s), s), resto, mem, premisas, pesadas)


def _cond_cuenta(c, resto, mem, s, premisas, pesadas):
    n = sum(1 for _ in emparejar(c[2], mem, s))
    return _continuar(unificar(c[1], n, s), resto, mem, premisas, pesadas)


def _cond_suma(c, resto, mem, s, premisas, pesadas):
    total = sum(evaluar_expr(c[2], s2) for s2, _, _ in emparejar(c[3], mem, s))
    return _continuar(unificar(c[1], total, s), resto, mem, premisas, pesadas)


def _ligar_maximo(var, valores, resto, mem, s, premisas, pesadas):
    return _continuar(unificar(var, max(valores), s), resto, mem, premisas, pesadas)


def _cond_maximo(c, resto, mem, s, premisas, pesadas):
    valores = [evaluar_expr(c[2], s2) for s2, _, _ in emparejar(c[3], mem, s)]
    return _elegir(len(valores) == 0, _vacio, _ligar_maximo)(
        c[1], valores, resto, mem, s, premisas, pesadas)


CONDICIONES = {
    "NO": _cond_no, "EXISTE": _cond_existe, "CMP": _cond_cmp, "ES": _cond_es,
    "CUENTA": _cond_cuenta, "SUMA": _cond_suma, "MAXIMO": _cond_maximo,
}


Activacion = namedtuple("Activacion", "regla s premisas pesadas cf clave orden")


def _activaciones(r, mem, posicion):
    for s, premisas, pesadas in emparejar(r.si, mem):
        cf = (r.cf * min((mem.cf(h) for h in pesadas), default=1.0)
              * evaluar_expr(r.cf_de, s))
        reciente = max((mem.t(h) for h in premisas), default=0)
        orden = (r.prioridad, len(r.si), reciente, -posicion[r.id])
        yield Activacion(r, s, premisas, pesadas, cf, (r.id, firma(s)), orden)


def armar_agenda(grupo, mem, disparadas, posicion):
    todas = (a for r in grupo for a in _activaciones(r, mem, posicion))
    pendiente = lambda a: a.cf > EPS and abs(disparadas.get(a.clave, -1.0) - a.cf) > EPS
    return list(filter(pendiente, todas))


def _cerrado(hecho, regla_id):
    _exigir(len(variables(hecho)) == 0, ValueError(
        f"{regla_id}: la conclusión {fmt_hecho(hecho)} tiene variables sin ligar"))
    return hecho


def disparar(act, mem, disparadas):
    r = act.regla
    _validar_cf(act.cf, f"la regla {r.id}")
    producidos = []
    for k, concl in enumerate(r.entonces):
        hecho = _cerrado(aplicar(concl, act.s), r.id)
        aporte = Aporte(act.cf, act.premisas, r.id, act.s)
        nuevo, cambio = mem.aportar(hecho, act.clave + (k,), aporte)
        producidos.append((hecho, nuevo, cambio))
    disparadas[act.clave] = act.cf
    return producidos


def encadenar_adelante(reglas, estratos, mem, max_ciclos=20000):
    traza, disparadas = [], {}
    posicion = {r.id: i for i, r in enumerate(reglas)}
    for estrato in sorted(set(estratos.values())):
        grupo = list(filter(lambda r: estratos[r.id] == estrato, reglas))
        while agenda := armar_agenda(grupo, mem, disparadas, posicion):
            elegida = max(agenda, key=lambda a: a.orden)
            _exigir(len(traza) < max_ciclos,
                    RuntimeError("Se excedió el máximo de ciclos de inferencia"))
            producidos = disparar(elegida, mem, disparadas)
            traza.append({"ciclo": len(traza) + 1, "regla": elegida.regla.id,
                          "estrato": estrato, "cf": elegida.cf,
                          "premisas": elegida.premisas, "producidos": producidos,
                          "agenda": len(agenda)})
    return traza


_PREFIJO_EXPLICACION = {"NO": "y no existe ", "CMP": "y se cumple ", "ES": "y se calcula ",
                        "CUENTA": "y se calcula ", "SUMA": "y se calcula ",
                        "MAXIMO": "y se calcula "}
_SIN_PATRON = {"NO": lambda c, s: fmt_hecho(aplicar(c[1], s))}


def texto_condicion(c, s):
    return _SIN_PATRON.get(c[0], lambda c, s: fmt_cond(aplicar(c, s)))(c, s)


def _como_ausente(hecho, e, mem, por_id, nivel, max_nivel, sangria):
    return [f"{sangria}{fmt_hecho(hecho)}  (no se dedujo)"]


def _como_dato(hecho, e, mem, por_id, nivel, max_nivel, sangria):
    return [f"{sangria}{fmt_hecho(hecho)}  <- dato de entrada"]


def _ramas(e, mem, por_id, nivel, max_nivel, sangria):
    lineas = []
    for a in sorted(e["aportes"].values(), key=lambda a: -a.cf):
        r = por_id[a.regla]
        nota = _elegir(r.nota == "", "", f" ({r.nota})")
        lineas.append(f"{sangria}  por {a.regla}{nota}, cf {a.cf:.2f}")
        extras = filter(lambda c: c[0] in _PREFIJO_EXPLICACION, r.si)
        lineas += [f"{sangria}      {_PREFIJO_EXPLICACION[c[0]]}{texto_condicion(c, a.ligaduras)}"
                   for c in extras]
        for p in a.premisas:
            lineas += como(p, mem, por_id, nivel + 2, max_nivel)
    return lineas


def _como_deducido(hecho, e, mem, por_id, nivel, max_nivel, sangria):
    cabecera = [f"{sangria}{fmt_hecho(hecho)}  [cf {e['cf']:.2f}]"]
    hojas = _elegir(nivel >= max_nivel, lambda *_: [], _ramas)
    return cabecera + hojas(e, mem, por_id, nivel, max_nivel, sangria)


def _como_presente(hecho, e, mem, por_id, nivel, max_nivel, sangria):
    return _elegir(len(e["aportes"]) == 0, _como_dato, _como_deducido)(
        hecho, e, mem, por_id, nivel, max_nivel, sangria)


def como(hecho, mem, por_id, nivel=0, max_nivel=12):
    e = mem.entradas.get(hecho)
    return _elegir(e is None, _como_ausente, _como_presente)(
        hecho, e, mem, por_id, nivel, max_nivel, "    " * nivel)


def _soluciones_de(c, mem, s):
    try:
        return list(emparejar((c,), mem, s))
    except ValueError:
        return []


def _revisar_regla(r, s, mem):
    estado = []
    for c in r.si:
        sols = _soluciones_de(c, mem, s)
        cumple = len(sols) > 0
        s = _elegir(cumple, lambda: sols[0][0], lambda: s)()
        estado.append((c, texto_condicion(c, s), cumple))
    return [(r, estado)]


def diagnosticar(meta, reglas, mem):
    resultado = []
    for r in reglas:
        for cabeza in r.entonces:
            s = unificar(meta, cabeza, {})
            resultado += _elegir(s is None, lambda *_: [], _revisar_regla)(r, s, mem)
    return resultado


class MotorInferencia:

    def __init__(self, reglas):
        self.reglas = tuple(reglas)
        self.por_id = {r.id: r for r in self.reglas}
        _exigir(len(self.por_id) == len(self.reglas),
                ValueError("Hay reglas con el mismo id"))
        self.estrato, self.nivel_predicado = estratificar(self.reglas)
        self.mem = MemoriaDeTrabajo()
        self.traza = []

    def afirmar(self, *hecho, cf=1.0):
        self.mem.observar(tuple(hecho), cf)

    def razonar(self):
        self.traza = encadenar_adelante(self.reglas, self.estrato, self.mem)
        return self.traza

    def hechos(self, predicado):
        return [(h, self.mem.cf(h)) for h in self.mem.vigentes(predicado)]

    def existe(self, *hecho):
        return self.mem.vigente(tuple(hecho))

    def aportes(self, *hecho):
        vacia = {"aportes": {}}
        return list(self.mem.entradas.get(tuple(hecho), vacia)["aportes"].values())

    def como(self, *hecho):
        return como(tuple(hecho), self.mem, self.por_id)

    def por_que_no(self, *meta):
        return diagnosticar(tuple(meta), self.reglas, self.mem)

    def listar_reglas(self):
        return "\n".join(f"[estrato {self.estrato[r.id]}] {r}" for r in self.reglas)
