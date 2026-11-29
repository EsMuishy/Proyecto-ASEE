"""
sembrar_emulador.py — Carga los datos de prueba en el emulador de Firebase (Práctica 3).

El emulador (contenedor "firebase" de docker-compose.yml) arranca vacío. Este script escribe en él
los mismos datos de prueba que usa el modo memoria, llamando a dao/firebase/semilla.py de cada
microservicio, y crea en Authentication las cuentas de los usuarios de prueba (C1).

Lo ejecuta el contenedor "semilla" de docker-compose.yml, una vez, antes de arrancar C1-C7. También
se puede lanzar a mano contra un emulador:

    FIRESTORE_EMULATOR_HOST=localhost:8080 FIREBASE_AUTH_EMULATOR_HOST=localhost:9099 \\
        python servicios/sembrar_emulador.py

Reglas:
  - Solo funciona contra el emulador: sin FIRESTORE_EMULATOR_HOST se niega a escribir, para no tocar
    nunca la base de datos real de PI.
  - Es idempotente: cada microservicio sembrado deja una marca en _semilla/{cN}, y si la marca ya
    está no se vuelve a escribir. Así los datos que se cambien desde la web sobreviven a un
    "docker compose up" (el volumen los conserva y la semilla no los pisa).
  - Un microservicio sin dao/firebase/semilla.py se salta con un aviso.
  - Cada microservicio se siembra con SU conector, así que con SUBSONIC_FIRESTORE_BD=por-servicio
    sus datos (y su marca) van a su propia base de datos (c1, c2...), igual que cuando arranca.
"""
import importlib
import os
import sys
import time
from datetime import datetime, timezone

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from generar import SERVICIOS  # noqa: E402

# Orden: primero los que no dependen de nadie (como los eventos de dominio: C1 -> C3 -> C2 -> C4-C7)
ORDEN = ["c1", "c3", "c2", "c4", "c5", "c6", "c7"]
MARCAS = "_semilla"


def modulo(codigo, nombre):
    """Importa <paquete>.dao.firebase.<nombre> del microservicio, o None si no existe."""
    _, paquete, _ = SERVICIOS[codigo]
    src = os.path.join(HERE, paquete, "src")
    if src not in sys.path:
        sys.path.insert(0, src)
    try:
        return importlib.import_module(f"{paquete}.dao.firebase.{nombre}")
    except ModuleNotFoundError as e:
        if e.name == f"{paquete}.dao.firebase.{nombre}":
            return None
        raise


def conectar(codigo="c1", intentos=30):
    """Conector de Firebase del microservicio (apunta a su base de datos). Espera a que el emulador responda."""
    conector = modulo(codigo, "firebaseConnector").FirebaseConnector()
    for intento in range(intentos):
        try:
            conector.coleccion(MARCAS).document("prueba").get()
            return conector
        except Exception as e:                      # el emulador todavía está arrancando
            if intento == intentos - 1:
                raise
            print(f"  Esperando al emulador ({e.__class__.__name__})...")
            time.sleep(2)


def main():
    if not os.environ.get("FIRESTORE_EMULATOR_HOST"):
        sys.exit("Falta FIRESTORE_EMULATOR_HOST: este script solo escribe en el emulador de Firebase, "
                 "nunca en la base de datos real.")
    conector_c1 = conectar("c1")
    print(f"Sembrando el emulador {os.environ['FIRESTORE_EMULATOR_HOST']} (proyecto {conector_c1.proyecto})")

    for codigo in ORDEN:
        nombre = SERVICIOS[codigo][1]
        conector = conectar(codigo)
        marca = conector.coleccion(MARCAS).document(codigo)
        if marca.get().exists:
            print(f"  {codigo.upper()} {nombre}: ya tenía datos, no se toca")
            continue
        semilla = modulo(codigo, "semilla")
        if semilla is None:
            print(f"  {codigo.upper()} {nombre}: AVISO, no tiene dao/firebase/semilla.py; se queda vacío")
            continue
        n = semilla.sembrar(conector)
        marca.set({"documentos": n, "fecha": datetime.now(timezone.utc).isoformat()})
        print(f"  {codigo.upper()} {nombre}: {n} documentos (base de datos {conector.bd})")

    if os.environ.get("FIREBASE_AUTH_EMULATOR_HOST"):
        n = modulo("c1", "semilla").sembrar_auth(conector_c1)
        print(f"  Authentication: {n} cuentas nuevas de usuarios de prueba")
    else:
        print("  Authentication: sin FIREBASE_AUTH_EMULATOR_HOST, no se crean cuentas")
    print("Listo.")


if __name__ == "__main__":
    main()
