import json
import re
import tkinter as tk
from tkinter import filedialog, messagebox, scrolledtext, ttk

import base_conocimiento as bc
import experto_vocacional as ev
from motor_inferencia import fmt_cond, fmt_hecho

FONDO = "#f4f6f8"
ACENTO = "#2f5d8a"
ALERTA = "#9a3412"
TEXTO_SEC = "#5b6670"

NOMBRES = bc.NOMBRE_CORTO
TIPOS_HOLLAND = {"R": "Realista", "I": "Investigador", "A": "Artístico",
                 "S": "Social", "E": "Emprendedor", "C": "Convencional"}
ESCALA = ((1, "Nada"), (2, "Poco"), (3, "Bastante"), (4, "Mucho"))
TAM_PAGINA = {"APT": 8, "INT": 8, "RES": 2, "CAL": 7}


def variar(resp):
    out = dict(resp)
    for n, v in out.items():
        if n % 6 == 0 and v < 4:
            out[n] = v + 1
        elif n % 5 == 0 and v == 4:
            out[n] = v - 1
    return out


EJEMPLOS = {
    "Computación": lambda: variar(ev.perfil(("H1", "H2"), calib=3)),
    "Derecho": lambda: variar(ev.perfil(("H3", "H10", "H4"), calib=3)),
    "Biotecnología": lambda: variar(ev.perfil(("H8", "H11", "H1"), calib=3)),
    "Medicina con rechazo clínico": lambda: variar(ev.perfil(("H8", "H11", "H4"), True, calib=3)),
    "Diseño gráfico": lambda: variar(ev.perfil(("H12", "H6"), calib=3)),
    "Negocios internacionales": lambda: variar(ev.perfil(("H13", "H7", "H3"), calib=3)),
    "Perfil indefinido": lambda: variar(ev.perfil(base=2, calib=2)),
}


class MarcoDesplazable(ttk.Frame):

    def __init__(self, padre):
        super().__init__(padre)
        self.canvas = tk.Canvas(self, highlightthickness=0, background=FONDO)
        barra = ttk.Scrollbar(self, orient="vertical", command=self.canvas.yview)
        self.canvas.configure(yscrollcommand=barra.set)
        barra.pack(side="right", fill="y")
        self.canvas.pack(side="left", fill="both", expand=True)
        self.interior = ttk.Frame(self.canvas)
        self.ventana = self.canvas.create_window((0, 0), window=self.interior, anchor="nw")
        self.interior.bind("<Configure>", lambda e: self.canvas.configure(
            scrollregion=self.canvas.bbox("all")))
        self.canvas.bind("<Configure>", lambda e: self.canvas.itemconfigure(
            self.ventana, width=e.width))
        self.canvas.bind("<Enter>", self._activar)
        self.canvas.bind("<Leave>", self._desactivar)

    def _activar(self, _):
        self.canvas.bind_all("<MouseWheel>", self._rueda)
        self.canvas.bind_all("<Button-4>", self._rueda)
        self.canvas.bind_all("<Button-5>", self._rueda)

    def _desactivar(self, _):
        for ev_ in ("<MouseWheel>", "<Button-4>", "<Button-5>"):
            self.canvas.unbind_all(ev_)

    def _rueda(self, e):
        if e.num == 4:
            d = -1
        elif e.num == 5:
            d = 1
        else:
            d = -1 if e.delta > 0 else 1
        self.canvas.yview_scroll(d, "units")

    def arriba(self):
        self.canvas.yview_moveto(0)

    def vaciar(self):
        for w in self.interior.winfo_children():
            w.destroy()


class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Orientación vocacional - Sistema experto")
        self.geometry("1040x720")
        self.minsize(900, 620)
        self.configure(background=FONDO)
        self._estilos()
        self.vars = {n: tk.IntVar(value=0) for n in bc.TEXTO}
        self.paginas = self._construir_paginas()
        self.pagina = 0
        self.motor = None
        self.res = None
        self._menu()
        self.nb = ttk.Notebook(self)
        self.nb.pack(fill="both", expand=True, padx=10, pady=10)
        self._tab_cuestionario()
        self._tab_resultado()
        self._tab_explicacion()
        self._tab_reglas()
        self._tab_traza()
        self._habilitar_resultados(False)
        self.mostrar_pagina(0)

    def _estilos(self):
        st = ttk.Style(self)
        if "clam" in st.theme_names():
            st.theme_use("clam")
        st.configure(".", background=FONDO)
        st.configure("TFrame", background=FONDO)
        st.configure("TLabel", background=FONDO)
        st.configure("TRadiobutton", background=FONDO)
        st.configure("TNotebook", background=FONDO)
        st.configure("Titulo.TLabel", font=("TkDefaultFont", 15, "bold"), foreground=ACENTO)
        st.configure("Sub.TLabel", foreground=TEXTO_SEC)
        st.configure("Alerta.TLabel", foreground=ALERTA, font=("TkDefaultFont", 10, "bold"))
        st.configure("Pregunta.TLabel", font=("TkDefaultFont", 10))
        st.configure("Accion.TButton", font=("TkDefaultFont", 10, "bold"))
        st.configure("Afinidad.Horizontal.TProgressbar", troughcolor="#dfe5ea",
                     background=ACENTO)

    def _menu(self):
        barra = tk.Menu(self)
        archivo = tk.Menu(barra, tearoff=0)
        archivo.add_command(label="Guardar respuestas...", command=self.guardar_respuestas)
        archivo.add_command(label="Cargar respuestas...", command=self.cargar_respuestas)
        archivo.add_command(label="Exportar resultado...", command=self.exportar)
        archivo.add_separator()
        archivo.add_command(label="Nueva evaluación", command=self.nueva)
        archivo.add_command(label="Salir", command=self.destroy)
        barra.add_cascade(label="Archivo", menu=archivo)
        ejemplos = tk.Menu(barra, tearoff=0)
        for nombre in EJEMPLOS:
            ejemplos.add_command(label=nombre,
                                 command=lambda n=nombre: self.cargar_ejemplo(n))
        barra.add_cascade(label="Ejemplos", menu=ejemplos)
        ayuda = tk.Menu(barra, tearoff=0)
        ayuda.add_command(label="Acerca de y alcances", command=self.acerca_de)
        barra.add_cascade(label="Ayuda", menu=ayuda)
        self.config(menu=barra)

    def _construir_paginas(self):
        paginas, actual, bloque = [], None, None
        for n in sorted(bc.TEXTO):
            b = bc.bloque(n)
            if b != bloque or len(actual) >= TAM_PAGINA[b]:
                actual, bloque = [], b
                paginas.append((b, actual))
            actual.append(n)
        return paginas

    def _tab_cuestionario(self):
        tab = ttk.Frame(self.nb, padding=12)
        self.nb.add(tab, text="Cuestionario")
        self.tab_cuest = tab
        self.lbl_bloque = ttk.Label(tab, style="Titulo.TLabel")
        self.lbl_bloque.pack(anchor="w")
        self.lbl_pagina = ttk.Label(tab, style="Sub.TLabel")
        self.lbl_pagina.pack(anchor="w", pady=(0, 6))
        fila = ttk.Frame(tab)
        fila.pack(fill="x", pady=(0, 8))
        self.barra = ttk.Progressbar(fila, maximum=len(bc.TEXTO),
                                     style="Afinidad.Horizontal.TProgressbar")
        self.barra.pack(side="left", fill="x", expand=True)
        self.lbl_avance = ttk.Label(fila, style="Sub.TLabel", width=18, anchor="e")
        self.lbl_avance.pack(side="left", padx=(8, 0))
        self.lista = MarcoDesplazable(tab)
        self.lista.pack(fill="both", expand=True)
        nav = ttk.Frame(tab)
        nav.pack(fill="x", pady=(8, 0))
        self.btn_ant = ttk.Button(nav, text="< Anterior", command=lambda: self.mover(-1))
        self.btn_ant.pack(side="left")
        self.btn_sig = ttk.Button(nav, text="Siguiente >", command=lambda: self.mover(1))
        self.btn_sig.pack(side="left", padx=6)
        self.btn_calc = ttk.Button(nav, text="Calcular resultado", style="Accion.TButton",
                                   command=self.calcular)
        self.btn_calc.pack(side="right")

    def mostrar_pagina(self, i):
        self.pagina = max(0, min(i, len(self.paginas) - 1))
        bloque, numeros = self.paginas[self.pagina]
        self.lbl_bloque.configure(text=bc.ENCABEZADOS[bloque].split(" (")[0].capitalize())
        self.lbl_pagina.configure(
            text=f"{bc.ENCABEZADOS[bloque].split(' (')[1].rstrip(')').capitalize()}  ·  "
                 f"Página {self.pagina + 1} de {len(self.paginas)}")
        self.lista.vaciar()
        ancho = max(500, self.lista.winfo_width() - 60)
        for n in numeros:
            marco = ttk.Frame(self.lista.interior, padding=(4, 8))
            marco.pack(fill="x")
            ttk.Label(marco, text=f"{n}. {bc.TEXTO[n]}", style="Pregunta.TLabel",
                      wraplength=ancho, justify="left").pack(anchor="w")
            opciones = ttk.Frame(marco)
            opciones.pack(anchor="w", pady=(4, 0))
            for valor, texto in ESCALA:
                ttk.Radiobutton(opciones, text=texto, value=valor, variable=self.vars[n],
                                command=self.actualizar_avance).pack(side="left", padx=(0, 18))
            ttk.Separator(self.lista.interior).pack(fill="x")
        self.lista.arriba()
        self.btn_ant.state(["!disabled"] if self.pagina > 0 else ["disabled"])
        self.btn_sig.state(["!disabled"] if self.pagina < len(self.paginas) - 1 else ["disabled"])
        self.actualizar_avance()

    def mover(self, d):
        self.mostrar_pagina(self.pagina + d)

    def respondidas(self):
        return sum(1 for v in self.vars.values() if v.get() != 0)

    def actualizar_avance(self):
        r = self.respondidas()
        self.barra["value"] = r
        self.lbl_avance.configure(text=f"Respondidas {r}/{len(bc.TEXTO)}")
        self.btn_calc.state(["!disabled"] if r == len(bc.TEXTO) else ["disabled"])

    def ir_a_pregunta(self, n):
        for i, (_, nums) in enumerate(self.paginas):
            if n in nums:
                self.nb.select(self.tab_cuest)
                self.mostrar_pagina(i)
                return

    def calcular(self):
        faltan = [n for n in sorted(bc.TEXTO) if self.vars[n].get() == 0]
        if faltan:
            messagebox.showwarning("Faltan respuestas",
                                   f"Faltan {len(faltan)} preguntas. Te llevo a la primera ({faltan[0]}).")
            self.ir_a_pregunta(faltan[0])
            return
        resp = {n: self.vars[n].get() for n in bc.TEXTO}
        try:
            self.motor = ev.crear_sesion(resp)
        except ValueError as e:
            messagebox.showerror("Respuestas no válidas", str(e))
            return
        self.res = ev.resultado(self.motor)
        self._poblar_resultado()
        self._poblar_explicacion()
        self._poblar_traza()
        self._habilitar_resultados(True)
        self.nb.select(self.tab_res)

    def _habilitar_resultados(self, activo):
        for tab in (self.tab_res, self.tab_exp, self.tab_traza):
            self.nb.tab(tab, state="normal" if activo else "disabled")

    def _tab_resultado(self):
        tab = ttk.Frame(self.nb, padding=12)
        self.nb.add(tab, text="Resultado")
        self.tab_res = tab
        self.marco_res = MarcoDesplazable(tab)
        self.marco_res.pack(fill="both", expand=True)
        pie = ttk.Frame(tab)
        pie.pack(fill="x", pady=(8, 0))
        ttk.Button(pie, text="Explicar una carrera...",
                   command=lambda: self.nb.select(self.tab_exp)).pack(side="left")
        ttk.Button(pie, text="Exportar resultado...", command=self.exportar).pack(side="left", padx=6)
        ttk.Button(pie, text="Nueva evaluación", command=self.nueva).pack(side="right")

    def _detalle(self, rec):
        out = []
        origen = rec["redirigida_de"]
        if origen:
            out.append(f"Redirigida: {bc.CARRERAS[origen][0]} quedó bloqueada por tu rechazo "
                       f"a ambientes clínicos; esta es la alternativa afín.")
        for linea in ev.rutas(self.motor, origen or rec["carrera"], self.res["pct"], NOMBRES):
            out.append("Regla " + linea)
        if abs(rec["ajuste"]) > 1e-9:
            out.append(f"Ajuste por tus condiciones de trabajo: {rec['ajuste']:+.2f}")
        return out

    def _poblar_resultado(self):
        res = self.res
        cont = self.marco_res
        cont.vaciar()
        inte = cont.interior
        ttk.Label(inte, text="Tu orientación", style="Titulo.TLabel").pack(anchor="w", pady=(0, 6))
        for a in res["alertas"]:
            ttk.Label(inte, text=f"Aviso: {a} El resultado es poco confiable.",
                      style="Alerta.TLabel", wraplength=800, justify="left").pack(anchor="w", pady=2)
        if res["holland"]:
            tipos = ", ".join(TIPOS_HOLLAND[t] for t, _ in res["holland"])
            ttk.Label(inte, text=f"Intereses predominantes (RIASEC): {tipos}",
                      style="Sub.TLabel").pack(anchor="w", pady=(0, 4))
        for c in res["bloqueadas"]:
            ttk.Label(inte, text=f"Filtro de exclusión: {bc.CARRERAS[c][0]} quedó bloqueada "
                                 f"por tu rechazo a ambientes clínicos.",
                      style="Sub.TLabel", wraplength=800, justify="left").pack(anchor="w", pady=(0, 4))
        if res["preferencias"]:
            ttk.Label(inte, text="Condiciones de trabajo que prefieres: "
                                 + ", ".join(res["preferencias"]) + ".",
                      style="Sub.TLabel", wraplength=800, justify="left").pack(anchor="w", pady=(0, 4))
        if res["indefinido"]:
            caja = tk.Frame(inte, background="white", highlightbackground="#cfd6dc",
                            highlightthickness=1, padx=14, pady=12)
            caja.pack(fill="x", pady=8)
            tk.Label(caja, text="Perfil indefinido", font=("TkDefaultFont", 12, "bold"),
                     background="white", foreground=ACENTO).pack(anchor="w")
            tk.Label(caja, background="white", justify="left", wraplength=780, text=(
                "Ninguna regla alcanzó el umbral.\n" + ev.texto_areas(res, NOMBRES))
                     ).pack(anchor="w", pady=(6, 0))
            return
        for k, r in enumerate(res["top3"], 1):
            c = r["carrera"]
            nombre, cine, _ = bc.CARRERAS[c]
            caja = tk.Frame(inte, background="white", highlightbackground="#cfd6dc",
                            highlightthickness=1, padx=14, pady=12)
            caja.pack(fill="x", pady=6)
            empate = "   (empate)" if r["empate"] else ""
            tk.Label(caja, text=f"{k}. {nombre}{empate}", font=("TkDefaultFont", 12, "bold"),
                     background="white", foreground=ACENTO).pack(anchor="w")
            tk.Label(caja, text=f"CINE-F 2013: {cine}", background="white",
                     foreground=TEXTO_SEC).pack(anchor="w")
            fila = tk.Frame(caja, background="white")
            fila.pack(fill="x", pady=6)
            barra = ttk.Progressbar(fila, maximum=100, value=round(r["cf"] * 100),
                                    style="Afinidad.Horizontal.TProgressbar")
            barra.pack(side="left", fill="x", expand=True)
            tk.Label(fila, text=f"Afinidad {r['cf']:.0%}", background="white",
                     width=14, anchor="e").pack(side="left", padx=(8, 0))
            for linea in self._detalle(r):
                tk.Label(caja, text=linea, background="white", justify="left",
                         wraplength=780, anchor="w").pack(anchor="w")
            ttk.Button(caja, text="¿Cómo se llegó a esto?",
                       command=lambda cc=c: self.explicar_carrera(cc)).pack(anchor="w", pady=(8, 0))
        if len(res["recs"]) > 3:
            otras = ", ".join(bc.CARRERAS[r["carrera"]][0] for r in res["recs"][3:])
            ttk.Label(inte, text=f"Otras carreras compatibles: {otras}. Puedes ver su "
                                 f"justificación en la pestaña Explicación.",
                      style="Sub.TLabel", wraplength=800, justify="left").pack(anchor="w", pady=6)
        cont.arriba()

    def _tab_explicacion(self):
        tab = ttk.Frame(self.nb, padding=12)
        self.nb.add(tab, text="Explicación")
        self.tab_exp = tab
        ttk.Label(tab, text="Explicación", style="Titulo.TLabel").pack(anchor="w")
        ttk.Label(tab, style="Sub.TLabel", wraplength=900, justify="left", text=(
            "Elige una carrera. Si salió recomendada verás el árbol completo de cómo se dedujo. "
            "Si no salió, verás qué condición de cada regla faltó y cuántos puntos. Las dos "
            "cosas se leen de lo que dedujo el encadenamiento hacia adelante.")).pack(anchor="w", pady=(0, 8))
        fila = ttk.Frame(tab)
        fila.pack(fill="x")
        self.combo = ttk.Combobox(fila, state="readonly", width=60,
                                  values=[f"{c} · {v[0]}" for c, v in bc.CARRERAS.items()])
        self.combo.pack(side="left")
        self.combo.current(0)
        ttk.Button(fila, text="Explicar", style="Accion.TButton",
                   command=self.explicar_seleccion).pack(side="left", padx=8)
        self.salida_exp = scrolledtext.ScrolledText(tab, wrap="word", font="TkFixedFont",
                                                    state="disabled", height=20)
        self.salida_exp.pack(fill="both", expand=True, pady=(8, 0))

    def _poblar_explicacion(self):
        self._escribir(self.salida_exp, "Elige una carrera y pulsa Explicar.")

    def _escribir(self, caja, texto):
        caja.configure(state="normal")
        caja.delete("1.0", "end")
        caja.insert("1.0", texto)
        caja.configure(state="disabled")

    def explicar_carrera(self, c):
        for i, v in enumerate(self.combo["values"]):
            if v.startswith(c + " "):
                self.combo.current(i)
        self.nb.select(self.tab_exp)
        self.explicar_seleccion()

    @staticmethod
    def _humanizar(lineas):
        return [re.sub(r"activo\((H\d+)\)", lambda m: f"{NOMBRES[m.group(1)]} [{m.group(1)}]", l)
                for l in lineas]

    def explicar_seleccion(self):
        if not self.motor:
            return
        c = self.combo.get().split(" ")[0]
        nombre = bc.CARRERAS[c][0]
        if self.motor.existe("recomendacion", c):
            lineas = [f"{nombre}: SÍ recomendada.", "",
                      "Árbol de justificación (de la conclusión hacia los datos):", ""]
            lineas += self.motor.como("recomendacion", c)
            regla_ids = {a.regla for a in self.motor.aportes("candidata", c)}
            for rid in sorted(regla_ids):
                nota = self.motor.por_id[rid].nota
                if nota:
                    lineas += ["", f"Respaldo de {rid}: {nota}"]
        else:
            lineas = ev.porque_no(self.motor, c)
        self._escribir(self.salida_exp, "\n".join(self._humanizar(lineas)))

    def _tab_reglas(self):
        tab = ttk.Frame(self.nb, padding=12)
        self.nb.add(tab, text="Reglas")
        ttk.Label(tab, text="Base de conocimiento", style="Titulo.TLabel").pack(anchor="w")
        ttk.Label(tab, style="Sub.TLabel", text=(
            "El motor calcula solo los estratos: una regla que niega o cuenta un predicado va "
            "después de las que lo producen. La columna Respaldo dice en qué fuente se apoya "
            "cada regla; [DISEÑO] marca decisiones del autor.")
                  ).pack(anchor="w", pady=(0, 8))
        cols = ("id", "estrato", "si", "entonces", "cf", "nota")
        tabla = ttk.Treeview(tab, columns=cols, show="headings")
        for col, txt, ancho in (("id", "Regla", 55), ("estrato", "Est.", 40),
                                ("si", "SI", 330), ("entonces", "ENTONCES", 190),
                                ("cf", "Certeza", 70), ("nota", "Respaldo", 420)):
            tabla.heading(col, text=txt)
            tabla.column(col, width=ancho, anchor="w", stretch=(col == "nota"))
        for r in sorted(ev.REGLAS_MOTOR, key=lambda r: ev.ESTRATOS[r.id]):
            cf = f"{r.cf:g}" + (f" x {r.cf_de}" if r.cf_de != 1.0 else "")
            tabla.insert("", "end", values=(
                r.id, ev.ESTRATOS[r.id], " Y ".join(fmt_cond(c) for c in r.si),
                " Y ".join(fmt_hecho(c) for c in r.entonces), cf, r.nota))
        sy = ttk.Scrollbar(tab, orient="vertical", command=tabla.yview)
        sx = ttk.Scrollbar(tab, orient="horizontal", command=tabla.xview)
        tabla.configure(yscrollcommand=sy.set, xscrollcommand=sx.set)
        sy.pack(side="right", fill="y")
        sx.pack(side="bottom", fill="x")
        tabla.pack(fill="both", expand=True)

    def _tab_traza(self):
        tab = ttk.Frame(self.nb, padding=12)
        self.nb.add(tab, text="Traza")
        self.tab_traza = tab
        ttk.Label(tab, text="Traza del encadenamiento hacia adelante",
                  style="Titulo.TLabel").pack(anchor="w")
        self.lbl_traza = ttk.Label(tab, style="Sub.TLabel")
        self.lbl_traza.pack(anchor="w", pady=(0, 8))
        cols = ("ciclo", "estrato", "regla", "cf", "agenda", "hechos")
        self.tabla_traza = ttk.Treeview(tab, columns=cols, show="headings")
        for col, txt, ancho in (("ciclo", "Ciclo", 55), ("estrato", "Est.", 40),
                                ("regla", "Regla", 60), ("cf", "Certeza", 70),
                                ("agenda", "Agenda", 60), ("hechos", "Hechos producidos", 640)):
            self.tabla_traza.heading(col, text=txt)
            self.tabla_traza.column(col, width=ancho, anchor="w", stretch=(col == "hechos"))
        sy = ttk.Scrollbar(tab, orient="vertical", command=self.tabla_traza.yview)
        self.tabla_traza.configure(yscrollcommand=sy.set)
        sy.pack(side="right", fill="y")
        self.tabla_traza.pack(fill="both", expand=True)

    def _poblar_traza(self):
        self.tabla_traza.delete(*self.tabla_traza.get_children())
        for t in self.motor.traza:
            nuevos = ", ".join(fmt_hecho(h) for h, nuevo, ch in t["producidos"] if nuevo or ch)
            self.tabla_traza.insert("", "end", values=(
                t["ciclo"], t["estrato"], t["regla"], f"{t['cf']:.2f}", t["agenda"], nuevos))
        self.lbl_traza.configure(
            text=f"{len(self.motor.traza)} reglas disparadas. «Agenda» es cuántas activaciones "
                 f"estaban pendientes cuando se eligió esa regla.")

    def nueva(self):
        for v in self.vars.values():
            v.set(0)
        self.motor = self.res = None
        self._habilitar_resultados(False)
        self.nb.select(self.tab_cuest)
        self.mostrar_pagina(0)

    def cargar_ejemplo(self, nombre):
        self._asignar(EJEMPLOS[nombre]())
        self.nb.select(self.tab_cuest)
        self.mostrar_pagina(0)

    def _asignar(self, resp):
        for n, v in resp.items():
            if n in self.vars:
                self.vars[n].set(int(v))
        self.actualizar_avance()

    def guardar_respuestas(self):
        ruta = filedialog.asksaveasfilename(defaultextension=".json",
                                            filetypes=[("Respuestas", "*.json")])
        if ruta:
            self.guardar_en(ruta)

    def guardar_en(self, ruta):
        datos = {str(n): v.get() for n, v in self.vars.items()}
        with open(ruta, "w", encoding="utf-8") as f:
            json.dump({"respuestas": datos}, f, ensure_ascii=False, indent=1)

    def cargar_respuestas(self):
        ruta = filedialog.askopenfilename(filetypes=[("Respuestas", "*.json")])
        if ruta:
            self.cargar_de(ruta)

    def cargar_de(self, ruta):
        try:
            with open(ruta, encoding="utf-8") as f:
                datos = json.load(f)["respuestas"]
            resp = {int(n): v for n, v in datos.items()}
            malas = [n for n, v in resp.items()
                     if n not in bc.TEXTO or isinstance(v, bool) or v not in (0, 1, 2, 3, 4)]
            if malas:
                raise ValueError(f"valores no válidos en los reactivos {malas[:10]}")
            self._asignar(resp)
            self.mostrar_pagina(0)
        except (OSError, ValueError, KeyError, TypeError, AttributeError) as e:
            messagebox.showerror("Archivo no válido",
                                 f"No pude leer las respuestas de ese archivo.\n{e}")

    def exportar(self):
        if not self.motor:
            messagebox.showinfo("Sin resultado", "Calcula el resultado primero.")
            return
        ruta = filedialog.asksaveasfilename(defaultextension=".txt",
                                            filetypes=[("Texto", "*.txt")])
        if ruta:
            self.exportar_a(ruta)

    def exportar_a(self, ruta):
        partes = ["ORIENTACIÓN VOCACIONAL - RESULTADO", "",
                  ev.explicar(self.motor, self.res), ""]
        for r in self.res["top3"]:
            partes += ["", f"Justificación de {bc.CARRERAS[r['carrera']][0]}:"]
            partes += self.motor.como("recomendacion", r["carrera"])
        partes += ["", "Este resultado es una orientación inicial y no sustituye a un orientador."]
        with open(ruta, "w", encoding="utf-8") as f:
            f.write("\n".join(partes))

    def acerca_de(self):
        messagebox.showinfo("Acerca de y alcances", (
            "Sistema experto de orientación vocacional.\n\n"
            "Base: áreas de Herrera y Montes, tipos de Holland (RIASEC) y campos de formación "
            "CINE-F 2013. El cuestionario es una adaptación propia, no el test original.\n\n"
            "Alcances: es una orientación inicial con 11 carreras. Las aptitudes se miden por "
            "autopercepción y los resultados cercanos al umbral pueden cambiar entre aplicaciones. "
            "No sustituye a un orientador profesional."))


def main():
    try:
        import ctypes
        ctypes.windll.shcore.SetProcessDpiAwareness(1)
    except (AttributeError, OSError, ImportError):
        pass
    App().mainloop()


if __name__ == "__main__":
    main()
