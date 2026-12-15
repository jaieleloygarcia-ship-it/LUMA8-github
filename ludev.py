"""LUDEV 2: crea juegos para LUMA-8 con nodos, mapas, sprites y codigo."""
import json, os, subprocess, sys, tempfile
import keyword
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
    "Si choca": ("Condiciones", [("Objeto", "enemigo", "o")], "if choca({0}):"),
    "Destruir objeto": ("Acciones", [("Objeto", "enemigo", "o")], "destruir({0})"),
    "Sonido": ("Acciones", [("Nota", "agudo", ["grave", "medio", "agudo"])], "sonido({0})"),
    "Mover plataformas": ("Acciones", [("Velocidad", "1", "n"), ("Salto", "4", "n")],
                          "gravedad({0}, {1})"),
    "Disparar": ("Acciones", [("Hacia", "mirando", ["mirando", "derecha", "izquierda", "arriba", "abajo"])],
                 "disparar({0})"),
    "Aparecer objeto": ("Acciones", [("Objeto", "enemigo", "o"), ("Donde", "al azar", ["al azar", "arriba"])],
                        "aparecer({0}, {1})"),
    "Perder vida": ("Acciones", [], "perder_vida()"),
    "Terminar juego": ("Acciones", [("Mensaje", "GANASTE!", "t")], "terminar({0})"),
    "Si cada": ("Condiciones", [("Segundos", "2", "n")], "if cada({0}):"),
    "Si no quedan": ("Condiciones", [("Objeto", "enemigo", "o")], "if not quedan({0}):"),
    "Mostrar vidas": ("Dibujo", [], "texto('VIDAS ' + str(vidas), 80, 1, 4)"),
    "Dibujar mapa": ("Dibujo", [], "dibujar_mapa()"),
    "Dibujar jugador": ("Dibujo", [("Sprite", "heroe", "s"), ("Color 0-8", "3", "n")],
                        "sprite(SPRITES[{0}], x, y, {1})"),
    "Sprite en": ("Dibujo", [("Sprite", "heroe", "s"), ("X", "20", "n"), ("Y", "20", "n"),
                             ("Color 0-8", "4", "n")], "sprite(SPRITES[{0}], {1}, {2}, {3})"),
    "Texto": ("Dibujo", [("Mensaje", "GANASTE!", "t"), ("X", "40", "n"), ("Y", "44", "n")],
              "texto({0}, {1}, {2})"),
    "Mostrar puntos": ("Dibujo", [], "texto('PUNTOS ' + str(puntos), 3, 1, 5)"),
    "Dibujar eco": ("Dibujo", [], "if eco.posicion(): sprite(SPRITES['heroe'], *eco.posicion(), 7)"),
}
N.update({
    "Si": ("Condiciones", [("Condicion", "x > 60", "x")], "if {0}:"),
    "Mover": ("Acciones", [("Horizontal", "1", "n"), ("Vertical", "0", "n")], "x, y = x + {0}, y + {1}"),
    "Fijar variable": ("Variables", [("Variable", "", "v"), ("Valor", "0", "x")], "{0} = {1}"),
    "Sumar a variable": ("Variables", [("Variable", "", "v"), ("Cantidad", "1", "x")], "{0} += {1}"),
    "Si variable": ("Variables", [("Variable", "", "v"), ("Comparar", ">=", "op"),
                                  ("Valor", "1", "x")], "if {0} {1} {2}:"),
    "Mostrar GUI": ("Dibujo", [("Nombre", "panel1", "g")], "ocultos.discard({0})"),
    "Ocultar GUI": ("Dibujo", [("Nombre", "panel1", "g")], "ocultos.add({0})"),
    "Rectangulo": ("Dibujo", [("X", "0", "n"), ("Y", "0", "n"), ("Ancho", "16", "n"),
                              ("Alto", "8", "n"), ("Color 0-8", "2", "n")], "rect({0}, {1}, {2}, {3}, {4})"),
})
for _n in ("Mover plataformas", "Disparar", "Perder vida", "Mostrar vidas"):
    N[_n] = ("Extras",) + N[_n][1:]
HEX = ["#101222", "#3a4466", "#8b9bb4", "#f0f4e8", "#e84855", "#f9c22e", "#3bceac",
       "#7d5bd6", "#ff8a38"]
RESERVADOS = set("x y puntos mapa objetos vidas vy reloj fin balas cara ocultos rect texto "
                 "sprite boton pulsado eco limpiar sonido mover".split())
GRUPOS = {"Variables": "#a23b72", "Extras": "#555555", "Eventos": "#7d5bd6", "Condiciones": "#b9770e", "Acciones": "#2e6da4", "Dibujo": "#1f8a70"}
MOTOR = '''
x, y, puntos, mapa, objetos = 60, 44, 0, [], []

import random
vidas, vy, reloj, fin, balas, cara = 3, 0, 0, "", [], (1, 0)

class Objeto:
    def __init__(self, i, d):
        self.i, self.nombre, self.sprite = i, d["nombre"], d["sprite"]
        self.color, self.x, self.y = int(d["color"]), int(d["x"]), int(d["y"])
        self.vx, self.vy, self.t, self.activo = 1, 1, 0, True

def tocan(n):
    return [o for o in objetos if o.activo and o.nombre == n
            and abs(o.x - x) < 6 and abs(o.y - y) < 6]

def choca(n):
    return bool(tocan(n))

def destruir(n):
    for o in tocan(n):
        o.activo = False

def reiniciar():
    global x, y, puntos, mapa, objetos
    objetos = [Objeto(i, d) for i, d in enumerate(OBJETOS)]
    mapa, puntos = [list(f) for f in MAPA], 0
    global vidas, vy, reloj, fin, balas, cara
    vidas, vy, reloj, fin, balas, cara = 3, 0, 0, "", [], (1, 0)
    globals().update({k: eval(v) for k, v in VARIABLES.items()})
    ocultos.clear()
    ocultos.update(g["nombre"] for g in GUI if g["visible"] == "no")
    ubicar()

ocultos = set()

def dibujar_gui():
    for g in GUI:
        if g["nombre"] in ocultos:
            continue
        a, b, w, h, c = (int(g[k]) for k in ("x", "y", "w", "h", "color"))
        if g["tipo"] == "panel":
            rect(a, b, w, h, c)
        elif g["tipo"] == "texto":
            texto(g["texto"].format_map(globals()), a, b, c)
        else:
            parte = eval(g["valor"], globals()) / max(1, int(g["maximo"]))
            rect(a, b, w, h, 1)
            rect(a, b, int(w * max(0, min(1, parte))), h, c)

def ubicar():
    global x, y, vy
    vy = 0
    for fy, f in enumerate(mapa):
        for fx, t in enumerate(f):
            if t == "P":
                x, y = fx * 8, fy * 8

def libre(a, b):
    return 0 <= a <= 120 and 0 <= b <= 88 and all(
        mapa[(b + j) // 8][(a + i) // 8] != "#" for i in (1, 6) for j in (1, 7))

def mover(v):
    global x, y, cara
    for _ in range(v):
        dx, dy = boton("der") - boton("izq"), boton("aba") - boton("arr")
        if libre(x + dx, y): x += dx
        if libre(x, y + dy): y += dy
        if dx or dy: cara = (dx, dy)

def gravedad(v, salto):
    global x, y, vy, cara
    dx = boton("der") - boton("izq")
    if dx: cara = (dx, 0)
    for _ in range(v):
        if libre(x + dx, y): x += dx
    if pulsado("a") and not libre(x, y + 1):
        vy = -salto
        sonido("medio")
    vy = min(vy + 0.25, 4)
    paso = 1 if vy > 0 else -1
    for _ in range(abs(round(vy))):
        if not libre(x, y + paso):
            vy = 0
            break
        y += paso

def disparar(hacia):
    dx, dy = {"derecha": (1, 0), "izquierda": (-1, 0), "arriba": (0, -1),
              "abajo": (0, 1)}.get(hacia, cara)
    balas.append([x + 3, y + 3, dx * 3, dy * 3])

def mover_balas():
    global puntos
    for b in list(balas):
        b[0] += b[2]
        b[1] += b[3]
        dado = next((o for o in objetos if o.activo and -2 < b[0] - o.x < 9
                     and -2 < b[1] - o.y < 9), None)
        if dado:
            dado.activo = False
            puntos += 1
            sonido("grave")
        if dado or not (0 <= b[0] < 126 and 0 <= b[1] < 94) or mapa[b[1] // 8][b[0] // 8] == "#":
            balas.remove(b)

def tic():
    global reloj
    reloj += 1
    objetos[:] = [o for o in objetos if o.activo]

def cada(segundos):
    return reloj % max(1, segundos * 60) == 0

def quedan(n):
    return any(o.activo and o.nombre == n for o in objetos)

def aparecer(n, donde):
    for i, d in enumerate(OBJETOS):
        if d["nombre"] == n and len(objetos) < 30:
            o = Objeto(i, d)
            for _ in range(20):
                o.x = random.randrange(8, 112)
                o.y = 8 if donde == "arriba" else random.randrange(8, 80)
                if libre(o.x, o.y) and abs(o.x - x) + abs(o.y - y) > 32:
                    objetos.append(o)
                    break
            return

def perder_vida():
    global vidas
    vidas -= 1
    sonido("grave")
    ubicar()
    if vidas <= 0:
        terminar("FIN - PULSA R")

def terminar(mensaje):
    global fin
    fin = mensaje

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


GUIONES = {
    "Patrulla": "if libre(yo.x + yo.vx, yo.y):\n    yo.x += yo.vx\nelse:\n    yo.vx = -yo.vx",
    "Sube y baja": "if libre(yo.x, yo.y + yo.vy):\n    yo.y += yo.vy\nelse:\n    yo.vy = -yo.vy",
    "Perseguir": "yo.t += 1\nif yo.t % 3 == 0:\n    dx = (x > yo.x) - (x < yo.x)\n"
                 "    dy = (y > yo.y) - (y < yo.y)\n    if libre(yo.x + dx, yo.y): yo.x += dx\n"
                 "    if libre(yo.x, yo.y + dy): yo.y += dy",
}


def plantilla(cual):
    p = ejemplo()
    if cual == "Exploracion":
        return p
    borde = "#..............#"
    mapa = ["################"] + [borde] * 10 + ["################"]
    base = [["Cada cuadro", "Mover con flechas"],
            ["Al dibujar", "Dibujar mapa", "Dibujar jugador", "Mostrar puntos", "Mostrar vidas"]]
    malo = dict(p["objetos"][0])
    if cual == "Plataformas":
        mapa[2], mapa[3] = "#.........*..S.#", "#........#######"
        mapa[5], mapa[6] = "#....*.........#", "#...####.......#"
        mapa[7], mapa[8] = "#..........*...#", "#.........###..#"
        mapa[10] = "#P....*........#"
        cadenas = [["Cada cuadro", "Mover plataformas"],
                   ["Cada cuadro", "Si toco", "Quitar casilla", "Sumar puntos"],
                   ["Cada cuadro", ("Si toco", "meta"), ("Terminar juego", "GANASTE!")], base[1]]
        objetos = []
    elif cual == "Disparos":
        mapa[5] = "#..P...........#"
        cadenas = base + [["Cada cuadro", "Si pulsado", "Disparar", "Sonido"],
                          ["Cada cuadro", "Si cada", "Aparecer objeto"],
                          ["Cada cuadro", "Si choca", "Perder vida"]]
        malo.update(x="104", y="72", script=GUIONES["Perseguir"])
        objetos = [malo]
    else:
        mapa[10] = "#......P.......#"
        cadenas = base + [["Cada cuadro", ("Si cada", "1"), ("Aparecer objeto", "enemigo", "arriba")],
                          ["Cada cuadro", "Si choca", "Perder vida"],
                          ["Cada cuadro", ("Si puntos", "20"), ("Terminar juego", "GANASTE!")]]
        malo.update(x="56", y="8", script="yo.y += 1\nif yo.y > 80:\n    yo.activo = False\n    puntos += 1")
        objetos = [malo]
    nodos = []
    for fila, cadena in enumerate(cadenas):
        for col, paso in enumerate(cadena):
            tipo, *v = (paso,) if isinstance(paso, str) else paso
            v = v or ([c[1] for c in N[tipo][1]] if tipo in N else [])
            nodos.append(dict(id=len(nodos), tipo=tipo, v=v, x=30 + col * 190, y=30 + fila * 80,
                              sig=len(nodos) + 1 if col + 1 < len(cadena) else None))
    p.update(nodos=nodos, mapa=mapa, objetos=objetos, gui=[])
    return p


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
    for col, (tipo, v) in enumerate((("Cada cuadro", []), ("Si choca", ["enemigo"]),
                                     ("Sonido", ["grave"]), ("Reiniciar", []))):
        nodos.append(dict(id=len(nodos), tipo=tipo, v=v, x=30 + col * 190, y=390,
                          sig=len(nodos) + 1 if col < 3 else None))
    mapa = ["################"] + ["#..............#"] * 10 + ["################"]
    mapa[2] = "#P....*........#"
    mapa[5] = "#.....####..*..#"
    mapa[9] = "#..*.........S.#"
    heroe = ["..####..", ".######.", ".#.##.#.", ".######.",
             "..####..", ".######.", "..#..#..", "..#..#.."]
    return dict(nodos=nodos, codigo="", mapa=mapa, sprites={"heroe": heroe}, variables={},
                gui=[dict(tipo="barra", nombre="progreso", x="80", y="2", w="40", h="4",
                          color="6", texto="", valor="puntos", maximo="4", visible="si")],
                objetos=[dict(nombre="enemigo", sprite="heroe", color="8", x="56", y="56",
                              script=GUIONES["Patrulla"])])


class Ludev:
    def __init__(self, raiz):
        self.raiz, self.historia, self.sel, self.accion = raiz, [], None, None
        self.obj, self.gsel, self.tarea = None, None, None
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
        ttk.Button(medio, text="▶ Play", command=self.jugar).pack(side="left")
        ttk.Button(barra, text="Abrir en LUMA-8", command=self.probar).pack(side="left")
        ttk.Button(medio, text="■ Stop", command=self.detener).pack(side="left")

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
        juego = ttk.Frame(pestanas)
        pestanas.add(juego, text="Juego")
        self.pestanas = pestanas
        self.vista = tk.Canvas(juego, width=512, height=384, bg="black", highlightthickness=2)
        self.vista.pack(pady=8)
        self.vista.bind("<Button-1>", lambda e: self.vista.focus_set())
        ttk.Label(juego, text="Play para jugar aqui. Flechas, Z, X, C. R reinicia.").pack()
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
                    row=1 + i % 5, column=i // 5, sticky="ew")
        extra = ttk.Frame(proyecto)
        extra.pack(side="left", anchor="n", padx=6)
        ttk.Button(extra, text="+ Variable", command=self.crear_variable).pack(fill="x")
        for tipo in ("texto", "barra", "panel"):
            ttk.Button(extra, text=f"+ GUI {tipo}",
                       command=lambda t=tipo: self.crear_gui(t)).pack(fill="x")
        self.lienzo = tk.Canvas(nodos, bg=fondo, highlightthickness=0)
        self.lienzo.pack(fill="both", expand=True)
        self.lienzo.bind("<Button-1>", self.bajar)
        self.lienzo.bind("<B1-Motion>", self.arrastrar)
        self.lienzo.bind("<ButtonRelease-1>", self.soltar)

        self.pincel = tk.StringVar(value="pared")
        for nombre in CASILLAS:
            ttk.Radiobutton(mapa, text=nombre, value=nombre, variable=self.pincel).pack(anchor="w")
        ttk.Radiobutton(mapa, text="mover objetos", value="mover",
                        variable=self.pincel).pack(anchor="w")
        ttk.Button(mapa, text="+ Crear objeto", command=self.crear_objeto).pack(anchor="w")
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

        raiz.bind("<F5>", lambda e: self.jugar())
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
        self.p, self.sel, self.obj = p, None, None
        p.setdefault("objetos", [])
        p.setdefault("gui", [])
        p.setdefault("variables", {})
        self.gsel = None
        self.detener()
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
        self.sel, self.obj, self.gsel = self.bajo(x, y), None, None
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
        self.sel, self.obj, self.gsel = nuevo, None, None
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

    def jugar(self):
        self.detener()
        try:
            teclas, antes, historia, copia = set(), set(), [], []
            paso = [0]
            nombres = {"izq": "left", "der": "right", "arr": "up", "aba": "down",
                       "a": "z", "b": "x", "eco": "c"}

            class Eco:
                def recordar(_, x, y):
                    historia.append((x, y))
                    del historia[:-180]

                def posicion(_):
                    return copia[min(paso[0], len(copia) - 1)] if copia else None

            c = self.vista

            def rect(x, y, w, h, n):
                c.create_rectangle(x * 4, y * 4, (x + w) * 4, (y + h) * 4, fill=HEX[n], width=0)

            def sprite(d, x, y, n):
                for j, f in enumerate(d):
                    for i, t in enumerate(f):
                        if t == "#":
                            rect(x + i, y + j, 1, 1, n)

            def texto(m, x, y, n=3):
                c.create_text(x * 4, y * 4, text=m, anchor="nw", fill=HEX[n],
                              font=("Courier", -26, "bold"))

            def boton(n):
                return nombres[n] in teclas

            g = dict(rect=rect, sprite=sprite, texto=texto, boton=boton, eco=Eco(),
                     pulsado=lambda n: boton(n) and nombres[n] not in antes,
                     limpiar=lambda n=0: (c.delete("all"), rect(0, 0, 128, 96, n)),
                     sonido=lambda n="agudo": None)
            exec(self.generar(), g)
            g["iniciar"]()
        except Exception as e:
            return self.anotar(f"ERROR: {e}")

        def cuadro():
            try:
                for _ in range(2):
                    if "c" in teclas and "c" not in antes:
                        copia[:] = historia
                        paso[0] = 0
                    paso[0] += 1
                    g["actualizar"]()
                    antes.clear()
                    antes.update(teclas)
                g["dibujar"]()
                self.tarea = self.raiz.after(33, cuadro)
            except Exception as e:
                self.anotar(f"ERROR en el juego: {type(e).__name__}: {e}")

        c.bind("<KeyPress>", lambda e: self.jugar() if e.keysym.lower() == "r"
               else teclas.add(e.keysym.lower()))
        c.bind("<KeyRelease>", lambda e: teclas.discard(e.keysym.lower()))
        self.pestanas.select(c.master)
        c.focus_set()
        cuadro()

    def detener(self):
        if self.tarea:
            self.raiz.after_cancel(self.tarea)
            self.tarea = None

    def crear_variable(self):
        nombre = simpledialog.askstring("Variable", "Nombre (sin espacios):")
        if not nombre:
            return
        if not nombre.isidentifier() or keyword.iskeyword(nombre) or nombre in RESERVADOS:
            return messagebox.showerror("Variable", "Ese nombre no se puede usar.")
        self.recordar()
        self.p["variables"][nombre] = "0"
        self.jerarquia()
        self.anotar(f"Variable {nombre} creada con valor 0. Clic en la Jerarquia para cambiarlo.")

    def crear_gui(self, tipo):
        self.recordar()
        n = len(self.p["gui"]) + 1
        self.p["gui"].append(dict(tipo=tipo, nombre=f"{tipo}{n}", x="8", y="16", w="40", h="8",
                                  color="5", texto="PUNTOS {puntos}", valor="puntos",
                                  maximo="10", visible="si"))
        self.sel, self.obj, self.gsel = None, None, n - 1
        self.pincel.set("mover")
        self.pintar_mapa()
        self.inspector()

    def ver_gui(self, g):
        claves = ["nombre", "x", "y", "color", "visible"]
        claves += {"texto": ["texto"], "panel": ["w", "h"],
                   "barra": ["w", "h", "valor", "maximo"]}[g["tipo"]]
        for clave in claves:
            ttk.Label(self.panel, text=clave.capitalize()).pack(anchor="w")
            var = tk.StringVar(value=g[clave])

            def cambiar(*_, clave=clave, var=var):
                g[clave] = var.get()
                self.pintar_mapa()
                self.jerarquia()

            var.trace_add("write", cambiar)
            w = ttk.Entry(self.panel, textvariable=var)
            w.var = var
            w.pack(fill="x")

        def borrar():
            self.recordar()
            self.p["gui"].remove(g)
            self.gsel = None
            self.pintar_mapa()
            self.inspector()

        ttk.Button(self.panel, text="Borrar", command=borrar).pack(pady=8)

    def jerarquia(self):
        a = self.arbol
        a.delete(*a.get_children())
        vistos = set()
        a.insert("", "end", iid="gui", text="GUI", open=True)
        for i, g in enumerate(self.p["gui"]):
            a.insert("gui", "end", iid=f"g{i}", text=g["nombre"])
        a.insert("", "end", iid="vars", text="Variables", open=True)
        for k, v in self.p["variables"].items():
            a.insert("vars", "end", iid=f"v:{k}", text=f"{k} = {v}")
        a.insert("", "end", iid="objs", text="Objetos", open=True)
        for i, o in enumerate(self.p["objetos"]):
            a.insert("objs", "end", iid=f"o{i}", text=o["nombre"])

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
        self.gsel = None
        if i.startswith("v:"):
            v = simpledialog.askstring(i[2:], "Valor inicial (vacio la borra):",
                                       initialvalue=self.p["variables"][i[2:]])
            if v is not None:
                self.recordar()
                if v:
                    self.p["variables"][i[2:]] = v
                else:
                    del self.p["variables"][i[2:]]
                self.jerarquia()
        if i[:1] == "g" and i[1:].isdigit():
            self.sel, self.obj, self.gsel = None, None, int(i[1:])
            self.pintar()
            self.inspector()
        if i[:1] == "o" and i[1:].isdigit():
            self.recordar()
            self.sel, self.obj = None, int(i[1:])
            self.pintar()
            self.inspector()
        if i.isdigit():
            self.recordar()
            self.sel, self.obj = self.nodo(int(i)), None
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
        if self.gsel is not None:
            return self.ver_gui(self.p["gui"][self.gsel])
        if self.obj is not None:
            return self.ver_objeto(self.p["objetos"][self.obj])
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
            if isinstance(tipo, list) or tipo in ("s", "o", "v", "op", "g"):
                opciones = (list(self.p["variables"]) if tipo == "v" else
                            [">=", "<=", "==", "!=", ">", "<"] if tipo == "op" else
                            [g["nombre"] for g in self.p["gui"]] if tipo == "g" else
                            list(self.p["sprites"]) if tipo == "s" else
                            [o["nombre"] for o in self.p["objetos"]] if tipo == "o" else tipo)
                w = ttk.Combobox(self.panel, textvariable=var, values=opciones, state="readonly")
            else:
                w = ttk.Entry(self.panel, textvariable=var)
            w.var = var
            w.pack(fill="x")
        ttk.Button(self.panel, text="Borrar nodo", command=self.borrar).pack(pady=16)

    def ver_objeto(self, o):
        for clave in ("nombre", "sprite", "color", "x", "y"):
            ttk.Label(self.panel, text=clave.capitalize()).pack(anchor="w")
            var = tk.StringVar(value=o[clave])

            def cambiar(*_, clave=clave, var=var):
                o[clave] = var.get()
                self.pintar_mapa()
                self.jerarquia()

            var.trace_add("write", cambiar)
            if clave == "sprite":
                w = ttk.Combobox(self.panel, textvariable=var, state="readonly",
                                 values=list(self.p["sprites"]))
            else:
                w = ttk.Entry(self.panel, textvariable=var)
            w.var = var
            w.pack(fill="x")
        ttk.Label(self.panel, text="Script (cada cuadro)").pack(anchor="w", pady=(8, 0))
        t = tk.Text(self.panel, width=28, height=8, bg="#282828", fg="#d2d2d2",
                    insertbackground="white", font=("Consolas", 9), undo=True)
        t.insert("1.0", o["script"])
        t.pack(fill="x")
        t.bind("<KeyRelease>", lambda e: o.update(script=t.get("1.0", "end-1c")))
        for nombre, guion in GUIONES.items():
            ttk.Button(self.panel, text=nombre, command=lambda g=guion: (
                self.recordar(), o.update(script=g), self.inspector())).pack(fill="x")
        ttk.Button(self.panel, text="Borrar objeto", command=self.borrar_objeto).pack(pady=8)

    def crear_objeto(self):
        self.recordar()
        n = len(self.p["objetos"]) + 1
        self.p["objetos"].append(dict(nombre=f"objeto{n}", sprite="heroe", color="4",
                                      x="64", y="40", script=""))
        self.sel, self.obj = None, n - 1
        self.pincel.set("mover")
        self.pintar_mapa()
        self.inspector()

    def borrar_objeto(self):
        self.recordar()
        del self.p["objetos"][self.obj]
        self.obj = None
        self.pintar_mapa()
        self.inspector()

    def pintar_mapa(self):
        self.cmapa.delete("all")
        for y, fila in enumerate(self.p["mapa"]):
            for x, t in enumerate(fila):
                self.cmapa.create_rectangle(x * 32, y * 32, x * 32 + 32, y * 32 + 32,
                                            fill=TINTA[t], outline="#555")
        for g in self.p["gui"]:
            try:
                x, y, w, h = (int(g[k]) * 4 for k in ("x", "y", "w", "h"))
                self.cmapa.create_rectangle(x, y, x + w, y + h, outline=HEX[int(g["color"])], width=2)
                self.cmapa.create_text(x + 2, y + 2, anchor="nw", text=g["nombre"], fill="white")
            except (ValueError, IndexError):
                pass
        for o in self.p["objetos"]:
            try:
                x, y = int(o["x"]) * 4, int(o["y"]) * 4
            except ValueError:
                continue
            for j, fila in enumerate(self.p["sprites"][o["sprite"]]):
                for i, t in enumerate(fila):
                    if t == "#":
                        self.cmapa.create_rectangle(x + i * 4, y + j * 4, x + i * 4 + 4,
                                                    y + j * 4 + 4, fill="#ff8a38", width=0)

    def tocar_mapa(self, e):
        if self.pincel.get() == "mover":
            if e.type == tk.EventType.ButtonPress:
                self.gsel = next((i for i, g in enumerate(self.p["gui"])
                                  if 0 <= e.x - int(g["x"]) * 4 < int(g["w"]) * 4
                                  and 0 <= e.y - int(g["y"]) * 4 < int(g["h"]) * 4), None)
                if self.gsel is not None:
                    self.sel, self.obj = None, None
                    self.recordar()
                    return self.inspector()
            elif self.gsel is not None:
                self.p["gui"][self.gsel].update(x=str(e.x // 4), y=str(e.y // 4))
                self.pintar_mapa()
                return self.inspector()
            if e.type == tk.EventType.ButtonPress:
                self.obj = next((i for i, o in enumerate(self.p["objetos"])
                                 if 0 <= e.x - int(o["x"]) * 4 < 32
                                 and 0 <= e.y - int(o["y"]) * 4 < 32), None)
                self.sel = None
                self.recordar()
            elif self.obj is not None:
                self.p["objetos"][self.obj].update(
                    x=str(max(0, min(120, e.x // 4 - 4))), y=str(max(0, min(88, e.y // 4 - 4))))
                self.pintar_mapa()
            self.inspector()
            return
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
                for v, (_, _, t) in zip(n["v"], campos):
                    if t == "v" and v not in self.p["variables"]:
                        raise ValueError(f"Elige una variable en el nodo {n['tipo']}")
                valores = [v if t in ("c", "v", "op") else f"({v})" if t == "x"
                           else f"int({v})" if t == "n" else repr(v)
                           for v, (_, _, t) in zip(n["v"], campos)]
                lineas.append(sangria + plantilla.format(*valores))
                if plantilla.startswith("if ") and plantilla.endswith(":"):
                    sangria += "    "
                    if not self.nodo(n["sig"]):
                        lineas.append(sangria + "pass")
                n = self.nodo(n["sig"])
        s = [f"SPRITES = {self.p['sprites']!r}", f"MAPA = {self.p['mapa']!r}",
             f"OBJETOS = {self.p['objetos']!r}", f"GUI = {self.p['gui']!r}", f"VARIABLES = {self.p['variables']!r}",
             MOTOR, self.codigo.get("1.0", "end")]
        extra = "".join(f", {v}" for v in self.p["variables"])
        for i, o in enumerate(self.p["objetos"]):
            s += [f"def guion_{i}(yo):", "    global x, y, puntos" + extra]
            s += ["    " + l for l in o["script"].splitlines()] + ["    pass"]
        nombres = ", ".join(f"guion_{i}" for i in range(len(self.p["objetos"])))
        s.append(f"GUIONES = [{nombres}]")
        partes["actualizar"] += ["    mover_balas()", "    for o in list(objetos):", "        if o.activo: GUIONES[o.i](o)"]
        partes["dibujar"] += ["    for o in objetos:",
                              "        if o.activo: sprite(SPRITES[o.sprite], o.x, o.y, o.color)"]
        partes["dibujar"] += ["    dibujar_gui()"]
        partes["dibujar"] += ["    for b in balas: rect(b[0], b[1], 2, 2, 5)",
                              "    if fin:", "        rect(8, 38, 112, 18, 0)",
                              "        texto(fin, 14, 43, 5)"]
        for f, lineas in partes.items():
            s += [f"def {f}():", "    global x, y, puntos, mapa" + extra]
            s += {"iniciar": ["    reiniciar()"], "actualizar": ["    if fin: return", "    tic()"], "dibujar": ["    limpiar(0)"]}.get(f, [])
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
        menu = tk.Menu(self.raiz, tearoff=0)
        for cual in ("Exploracion", "Plataformas", "Disparos", "Esquivar"):
            menu.add_command(label=cual, command=lambda c=cual: (
                self.recordar(), self.poner(plantilla(c))))
        menu.tk_popup(self.raiz.winfo_pointerx(), self.raiz.winfo_pointery())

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
