"""
main.py — Punto de entrada de Subsonic Festival.

Uso (desde la carpeta subsonic/):
    python main.py              # modo auto: Firebase si se puede, si no demo
    python main.py --demo       # fuerza modo memoria (sin Internet ni Firebase)
    python main.py --firebase   # fuerza Firebase (falla si no hay credenciales)
    python main.py --port 8080  # otro puerto
    python main.py --no-reload  # sin recarga automatica al guardar

Luego abre http://localhost:8000
"""
import argparse
import os
import sys

import uvicorn

# Nos aseguramos de trabajar desde la carpeta del proyecto, se lance desde
# donde se lance (PyCharm, VS Code, terminal en otra carpeta...).
HERE = os.path.dirname(os.path.abspath(__file__))
os.chdir(HERE)
if HERE not in sys.path:
    sys.path.insert(0, HERE)


def main():
    parser = argparse.ArgumentParser(description="Subsonic Festival (ASEE)")
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--demo", action="store_true", help="datos en memoria, sin Firebase")
    group.add_argument("--firebase", action="store_true", help="obliga a usar Firebase")
    group.add_argument("--microservicios", action="store_true", help="datos de los microservicios a traves de C8 (puerto 8080)")
    parser.add_argument("--port", type=int, default=None, help="puerto (por defecto 8000)")
    parser.add_argument("--no-reload", action="store_true", help="desactiva la recarga automatica")
    args = parser.parse_args()

    # Los flags se pasan como variables de entorno para que tambien los vea
    # el proceso hijo que crea uvicorn con --reload.
    if args.demo:
        os.environ["SUBSONIC_MODE"] = "memory"
    elif args.firebase:
        os.environ["SUBSONIC_MODE"] = "firebase"
    elif args.microservicios:
        os.environ["SUBSONIC_MODE"] = "microservicios"
    if args.port:
        os.environ["SUBSONIC_PORT"] = str(args.port)

    import settings
    port = settings.get_port()
    print(f"\n  Subsonic Festival -> http://localhost:{port}   (docs API: /docs)\n")
    if args.no_reload:
        uvicorn.run("controller.controller:app", host="0.0.0.0", port=port)
    else:
        uvicorn.run("controller.controller:app", host="0.0.0.0", port=port,
                    reload=True, reload_dirs=[HERE])


if __name__ == "__main__":
    main()
