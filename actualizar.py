"""Actualizador de LUMA-8.
Publicar: py actualizar.py publicar VERSION URL_BASE  (con los .exe en esta carpeta)"""
import hashlib, json, os, sys, urllib.request
from tkinter import Tk, messagebox, simpledialog

BASE = os.path.dirname(os.path.abspath(
    sys.executable if getattr(sys, "frozen", False) else __file__))
ARCHIVOS = ["LUMA8.exe", "LUDEV.exe"]


def ruta(n):
    return os.path.join(BASE, n)


def leer(n):
    try:
        with open(ruta(n)) as f:
            return f.read().strip()
    except OSError:
        return ""


def bajar(url):
    if not url.startswith("https://"):
        raise ValueError("La direccion debe empezar con https://")
    with urllib.request.urlopen(url, timeout=30) as r:
        return r.read()


def publicar(version, base):
    datos = {"version": version, "archivos": {}}
    for n in ARCHIVOS:
        with open(ruta(n), "rb") as f:
            datos["archivos"][n] = {"url": base.rstrip("/") + "/" + n,
                                    "sha256": hashlib.sha256(f.read()).hexdigest()}
    with open(ruta("version.json"), "w") as f:
        json.dump(datos, f, indent=2)


def actualizar():
    Tk().withdraw()
    url = leer("servidor.txt")
    if not url:
        url = simpledialog.askstring("Actualizar", "Direccion https de version.json:")
        if not url:
            return
    try:
        info = json.loads(bajar(url))
        with open(ruta("servidor.txt"), "w") as f:
            f.write(url)
        if info["version"] == leer("version.txt"):
            return messagebox.showinfo("Actualizar", "Ya tienes la ultima version.")
        if not messagebox.askyesno("Actualizar", f"Instalar la version {info['version']}?\n"
                                   "Cierra LUMA8 y LUDEV antes."):
            return
        nuevos = {}
        for n, a in info["archivos"].items():
            if n not in ARCHIVOS:
                continue
            datos = bajar(a["url"])
            if hashlib.sha256(datos).hexdigest() != a["sha256"]:
                raise ValueError(f"{n} llego danado")
            nuevos[n] = datos
        for n, datos in nuevos.items():
            if os.path.exists(ruta(n)):
                os.replace(ruta(n), ruta(n + ".anterior"))
            with open(ruta(n), "wb") as f:
                f.write(datos)
        with open(ruta("version.txt"), "w") as f:
            f.write(info["version"])
        messagebox.showinfo("Actualizar", "Listo.")
    except Exception as e:
        messagebox.showerror("Actualizar", f"No se pudo actualizar:\n{e}")


if len(sys.argv) == 4 and sys.argv[1] == "publicar":
    publicar(sys.argv[2], sys.argv[3])
else:
    actualizar()
