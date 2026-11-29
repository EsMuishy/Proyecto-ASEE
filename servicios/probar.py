"""
probar.py — Ejecuta las pruebas de uno o varios microservicios.

Uso (desde la raiz del repositorio):
    python servicios/probar.py            # las de cada microservicio
    python servicios/probar.py c1 c3
    python servicios/probar.py e2e        # de extremo a extremo: arranca los 8 y prueba que se hablan
    python servicios/probar.py todo       # las de cada uno y despues las e2e
"""
import glob
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from generar import SERVICIOS  # noqa: E402


def main():
    codigos = [c.lower() for c in sys.argv[1:]] or list(SERVICIOS)
    if codigos == ["todo"]:
        codigos = [*SERVICIOS, "e2e"]
    fallos = 0
    for codigo in codigos:
        if codigo == "e2e":
            print("== E2E · los 8 microservicios arrancados (puertos 18000-18007)")
            fallos += subprocess.run([sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider", "."],
                                     cwd=os.path.join(HERE, "e2e")).returncode != 0
            continue
        pkg = SERVICIOS[codigo][1]
        carpeta = os.path.join(HERE, pkg)
        if not glob.glob(os.path.join(carpeta, "tests", "test_*.py")):
            print(f"== {codigo.upper()}: todavía sin pruebas")
            continue
        print(f"== {codigo.upper()} · {pkg}")
        entorno = dict(os.environ, PYTHONPATH=os.path.join(carpeta, "src"), SUBSONIC_MODE="memory")
        fallos += subprocess.run([sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider", "tests"],
                                 cwd=carpeta, env=entorno).returncode != 0
    sys.exit(1 if fallos else 0)


if __name__ == "__main__":
    main()
