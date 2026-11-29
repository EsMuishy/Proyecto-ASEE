"""
arrancar.py — Arranca uno, varios o todos los microservicios, cada uno en su puerto.

Uso (desde la raiz del repositorio):
    python servicios/arrancar.py c3                # C3 en http://127.0.0.1:8003/docs
    python servicios/arrancar.py todos             # los 8 a la vez (C8 en el 8000)
    python servicios/arrancar.py c2 c3 c4          # solo esos
    python servicios/arrancar.py todos --firebase  # con Firestore (clave de servicio de PI)

Opciones:
    --firebase        usa la base de datos real (SUBSONIC_MODE=firebase); si no, los datos de prueba
                      en memoria, que se pierden al parar.
    --simuladas       C2 y C7 no llaman a C3/C4/C2 de verdad: usan las respuestas simuladas, para
                      probar uno solo sin arrancar los demas.
    --sin-publicador  no entrega los eventos del outbox a los demas microservicios.
    --no-reload       no se reinicia al cambiar el codigo (con varios a la vez nunca se reinician).

Solo C8 escucha en la red (0.0.0.0); C1-C7 solo en 127.0.0.1, porque son internos y se llega a ellos
a traves de C8 (ADR-04).

Con --firebase hay que dar el secreto con el que C8 firma el contexto de seguridad que reciben C1-C7
(ADR-11) en la variable SUBSONIC_CONTEXT_SECRET, el mismo para los 8. Sin ella se usaria el valor de
desarrollo, que esta en el repositorio, y cualquiera podria firmar un contexto de admin.

Por defecto cada microservicio llama a los demas por HTTP (impl/llamadas.py) y su publicador
entrega los eventos de su outbox a los consumidores (impl/publicador.py). Las direcciones son
http://127.0.0.1:<puerto>; se cambian con SUBSONIC_URL_C1 ... SUBSONIC_URL_C8.
"""
import os
import subprocess
import sys
import time

import uvicorn

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from generar import SERVICIOS  # noqa: E402

OPCIONES = {"--firebase", "--simuladas", "--sin-publicador", "--no-reload"}
SECRETO_DESARROLLO = "subsonic-desarrollo"     # el de impl/comun.py; solo vale para los datos de prueba


def host(codigo):
    """Solo C8 (la puerta de entrada) escucha en la red; C1-C7 solo en este ordenador (ADR-04)."""
    return "0.0.0.0" if codigo == "c8" else "127.0.0.1"


def comprobar_secreto(opciones):
    """Con la base de datos real no se arranca con el secreto de desarrollo, que esta en el repositorio."""
    if "--firebase" in opciones and os.environ.get("SUBSONIC_CONTEXT_SECRET", SECRETO_DESARROLLO) == SECRETO_DESARROLLO:
        sys.exit("Con --firebase hace falta un secreto propio en SUBSONIC_CONTEXT_SECRET (el mismo para los 8).\n"
                 "  Generar uno:  python -c \"import secrets; print(secrets.token_hex(32))\"\n"
                 "  Windows:      set SUBSONIC_CONTEXT_SECRET=<el secreto>\n"
                 "  Linux/macOS:  export SUBSONIC_CONTEXT_SECRET=<el secreto>")


def preparar_entorno(opciones):
    os.environ["SUBSONIC_MODE"] = "firebase" if "--firebase" in opciones else os.environ.get("SUBSONIC_MODE", "memory")
    os.environ["SUBSONIC_LLAMADAS"] = "simuladas" if "--simuladas" in opciones else "http"
    os.environ["SUBSONIC_PUBLICADOR"] = "0" if "--sin-publicador" in opciones else "1"


def uno(codigo, opciones):
    _, pkg, puerto = SERVICIOS[codigo]
    src = os.path.join(HERE, pkg, "src")
    preparar_entorno(opciones)
    os.chdir(src)
    sys.path.insert(0, src)
    print(f"\n  {pkg} -> http://127.0.0.1:{puerto}/docs  (datos: {os.environ['SUBSONIC_MODE']}, "
          f"llamadas: {os.environ['SUBSONIC_LLAMADAS']}, publicador: {os.environ['SUBSONIC_PUBLICADOR'] == '1'})\n")
    if "--no-reload" in opciones:
        uvicorn.run(f"{pkg}.main:app", host=host(codigo), port=puerto)
    else:
        uvicorn.run(f"{pkg}.main:app", host=host(codigo), port=puerto, reload=True, reload_dirs=[src])


def varios(codigos, opciones):
    """Un proceso por microservicio. Ctrl+C los para todos."""
    procesos = []
    for codigo in codigos:
        orden = [sys.executable, os.path.abspath(__file__), codigo, "--no-reload", *sorted(opciones - {"--no-reload"})]
        procesos.append((codigo, subprocess.Popen(orden)))
        time.sleep(0.3)
    time.sleep(2)
    print("\n  En marcha (Ctrl+C para pararlos todos):")
    for codigo in codigos:
        _, pkg, puerto = SERVICIOS[codigo]
        print(f"    {codigo.upper()}  http://127.0.0.1:{puerto}/docs   {pkg}")
    print()
    avisados = set()
    try:
        while len(avisados) < len(procesos):
            for codigo, proceso in procesos:
                if codigo not in avisados and proceso.poll() is not None:
                    avisados.add(codigo)
                    print(f"\n  {codigo.upper()} se ha parado (codigo {proceso.returncode}); los demas siguen.")
            time.sleep(1)
    except KeyboardInterrupt:
        pass
    finally:
        for _, proceso in procesos:
            if proceso.poll() is None:
                proceso.terminate()
        for _, proceso in procesos:
            try:
                proceso.wait(timeout=10)
            except subprocess.TimeoutExpired:
                proceso.kill()


def main():
    argumentos = [a.lower() for a in sys.argv[1:]]
    opciones = {a for a in argumentos if a.startswith("--")}
    codigos = [a for a in argumentos if not a.startswith("--")]
    if codigos == ["todos"]:
        codigos = list(SERVICIOS)
    malos = [a for a in codigos if a not in SERVICIOS] + sorted(opciones - OPCIONES)
    if not codigos or malos:
        sys.exit(f"Uso: python servicios/arrancar.py <todos|{'|'.join(SERVICIOS)}> [mas codigos] "
                 f"[{'] ['.join(sorted(OPCIONES))}]" + (f"\nNo reconozco: {', '.join(malos)}" if malos else ""))
    comprobar_secreto(opciones)
    if len(codigos) == 1:
        uno(codigos[0], opciones)
    else:
        varios(codigos, opciones)


if __name__ == "__main__":
    main()
