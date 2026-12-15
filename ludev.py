"""LUDEV 2: crea juegos para LUMA-8 con nodos, mapas, sprites y codigo."""
import json, os, subprocess, sys, tempfile
import tkinter as tk
from tkinter import ttk, filedialog, messagebox, simpledialog

BASE = os.path.dirname(os.path.abspath(
    sys.executable if getattr(sys, "frozen", False) else __file__))
EVENTOS = {"Al iniciar": "iniciar", "Cada cuadro": "actualizar", "Al dibujar": "dibujar"}
BOTONES = ["a", "b", "izq", "der", "arr", "aba"]
CASILLAS = {"vacio": ".", "pared": "#", "moneda": "*", "meta": "S", "inicio": "P"}
TINTA = {".": "#101222", "#": "#3a4466", "*": "#f9c22e", "S": "#3bceac", "P": "#f0f4e8"}
# nombre: (grupo, [(etiqueta, inicial, tipo)], codigo)
N = {
    "Si boton": ("Condiciones", [("Boton", "a", BOTONES)], "if boton({0}):"),
    "Si pulsado": ("Condiciones", [("Boton", "a", BOTONES)], "if pulsado({0}):"),
    "Si toco": ("Condiciones", [("Casilla", "moneda", list(CASILLAS)[1:4])], "if tocada({0}):"),
    "Si puntos": ("Condiciones", [("Al menos", "3", "n")], "if puntos >= {0}:"),
    "Mover con flechas": ("Acciones", [("Velocidad", "1", "n")], "mover({0})"),
    "Ir a": ("Acciones", [("X", "60", "n"), ("Y", "44", "n")], "x, y = {0}, {1}"),
    "Quitar casilla": ("Acciones", [("Casilla", "moneda", list(CASILLAS)[1:4])], "quitar({0})"),
    "Sumar puntos": ("Acciones", [("Cantidad", "1", "n")], "puntos += {0}"),
    "Reiniciar": ("Acciones", [], "reiniciar()"),
    "Grabar eco": ("Acciones", [], "eco.recordar(x, y)"),
    "Codigo": ("Acciones", [("Python (una linea)", "puntos = 0", "c")], "{0}"),
    "Dibujar mapa": ("Dibujo", [], "dibujar_mapa()"),
    "Dibujar jugador": ("Dibujo", [("Sprite", "heroe", "s"), ("Color 0-7", "3", "n")],
                        "sprite(SPRITES[{0}], x, y, {1})"),
    "Sprite en": ("Dibujo", [("Sprite", "heroe", "s"), ("X", "20", "n"), ("Y", "20", "n"),
                             ("Color 0-7", "4", "n")], "sprite(SPRITES[{0}], {1}, {2}, {3})"),
    "Texto": ("Dibujo", [("Mensaje", "GANASTE!", "t"), ("X", "40", "n"), ("Y", "44", "n")],
              "texto({0}, {1}, {2})"),
    "Mostrar puntos": ("Dibujo", [], "texto('PUNTOS ' + str(puntos), 3, 1, 5)"),
    "Dibujar eco": ("Dibujo", [], "if eco.posicion(): sprite(SPRITES['heroe'], *eco.posicion(), 7)"),
}
GRUPOS = {"Eventos": "#7d5bd6", "Condiciones": "#b9770e", "Acciones": "#2e6da4", "Dibujo": "#1f8a70"}
MOTOR = '''
x, y, puntos, mapa = 60, 44, 0, []

def reiniciar():
    global x, y, puntos, mapa
    mapa, puntos = [list(f) for f in MAPA], 0
    for fy, f in enumerate(mapa):
        for fx, t in enumerate(f):
            if t == "P":
                x, y = fx * 8, fy * 8

def libre(a, b):
    return 0 <= a <= 120 and 0 <= b <= 88 and all(
        mapa[(b + j) // 8][(a + i) // 8] != "#" for i in (1, 6) for j in (1, 7))

def mover(v):
    global x, y
    for _ in range(v):
        dx, dy = boton("der") - boton("izq"), boton("aba") - boton("arr")
        if libre(x + dx, y): x += dx
        if libre(x, y + dy): y += dy

def celda():
    return max(0, min(11, (y + 4) // 8)), max(0, min(15, (x + 4) // 8))

def tocada(nombre):
    f, c = celda()
    return mapa[f][c] == {"pared": "#", "moneda": "*", "meta": "S"}[nombre]

def quitar(nombre):
    if tocada(nombre):
        f, c = celda()
        mapa[f][c] = "."

def dibujar_mapa():
    for fy, f in enumerate(mapa):
        for fx, t in enumerate(f):
            if t == "#": rect(fx * 8, fy * 8, 8, 8, 1)
            if t == "*": rect(fx * 8 + 2, fy * 8 + 2, 4, 4, 5)
            if t == "S": rect(fx * 8 + 1, fy * 8 + 1, 6, 6, 6)
'''


def ejemplo():
    nodos = []
    cadenas = [["Cada cuadro", "Mover con flechas"],
               ["Cada cuadro", "Si toco", "Quitar casilla", "Sumar puntos"],
               ["Al dibujar", "Dibujar mapa", "Dibujar jugador", "Mostrar puntos"],
               ["Al dibujar", "Si toco", "Texto"]]
    for fila, cadena in enumerate(cadenas):
        for col, tipo in enumerate(cadena):
            i = len(nodos)
            v = [c[1] for c in N[tipo][1]] if tipo in N else []
            nodos.append(dict(id=i, tipo=tipo, v=v, x=30 + col * 190, y=30 + fila * 90,
                              sig=i + 1 if col + 1 < len(cadena) else None))
    nodos[-2]["v"] = ["meta"]
    mapa = ["################"] + ["#..............#"] * 10 + ["################"]
    mapa[2] = "#P....*........#"
    mapa[5] = "#.....####..*..#"
    mapa[9] = "#..*.........S.#"
    heroe = ["..####..", ".######.", ".#.##.#.", ".######.",
             "..####..", ".######.", "..#..#..", "..#..#.."]
    return dict(nodos=nodos, codigo="", mapa=mapa, sprites={"heroe": heroe})


class Ludev:
    def __init__(self, raiz):
        self.raiz, self.historia, self.sel, self.accion = raiz, [], None, None
        raiz.title("LUDEV")
        raiz.geometry("1280x720")
        fondo, panel, texto = "#282828", "#383838", "#d2d2d2"
        estilo = ttk.Style()
        estilo.theme_use("clam")
        estilo.configure(".", background=panel, foreground=texto, fieldbackground=fondo,
                         bordercolor="#191919", lightcolor=panel, darkcolor=panel)
        estilo.configure("TButton", padding=3, background="#585858")
        estilo.map("TButton", background=[("active", "#46607c")])
        estilo.configure("TNotebook.Tab", padding=(12, 3), background=fondo)
        estilo.map("TNotebook.Tab", background=[("selected", panel)])
        estilo.configure("Treeview", background=panel, fieldbackground=panel, foreground=texto)
        estilo.map("Treeview", background=[("selected", "#2c5d87")])
        estilo.map("TCombobox", fieldbackground=[("readonly", fondo)],
                   foreground=[("readonly", texto)])
        raiz.configure(bg="#191919")
        self.juego = None
        barra = ttk.Frame(raiz, padding=4)
        barra.pack(fill="x")
        for t, f in (("Nuevo", self.nuevo), ("Abrir", self.abrir), ("Guardar", self.guardar),
                     ("Deshacer", self.deshacer), ("Exportar ROM", self.exportar),
                     ("Ver codigo", self.ver)):
            ttk.Button(barra, text=t, command=f).pack(side="left", padx=2)
        medio = ttk.Frame(barra)
        medio.place(relx=0.62, rely=0.5, anchor="center")
        ttk.Button(medio, text="▶ Play", command=self.probar).pack(side="left")
        ttk.Button(medio, text="■ Stop", command=self.parar).pack(side="left")

        base = ttk.PanedWindow(raiz, orient="horizontal")
        base.pack(fill="both", expand=True, pady=2)
        izq = ttk.Frame(base, width=210)
        centro = ttk.PanedWindow(base, orient="vertical")
        der = ttk.Frame(base, width=230)
        for w, peso in ((izq, 0), (centro, 1), (der, 0)):
            base.add(w, weight=peso)
        ttk.Label(izq, text="Jerarquia", padding=4).pack(anchor="w")
        self.arbol = ttk.Treeview(izq, show="tree")
        self.arbol.pack(fill="both", expand=True)
        self.arbol.bind("<ButtonRelease-1>", self.elegir)
        ttk.Label(der, text="Inspector", padding=4).pack(anchor="w")
        self.panel = ttk.Frame(der, padding=8)
        self.panel.pack(fill="both", expand=True)

        pestanas = ttk.Notebook(centro)
        abajo = ttk.Notebook(centro)
        centro.add(pestanas, weight=1)
        centro.add(abajo, weight=0)
        nodos, mapa, sprites = (ttk.Frame(pestanas) for _ in range(3))
        self.codigo = tk.Text(pestanas, font=("Consolas", 11), undo=True, bg=fondo,
                              fg=texto, insertbackground="white")
        for w, t in ((nodos, "Nodos"), (mapa, "Escena"), (sprites, "Sprites"), (self.codigo, "Script")):
            pestanas.add(w, text=t)
        proyecto = ttk.Frame(abajo, padding=4)
        self.consola = tk.Text(abajo, height=7, bg=panel, fg=texto, state="disabled")
        abajo.add(proyecto, text="Proyecto")
        abajo.add(self.consola, text="Consola")
        for grupo, color in GRUPOS.items():
            caja = ttk.Frame(proyecto)
            caja.pack(side="left", anchor="n", padx=6)
            tk.Label(caja, text=grupo, bg=color, fg="white").grid(columnspan=3, sticky="ew")
            tipos = EVENTOS if grupo == "Eventos" else [k for k in N if N[k][0] == grupo]
            for i, t in enumerate(tipos):
                ttk.Button(caja, text=t, command=lambda t=t: self.agregar(t)).grid(
                    row=1 + i % 4, column=i // 4, sticky="ew")
        self.lienzo = tk.Canvas(nodos, bg=fondo, highlightthickness=0)
        self.lienzo.pack(fill="both", expand=True)
        self.lienzo.bind("<Button-1>", self.bajar)
        self.lienzo.bind("<B1-Motion>", self.arrastrar)
        self.lienzo.bind("<ButtonRelease-1>", self.soltar)

        self.pincel = tk.StringVar(value="pared")
        for nombre in CASILLAS:
            ttk.Radiobutton(mapa, text=nombre, value=nombre, variable=self.pincel).pack(anchor="w")
        self.cmapa = tk.Canvas(mapa, width=512, height=384)
        self.cmapa.pack(pady=8)
        self.cspr = tk.Canvas(sprites, width=256, height=256)
        self.cual = ttk.Combobox(sprites, state="readonly")
        self.cual.pack(pady=4)
        ttk.Button(sprites, text="Nuevo sprite", command=self.nuevo_sprite).pack()
        self.cspr.pack(pady=8)
        ttk.Label(sprites, text="Clic izquierdo pinta, derecho borra").pack()
        self.cual.bind("<<ComboboxSelected>>", lambda e: self.pintar_sprite())
        for ev in ("<Button-1>", "<B1-Motion>"):
            self.cmapa.bind(ev, self.tocar_mapa)
        for ev, c in (("<Button-1>", "#"), ("<B1-Motion>", "#"), ("<Button-3>", "."), ("<B3-Motion>", ".")):
            self.cspr.bind(ev, lambda e, c=c: self.tocar_sprite(e, c))

        raiz.bind("<F5>", lambda e: self.probar())
        raiz.bind("<Delete>", lambda e: e.widget is self.lienzo and self.borrar())
        raiz.bind("<Control-z>", lambda e: e.widget is not self.codigo and self.deshacer())
        raiz.protocol("WM_DELETE_WINDOW", lambda: messagebox.askokcancel(
            "LUDEV", "Salir? Lo no guardado se pierde.") and raiz.destroy())
        self.poner(ejemplo())

    def foto(self):
        self.p["codigo"] = self.codigo.get("1.0", "end-1c")
        return json.dumps(self.p)

    def recordar(self):
        self.historia = self.historia[-50:] + [self.foto()]

    def deshacer(self):
        if self.historia:
            self.poner(json.loads(self.historia.pop()))

    def poner(self, p):
        self.p, self.sel = p, None
        self.codigo.delete("1.0", "end")
        self.codigo.insert("1.0", p["codigo"])
        self.cual["values"] = list(p["sprites"])
        self.cual.set("heroe")
        self.pintar()
        self.inspector()
        self.pintar_mapa()
        self.pintar_sprite()

    def nodo(self, i):
        return next((n for n in self.p["nodos"] if n["id"] == i), None)

    def bajo(self, x, y):
        return next((n for n in reversed(self.p["nodos"])
                     if -8 <= x - n["x"] <= 168 and 0 <= y - n["y"] <= 54), None)

    def pintar(self):
        c = self.lienzo
        c.delete("all")
        for k in range(-2000, 4000, 40):
            c.create_line(k, -2000, k, 4000, fill="#333")
            c.create_line(-2000, k, 4000, k, fill="#333")
        for n in self.p["nodos"]:
            s = self.nodo(n["sig"])
            if s:
                a, b = n["x"] + 160, n["y"] + 27
                c.create_line(a, b, a + 40, b, s["x"] - 40, s["y"] + 27, s["x"], s["y"] + 27,
                              smooth=True, fill="#f0f4e8", width=2, arrow="last")
        for n in self.p["nodos"]:
            x, y = n["x"], n["y"]
            grupo = "Eventos" if n["tipo"] in EVENTOS else N[n["tipo"]][0]
            c.create_rectangle(x, y, x + 160, y + 54, fill=GRUPOS[grupo], width=3,
                               outline="#f9c22e" if n is self.sel else GRUPOS[grupo])
            c.create_text(x + 80, y + 18, text=n["tipo"], fill="white", font=("", 10, "bold"))
            c.create_text(x + 80, y + 39, text=", ".join(n["v"])[:24], fill="#dde")
            c.create_oval(x + 153, y + 20, x + 167, y + 34, fill="#f9c22e")
        c.create_text(10, 10, anchor="nw", fill="#8b9bb4",
                      text="Arrastra el punto amarillo para conectar. Arrastra el fondo para moverte.")

    def bajar(self, e):
        self.lienzo.focus_set()
        x, y = self.lienzo.canvasx(e.x), self.lienzo.canvasy(e.y)
        self.sel = self.bajo(x, y)
        if not self.sel:
            self.accion = "fondo"
            self.lienzo.scan_mark(e.x, e.y)
        else:
            self.recordar()
            self.accion = "cable" if x - self.sel["x"] > 145 else "mover"
            self.dx, self.dy = x - self.sel["x"], y - self.sel["y"]
        self.pintar()
        self.inspector()

    def arrastrar(self, e):
        x, y = self.lienzo.canvasx(e.x), self.lienzo.canvasy(e.y)
        if self.accion == "fondo":
            self.lienzo.scan_dragto(e.x, e.y, gain=1)
        elif self.accion == "mover":
            self.sel["x"], self.sel["y"] = x - self.dx, y - self.dy
            self.pintar()
        elif self.accion == "cable":
            self.pintar()
            self.lienzo.create_line(self.sel["x"] + 160, self.sel["y"] + 27, x, y, fill="#f9c22e")

    def soltar(self, e):
        if self.accion == "cable":
            d = self.bajo(self.lienzo.canvasx(e.x), self.lienzo.canvasy(e.y))
            ok = d and d is not self.sel and d["tipo"] not in EVENTOS
            self.sel["sig"] = d["id"] if ok else None
            self.pintar()
            self.jerarquia()
        self.accion = None

    def agregar(self, tipo):
        self.recordar()
        i = max((n["id"] for n in self.p["nodos"]), default=-1) + 1
        nuevo = dict(id=i, tipo=tipo, sig=None,
                     v=[c[1] for c in N[tipo][1]] if tipo in N else [],
                     x=self.lienzo.canvasx(40), y=self.lienzo.canvasy(400))
        if self.sel and tipo not in EVENTOS:
            nuevo.update(x=self.sel["x"] + 190, y=self.sel["y"], sig=self.sel["sig"])
            s = self.nodo(nuevo["sig"])
            while s:
                s["x"] += 190
                s = self.nodo(s["sig"]) if s["x"] < 5000 else None
            self.sel["sig"] = i
        self.p["nodos"].append(nuevo)
        self.sel = nuevo
        self.pintar()
        self.inspector()

    def borrar(self):
        if self.sel:
            self.recordar()
            for n in self.p["nodos"]:
                if n["sig"] == self.sel["id"]:
                    n["sig"] = self.sel["sig"]
            self.p["nodos"].remove(self.sel)
            self.sel = None
            self.pintar()
            self.inspector()

    def jerarquia(self):
        a = self.arbol
        a.delete(*a.get_children())
        vistos = set()

        def cadena(n, padre):
            while n and n["id"] not in vistos:
                vistos.add(n["id"])
                a.insert(padre, "end", iid=str(n["id"]), text=n["tipo"], open=True)
                if n["tipo"] in EVENTOS:
                    padre = str(n["id"])
                n = self.nodo(n["sig"])

        for n in self.p["nodos"]:
            if n["tipo"] in EVENTOS:
                cadena(n, "")
        sueltos = [n for n in self.p["nodos"] if n["id"] not in vistos]
        if sueltos:
            a.insert("", "end", iid="sueltos", text="Sin conectar", open=True)
            for n in sueltos:
                cadena(n, "sueltos")
        if self.sel and a.exists(str(self.sel["id"])):
            a.selection_set(str(self.sel["id"]))

    def elegir(self, e):
        i = self.arbol.identify_row(e.y)
        if i.isdigit():
            self.recordar()
            self.sel = self.nodo(int(i))
            self.pintar()
            self.inspector()

    def anotar(self, mensaje):
        self.consola.config(state="normal")
        self.consola.insert("end", mensaje + "\n")
        self.consola.see("end")
        self.consola.config(state="disabled")

    def parar(self):
        if self.juego and self.juego.poll() is None:
            if sys.platform == "win32":
                subprocess.run(["taskkill", "/T", "/F", "/PID", str(self.juego.pid)],
                               creationflags=subprocess.CREATE_NO_WINDOW)
            else:
                self.juego.terminate()
            self.anotar("Juego detenido.")

    def inspector(self):
        self.jerarquia()
        for w in self.panel.winfo_children():
            w.destroy()
        n = self.sel
        if not n:
            ttk.Label(self.panel, wraplength=180, text="Selecciona un nodo. Si agregas otro "
                      "con uno seleccionado, se conecta solo.").pack()
            return
        ttk.Label(self.panel, text=n["tipo"], font=("", 12, "bold")).pack(anchor="w")
        campos = N[n["tipo"]][1] if n["tipo"] in N else []
        for i, (etiqueta, _, tipo) in enumerate(campos):
            ttk.Label(self.panel, text=etiqueta).pack(anchor="w", pady=(8, 0))
            var = tk.StringVar(value=n["v"][i])

            def cambiar(*_, i=i, var=var):
                n["v"][i] = var.get()
                self.pintar()

            var.trace_add("write", cambiar)
            if isinstance(tipo, list) or tipo == "s":
                opciones = list(self.p["sprites"]) if tipo == "s" else tipo
                w = ttk.Combobox(self.panel, textvariable=var, values=opciones, state="readonly")
            else:
                w = ttk.Entry(self.panel, textvariable=var)
            w.var = var
            w.pack(fill="x")
        ttk.Button(self.panel, text="Borrar nodo", command=self.borrar).pack(pady=16)

    def pintar_mapa(self):
        self.cmapa.delete("all")
        for y, fila in enumerate(self.p["mapa"]):
            for x, t in enumerate(fila):
                self.cmapa.create_rectangle(x * 32, y * 32, x * 32 + 32, y * 32 + 32,
                                            fill=TINTA[t], outline="#555")

    def tocar_mapa(self, e):
        x, y, t = e.x // 32, e.y // 32, CASILLAS[self.pincel.get()]
        m = self.p["mapa"]
        if 0 <= x < 16 and 0 <= y < 12 and m[y][x] != t:
            self.recordar()
            if t == "P":
                m[:] = [f.replace("P", ".") for f in m]
            m[y] = m[y][:x] + t + m[y][x + 1:]
            self.pintar_mapa()

    def pintar_sprite(self):
        self.cspr.delete("all")
        for y, fila in enumerate(self.p["sprites"][self.cual.get()]):
            for x, t in enumerate(fila):
                self.cspr.create_rectangle(x * 32, y * 32, x * 32 + 32, y * 32 + 32,
                                           fill="black" if t == "#" else "white", outline="#999")

    def tocar_sprite(self, e, c):
        x, y = e.x // 32, e.y // 32
        f = self.p["sprites"][self.cual.get()]
        if 0 <= x < 8 and 0 <= y < 8 and f[y][x] != c:
            self.recordar()
            f[y] = f[y][:x] + c + f[y][x + 1:]
            self.pintar_sprite()

    def nuevo_sprite(self):
        nombre = simpledialog.askstring("Sprite", "Nombre:")
        if nombre and nombre not in self.p["sprites"]:
            self.recordar()
            self.p["sprites"][nombre] = ["........"] * 8
            self.cual["values"] = list(self.p["sprites"])
            self.cual.set(nombre)
            self.pintar_sprite()

    def generar(self):
        partes = {f: [] for f in EVENTOS.values()}
        for ev in self.p["nodos"]:
            if ev["tipo"] not in EVENTOS:
                continue
            lineas = partes[EVENTOS[ev["tipo"]]]
            n, sangria, vistos = self.nodo(ev["sig"]), "    ", set()
            while n and n["id"] not in vistos:
                vistos.add(n["id"])
                _, campos, plantilla = N[n["tipo"]]
                valores = [v if t == "c" else str(int(v)) if t == "n" else repr(v)
                           for v, (_, _, t) in zip(n["v"], campos)]
                lineas.append(sangria + plantilla.format(*valores))
                if plantilla.startswith("if ") and plantilla.endswith(":"):
                    sangria += "    "
                    if not self.nodo(n["sig"]):
                        lineas.append(sangria + "pass")
                n = self.nodo(n["sig"])
        s = [f"SPRITES = {self.p['sprites']!r}", f"MAPA = {self.p['mapa']!r}",
             MOTOR, self.codigo.get("1.0", "end")]
        for f, lineas in partes.items():
            s += [f"def {f}():", "    global x, y, puntos, mapa"]
            s += {"iniciar": ["    reiniciar()"], "dibujar": ["    limpiar(0)"]}.get(f, [])
            s += lineas + [f"    if 'al_{f}' in globals(): al_{f}()"]
        return "\n".join(s) + "\n"

    def escribir(self, ruta):
        try:
            fuente = self.generar()
            compile(fuente, "juego", "exec")
        except Exception as e:
            self.anotar(f"ERROR: {e}")
            messagebox.showerror("LUDEV", f"Revisa tus nodos o codigo:\n{e}")
            return False
        with open(ruta, "w", encoding="utf-8") as f:
            f.write(fuente)
        return True

    def ver(self):
        try:
            fuente = self.generar()
        except ValueError as e:
            return messagebox.showerror("LUDEV", f"Hay un numero mal escrito: {e}")
        t = tk.Text(tk.Toplevel(self.raiz), width=90, height=35)
        t.pack()
        t.insert("1.0", fuente)

    def probar(self):
        ruta = os.path.join(tempfile.gettempdir(), "prueba.luma")
        if self.escribir(ruta):
            orden = ([os.path.join(BASE, "LUMA8.exe")] if getattr(sys, "frozen", False)
                     else [sys.executable, os.path.join(BASE, "luma8.py")])
            self.parar()
            self.juego = subprocess.Popen(orden + [ruta])
            self.anotar("Juego iniciado.")

    def exportar(self):
        os.makedirs(os.path.join(BASE, "roms"), exist_ok=True)
        ruta = filedialog.asksaveasfilename(initialdir=os.path.join(BASE, "roms"),
                                            defaultextension=".luma")
        if ruta:
            self.escribir(ruta)

    def nuevo(self):
        self.recordar()
        self.poner(ejemplo())

    def abrir(self):
        ruta = filedialog.askopenfilename(filetypes=[("Proyecto LUDEV 2", "*.ludev")])
        if ruta:
            with open(ruta, encoding="utf-8") as f:
                p = json.load(f)
            if "mapa" not in p:
                return messagebox.showerror("LUDEV", "Es un proyecto de la version anterior.")
            self.recordar()
            self.poner(p)

    def guardar(self):
        ruta = filedialog.asksaveasfilename(defaultextension=".ludev")
        if ruta:
            with open(ruta, "w", encoding="utf-8") as f:
                f.write(self.foto())


raiz = tk.Tk()
Ludev(raiz)
raiz.mainloop()
