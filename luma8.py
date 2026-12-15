"""LUMA-8: una consola de fantasia."""
import json
import os
import shutil
import sys
import pygame

ANCHO, ALTO, ESCALA, FPS = 128, 96, 6, 60
COLORES = [
    (16, 18, 34),     # 0 noche
    (58, 68, 102),    # 1 pizarra
    (139, 155, 180),  # 2 niebla
    (240, 244, 232),  # 3 blanco
    (232, 72, 85),    # 4 rojo
    (249, 194, 46),   # 5 amarillo
    (59, 206, 172),   # 6 turquesa
    (125, 91, 214),   # 7 violeta
]
TECLAS = {
    "izq": pygame.K_LEFT, "der": pygame.K_RIGHT,
    "arr": pygame.K_UP, "aba": pygame.K_DOWN,
    "a": pygame.K_z, "b": pygame.K_x, "eco": pygame.K_c,
}

BASE = os.path.dirname(os.path.abspath(
    sys.executable if getattr(sys, "frozen", False) else __file__))
CONFIG = os.path.join(BASE, "controles.json")


class Eco:
    """Recuerda los ultimos 3 segundos y los repite como un fantasma."""

    def __init__(self):
        self.borrar()

    def borrar(self):
        self.historia, self.copia, self.paso = [], [], 0

    def recordar(self, x, y):
        self.historia = (self.historia + [(x, y)])[-3 * FPS:]

    def activar(self):
        self.copia, self.paso = list(self.historia), 0

    def avanzar(self):
        self.paso = min(self.paso + 1, max(len(self.copia) - 1, 0))

    def posicion(self):
        return self.copia[self.paso] if self.copia else None


class Consola:
    def __init__(self, ruta):
        pygame.init()
        pygame.display.set_caption("LUMA-8")
        self.ventana = pygame.display.set_mode((ANCHO * ESCALA, ALTO * ESCALA))
        self.pantalla = pygame.Surface((ANCHO, ALTO))
        self.fuente = pygame.font.Font(None, 12)
        self.reloj = pygame.time.Clock()
        self.ruta = ruta
        self.eco = Eco()
        self.teclas = dict(TECLAS)
        try:
            with open(CONFIG) as f:
                self.teclas.update(json.load(f))
        except (OSError, ValueError):
            pass
        self.ahora, self.antes, self.sprites_usados = {}, {}, 0

    # --- funciones que pueden usar los cartuchos ---
    def limpiar(self, c=0):
        self.pantalla.fill(COLORES[c])

    def rect(self, x, y, w, h, c):
        self.pantalla.fill(COLORES[c], (x, y, w, h))

    def sprite(self, dibujo, x, y, c):
        if self.sprites_usados >= 64:
            return
        self.sprites_usados += 1
        for fy, fila in enumerate(dibujo[:8]):
            for fx, punto in enumerate(fila[:8]):
                if punto != ".":
                    self.rect(x + fx, y + fy, 1, 1, c)

    def texto(self, mensaje, x, y, c=3):
        self.pantalla.blit(self.fuente.render(mensaje, False, COLORES[c]), (x, y))

    def boton(self, nombre):
        return self.ahora.get(nombre, False)

    def pulsado(self, nombre):
        return self.boton(nombre) and not self.antes.get(nombre, False)

    def cargar(self):
        self.eco.borrar()
        juego = {n: getattr(self, n) for n in
                 ("limpiar", "rect", "sprite", "texto", "boton", "pulsado", "eco")}
        with open(self.ruta, encoding="utf-8") as archivo:
            exec(compile(archivo.read(), self.ruta, "exec"), juego)
        juego["iniciar"]()
        return juego

    def cuadro(self):
        pygame.transform.scale(self.pantalla, self.ventana.get_size(), self.ventana)
        pygame.display.flip()
        self.reloj.tick(FPS)

    def menu(self, opciones, sel):
        t = pygame.time.get_ticks()
        self.limpiar()
        for i in range(30):
            self.rect((i * 47 - t // (40 + i % 3 * 30)) % 128, i * 29 % 96, 1, 1, 1 + i % 2)
        self.rect(0, 0, 128, 15, 7)
        self.texto("LUMA-8", 5, 5, 0)
        self.texto("LUMA-8", 4, 4, 3)
        self.texto(f"{sel + 1}/{len(opciones)}", 104, 4, 5)
        primero = max(0, min(sel - 2, len(opciones) - 5))
        for i, nombre in enumerate(opciones[primero:primero + 5]):
            y, elegido = 19 + i * 13, primero + i == sel
            if elegido:
                self.rect(3, y - 2, 122, 12, 1)
                self.rect(3, y - 2, 2, 12, 5)
            if nombre.endswith(".luma"):
                self.rect(9, y, 7, 8, 6)
                self.rect(11, y + 2, 3, 3, 0)
            self.texto(nombre.replace(".luma", "").upper()[:18], 21, y + 1, 5 if elegido else 3)
        self.texto("ENTER jugar   ESC volver", 6, 87, 2)

    def correr(self):
        roms = os.path.join(BASE, "roms")
        os.makedirs(roms, exist_ok=True)
        demo = os.path.join(BASE, "eco.luma")
        if not os.listdir(roms) and os.path.exists(demo):
            shutil.copy(demo, roms)
        modo, sel, paso, juego, error = "menu", 0, 0, None, None
        if self.ruta:
            modo = "cargar"
        while True:
            lista = sorted(f for f in os.listdir(roms) if f.endswith(".luma"))
            opciones = lista + ["CONTROLES", "SALIR"]
            sel %= len(opciones)
            for ev in pygame.event.get():
                if ev.type == pygame.QUIT:
                    return
                if ev.type == pygame.DROPFILE and ev.file.endswith(".luma"):
                    destino = os.path.join(roms, os.path.basename(ev.file))
                    if os.path.abspath(ev.file) != os.path.abspath(destino):
                        shutil.copy(ev.file, destino)
                if ev.type != pygame.KEYDOWN:
                    continue
                if ev.key == pygame.K_ESCAPE:
                    modo = "menu"
                elif modo == "controles" and ev.key != pygame.K_r:
                    self.teclas[list(TECLAS)[paso]] = ev.key
                    paso += 1
                    if paso == len(TECLAS):
                        with open(CONFIG, "w") as f:
                            json.dump(self.teclas, f)
                        modo = "menu"
                elif modo == "juego" and ev.key == pygame.K_r:
                    modo = "cargar"
                elif modo == "menu":
                    sel += (ev.key == pygame.K_DOWN) - (ev.key == pygame.K_UP)
                    sel %= len(opciones)
                    if ev.key == pygame.K_RETURN:
                        if opciones[sel] == "SALIR":
                            return
                        if opciones[sel] == "CONTROLES":
                            modo, paso = "controles", 0
                        else:
                            self.ruta = os.path.join(roms, opciones[sel])
                            modo = "cargar"
            teclado = pygame.key.get_pressed()
            self.antes = self.ahora
            self.ahora = {n: teclado[k] for n, k in self.teclas.items()}
            self.sprites_usados = 0
            if modo == "menu":
                self.menu(opciones, sel)
            elif modo == "controles":
                self.limpiar()
                self.texto("PULSA LA TECLA PARA:", 4, 20)
                self.texto(list(TECLAS)[paso].upper(), 4, 36, 5)
                self.texto("ESC: cancelar", 4, 80, 2)
            else:
                try:
                    if modo == "cargar":
                        modo, error = "juego", None
                        juego = self.cargar()
                    if not error:
                        if self.pulsado("eco"):
                            self.eco.activar()
                        else:
                            self.eco.avanzar()
                        juego["actualizar"]()
                        juego["dibujar"]()
                except Exception as e:
                    error = f"{type(e).__name__}: {e}"
                if error:
                    self.limpiar()
                    self.texto("ERROR DE CARTUCHO", 4, 4, 4)
                    for i in range(6):
                        self.texto(error[i * 22:(i + 1) * 22], 4, 18 + i * 10)
            self.cuadro()


if __name__ == "__main__":
    Consola(sys.argv[1] if len(sys.argv) > 1 else None).correr()
    pygame.quit()
