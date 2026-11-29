"""
Pruebas de concurrencia con Firestore (comentario del profesor a la Práctica 2: los microservicios
comparten proyecto de Firebase, así que hay que verificar con pruebas de concurrencia que sus datos
no se mezclan).

Arrancan los 8 microservicios en modo Firebase contra el EMULADOR de Firestore (nunca contra la base
de datos real), con SUBSONIC_FIRESTORE_BD=por-servicio: cada microservicio tiene su propia base de
datos de Firestore (c1 ... c8). C4, C5 y C6 arrancan con varios procesos cada uno, como si fueran
réplicas, para que las transacciones compitan de verdad en Firestore (un solo proceso de uvicorn
atiende las peticiones de una en una, porque los DAO son síncronos).

Luego lanzan muchas peticiones a la vez y comprueban que:
  - nunca se venden más entradas que el cupo de un abono (C5, cupo en 20 fragmentos, ADR-18);
  - el stock de un producto nunca queda negativo (C6);
  - un espacio solo lo puede solicitar un proveedor (C4);
  - todo lo anterior también se cumple con los tres servicios cargados a la vez;
  - C7 cuenta cada venta una sola vez, aunque varios procesos del publicador entreguen el mismo evento;
  - cada microservicio solo ha escrito en su base de datos, y nadie en la (default).

Hace falta Java 21 y el emulador de Firestore, que se descarga con firebase-tools:

    npm install -g firebase-tools
    firebase setup:emulators:firestore

(queda en ~/.cache/firebase/emulators/). También se puede indicar el .jar con SUBSONIC_EMULADOR_FIRESTORE.
Si no está, estas pruebas se saltan y las demás se pasan igual.

    python servicios/probar.py e2e
"""
import glob
import os
import shutil
import socket
import subprocess
import time
import uuid
from concurrent.futures import ThreadPoolExecutor

import httpx
import pytest

from conftest import LISTA, Sistema, como, esperar
from test_sistema import publicar

PUERTO_EMULADOR = 19080
PROYECTO = "subsonic-concurrencia"
PUERTOS = {codigo: 19000 + (puerto % 8000) for codigo, (_, _, puerto) in LISTA.items()}
REPLICAS = {"c4": 3, "c5": 3, "c6": 3}

ADMIN = como("u_admin", "admin")

# Colecciones de cada microservicio (servicios/MODELO_DATOS.md). _semilla es la marca de sembrar_emulador.py.
COLECCIONES = {
    "c1": {"users", "outbox_c1"},
    "c2": {"events", "slots", "outbox_c2"},
    "c3": {"artists", "songs", "musicgenre", "artist_slots", "outbox_c3"},
    "c4": {"spaces", "rentals", "event_refs_c4", "outbox_c4"},
    "c5": {"passes", "tickets", "event_refs_c5", "outbox_c5"},
    "c6": {"merch", "merch_orders", "outbox_c6"},
    "c7": {"stats_event_sales", "stats_spaces", "stats_merch", "stats_users", "stats_artists", "user_affinity",
           "processed_events"},
    "c8": {"user_sessions", "role_revocations"},
}


def jar_del_emulador():
    if os.environ.get("SUBSONIC_EMULADOR_FIRESTORE"):
        return os.environ["SUBSONIC_EMULADOR_FIRESTORE"]
    jars = sorted(glob.glob(os.path.join(os.path.expanduser("~"), ".cache", "firebase", "emulators",
                                         "cloud-firestore-emulator-*.jar")))
    return jars[-1] if jars else None


def responde(puerto):
    with socket.socket() as s:
        s.settimeout(0.5)
        return s.connect_ex(("127.0.0.1", puerto)) == 0


@pytest.fixture(scope="module")
def emulador():
    jar = jar_del_emulador()
    if not jar or not shutil.which("java"):
        pytest.skip("Sin emulador de Firestore (hace falta Java y 'firebase setup:emulators:firestore'): "
                    "se saltan las pruebas de concurrencia")
    proceso = subprocess.Popen(["java", "-jar", jar, "--host", "127.0.0.1", "--port", str(PUERTO_EMULADOR)],
                               stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        assert esperar(lambda: responde(PUERTO_EMULADOR), 60), "El emulador de Firestore no arranca"
        yield f"127.0.0.1:{PUERTO_EMULADOR}"
    finally:
        proceso.terminate()
        proceso.wait(20)


@pytest.fixture(scope="module")
def sistema(emulador):
    entorno = {"SUBSONIC_MODE": "firebase", "FIRESTORE_EMULATOR_HOST": emulador, "GOOGLE_CLOUD_PROJECT": PROYECTO,
               "SUBSONIC_FIRESTORE_BD": "por-servicio"}
    s = Sistema(PUERTOS, entorno, REPLICAS)
    try:
        for codigo in LISTA:
            s.arrancar(codigo)
        for codigo in LISTA:
            s.listo(codigo)
        yield s
    finally:
        for codigo in list(s.procesos):
            s.parar(codigo)


# ------------------------------------------------------------------ preparación (por la API, como el admin)
def evento_publicado(s):
    r = s.post("c2", "/events", {"name": f"Concurrencia {uuid.uuid4().hex[:6]}", "date": "2027-10-01",
                                 "end_date": "2027-10-02", "location": "Oporto"}, ADMIN)
    assert r.status_code == 201, r.text
    event_id = r.json()["event_id"]
    publicar(s, event_id)
    return event_id


def abono(s, event_id, cupo, precio=30.0):
    cuerpo = {"event_id": event_id, "name": "Abono concurrencia", "price": precio, "quota": cupo}
    r = esperar(lambda: (lambda r: r if r.status_code == 201 else None)(s.post("c5", "/passes", cuerpo, ADMIN)), 20)
    assert r, "C5 no ha recibido el evento de C2"
    pass_id = r.json()["pass_id"]
    # Hasta que no llega EventoPublicado, C5 responde 409; se espera a que esté listo sin comprar nada
    assert esperar(lambda: s.get("c5", f"/passes/{pass_id}", ADMIN).status_code == 200, 20)
    return pass_id


def producto(s, stock):
    r = s.post("c6", "/merch", {"name": f"Camiseta {uuid.uuid4().hex[:6]}", "category": "ropa", "price": 25.0,
                                "stock": stock}, ADMIN)
    assert r.status_code == 201, r.text
    return r.json()["merch_id"]


def espacio(s, event_id):
    cuerpo = {"event_id": event_id, "space_type": "food truck", "location": "Zona Este", "size": 20, "price": 500.0}
    r = esperar(lambda: (lambda r: r if r.status_code == 201 else None)(s.post("c4", "/spaces", cuerpo, ADMIN)), 20)
    assert r, "C4 no ha recibido el evento de C2"
    return r.json()["space_id"]


# ------------------------------------------------------------------ peticiones a la vez
def a_la_vez(peticiones):
    """Lanza todas las peticiones (funciones sin argumentos que devuelven un código HTTP) a la vez,
    cada una en su hilo, y devuelve la lista de códigos."""
    with ThreadPoolExecutor(max_workers=len(peticiones)) as hilos:
        return list(hilos.map(lambda f: f(), peticiones))


def post(s, codigo, ruta, cuerpo, headers):
    def peticion():
        with httpx.Client(timeout=30) as http:
            return http.post(s.url(codigo, ruta), json=cuerpo, headers=headers).status_code
    return peticion


def sin_errores(codigos):
    """Las que no se confirman acaban en 409 (agotado, sin stock, ya solicitado) o, si Firestore no ha podido
    confirmar la transaccion por la contencion, en 503 con Retry-After: nunca en un 500."""
    return set(codigos) <= {201, 409, 503}


def compras(s, pass_id, n, prefijo):
    return [post(s, "c5", "/tickets", {"pass_id": pass_id}, como(f"{prefijo}{i}", "client")) for i in range(n)]


def pedidos(s, merch_id, n, prefijo):
    return [post(s, "c6", "/orders", {"merch_id": merch_id, "quantity": 1}, como(f"{prefijo}{i}", "client"))
            for i in range(n)]


def solicitudes(s, space_id, n, prefijo):
    return [post(s, "c4", f"/spaces/{space_id}/rentals", {"comment": "Concurrencia"}, como(f"{prefijo}{i}", "provider"))
            for i in range(n)]


def disponibles(s, pass_id):
    return s.get("c5", f"/passes/{pass_id}", ADMIN).json()["available"]


def stock(s, merch_id):
    return s.get("c6", f"/merch/{merch_id}", ADMIN).json()["stock"]


def vendidas_en_c7(s, event_id):
    r = s.get("c7", f"/stats/events/{event_id}", ADMIN)
    return r.json()["tickets_sold"] if r.status_code == 200 else 0


def unidades_en_c7(s, merch_id):
    return next((p["units"] for p in s.get("c7", "/stats/merch", ADMIN).json() if p["merch_id"] == merch_id), 0)


# ------------------------------------------------------------------ pruebas
def test_nunca_se_venden_mas_entradas_que_el_cupo(sistema):
    event_id = evento_publicado(sistema)
    pass_id = abono(sistema, event_id, cupo=15)
    codigos = a_la_vez(compras(sistema, pass_id, 40, "fan_cupo_"))
    assert codigos.count(201) == 15 and sin_errores(codigos), codigos
    assert disponibles(sistema, pass_id) == 0
    assert esperar(lambda: vendidas_en_c7(sistema, event_id) == 15, 20), "C7 no cuenta exactamente 15 ventas"


def test_el_stock_nunca_queda_negativo(sistema):
    merch_id = producto(sistema, stock=10)
    codigos = a_la_vez(pedidos(sistema, merch_id, 30, "fan_stock_"))
    assert codigos.count(201) == 10 and sin_errores(codigos), codigos
    assert stock(sistema, merch_id) == 0
    assert esperar(lambda: unidades_en_c7(sistema, merch_id) == 10, 20), "C7 no cuenta exactamente 10 unidades"


def test_un_espacio_solo_lo_solicita_un_proveedor(sistema):
    event_id = evento_publicado(sistema)
    space_id = espacio(sistema, event_id)
    # hasta que C4 recibe EventoPublicado no deja solicitar: se espera con un GET, sin solicitar nada
    assert esperar(lambda: sistema.get("c4", f"/spaces/{space_id}", ADMIN).status_code == 200, 20)
    time.sleep(1)
    codigos = a_la_vez(solicitudes(sistema, space_id, 12, "proveedor_"))
    assert codigos.count(201) == 1 and sin_errores(codigos), codigos
    assert sistema.get("c4", f"/spaces/{space_id}", ADMIN).json()["status"] == "requested"


def test_los_tres_servicios_cargados_a_la_vez(sistema):
    """C4, C5 y C6 escriben a la vez en Firestore: cada uno respeta sus reglas sin afectar a los demás."""
    event_id = evento_publicado(sistema)
    pass_id = abono(sistema, event_id, cupo=12, precio=50.0)
    merch_id = producto(sistema, stock=8)
    space_id = espacio(sistema, event_id)
    assert esperar(lambda: sistema.get("c4", f"/spaces/{space_id}", ADMIN).status_code == 200, 20)
    time.sleep(1)

    peticiones = (compras(sistema, pass_id, 30, "mix_fan_") + pedidos(sistema, merch_id, 20, "mix_merch_")
                  + solicitudes(sistema, space_id, 10, "mix_prov_"))
    codigos = a_la_vez(peticiones)
    entradas, merch, alquileres = codigos[:30], codigos[30:50], codigos[50:]
    assert entradas.count(201) == 12 and merch.count(201) == 8 and alquileres.count(201) == 1, codigos
    assert sin_errores(codigos), codigos
    assert disponibles(sistema, pass_id) == 0 and stock(sistema, merch_id) == 0
    assert esperar(lambda: vendidas_en_c7(sistema, event_id) == 12, 20)
    assert esperar(lambda: unidades_en_c7(sistema, merch_id) == 8, 20)
    ingresos = sistema.get("c7", f"/stats/events/{event_id}", ADMIN).json()["revenue"]
    assert ingresos == 12 * 50.0


def test_cada_microservicio_solo_escribe_en_su_base_de_datos(sistema, emulador):
    """Se ejecuta la última: después de toda la carga anterior, cada base de datos solo tiene las
    colecciones de su dueño, y la (default), que comparten si no se usa por-servicio, está vacía."""
    from google.auth.credentials import AnonymousCredentials
    from google.cloud import firestore

    os.environ["FIRESTORE_EMULATOR_HOST"] = emulador

    def colecciones(bd):
        cliente = firestore.Client(project=PROYECTO, credentials=AnonymousCredentials(), database=bd)
        return {c.id for c in cliente.collections()}

    assert colecciones("(default)") == set()
    for codigo, suyas in COLECCIONES.items():
        ajenas = colecciones(codigo) - suyas - {"_semilla"}
        assert not ajenas, f"{codigo.upper()} tiene colecciones de otro microservicio: {ajenas}"
    # y las que más se han usado están donde deben
    assert {"passes", "tickets", "outbox_c5"} <= colecciones("c5")
    assert {"merch", "merch_orders"} <= colecciones("c6")
    assert {"spaces", "rentals"} <= colecciones("c4")
    assert {"stats_event_sales", "processed_events"} <= colecciones("c7")
