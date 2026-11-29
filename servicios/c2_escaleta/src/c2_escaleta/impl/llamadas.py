"""
llamadas.py — Comunicacion entre microservicios por HTTP (semana 3). Igual en los 8.

  - direccion(codigo): URL base de otro microservicio. Por defecto http://127.0.0.1:<puerto>
    (los de servicios/arrancar.py; 127.0.0.1 y no localhost porque en Windows localhost prueba
    antes ::1, que no escucha, y cada conexion nueva tarda ~2 s: con varias a la vez se pasa ESPERA); se cambia con SUBSONIC_URL_C1 ... SUBSONIC_URL_C8, por
    ejemplo SUBSONIC_URL_C3=http://c3:8003 si se arrancan en contenedores.
  - get(codigo, ruta, params): llamada sincrona de consulta (I-05, I-06, I-12...). Propaga el
    contexto de seguridad de la peticion que se esta atendiendo (ADR-11); si no hay (un visitante),
    va con un pase de servicio. Si el otro no responde, o responde 5xx, lanza 503
    (ErrorApi.servicio_no_disponible) para que la operacion no guarde nada a medias.
  - reenviar(codigo, metodo, ruta, ...): para C8. Hace la peticion tal cual y devuelve
    (status, json) del otro, sea cual sea (un 409 de C5 se le devuelve igual al cliente); solo si
    no responde lanza 503. Se le pasa ctx=Contexto(user_id, role), que C8 saca de la cookie de
    sesion o del ID token; sin ctx va sin Authorization, como un visitante.
  - pase_publicador(): el pase con el que el publicador de eventos llama a POST /domain-events.
    C3, C4, C5 y C7 aceptan cualquier contexto valido; C8 (brokerAuth) solo el rol "publicador".
"""
import os

import httpx

from .comun import ErrorApi, contexto, crear_token

PUERTOS = {"c1": 8001, "c2": 8002, "c3": 8003, "c4": 8004, "c5": 8005, "c6": 8006, "c7": 8007, "c8": 8000}
NOMBRES = {"c1": "C1 Usuarios", "c2": "C2 Escaleta", "c3": "C3 Catálogo", "c4": "C4 Espacios",
           "c5": "C5 Entradas", "c6": "C6 Merchandising", "c7": "C7 Analítica", "c8": "C8 Gateway"}
PREFIJO = "/api/v1"
ESPERA = float(os.environ.get("SUBSONIC_TIMEOUT", "3"))       # segundos que se espera a otro servicio
ROL_PUBLICADOR = "publicador"


def direccion(codigo):
    return os.environ.get(f"SUBSONIC_URL_{codigo.upper()}", f"http://127.0.0.1:{PUERTOS[codigo]}").rstrip("/")


def url(codigo, ruta):
    return f"{direccion(codigo)}{PREFIJO}{ruta}"


def cabeceras(origen="servicio", ctx=None):
    """Authorization con el contexto dado, o el de la peticion actual o, si no hay, un pase de servicio."""
    ctx = ctx or contexto()
    token = crear_token(ctx.user_id, ctx.role) if ctx else crear_token(origen, "service")
    return {"Authorization": f"Bearer {token}"}


def pase_publicador():
    return {"Authorization": f"Bearer {crear_token('publicador', ROL_PUBLICADOR)}"}


# Se puede cambiar en las pruebas por un cliente que no salga a la red (httpx.MockTransport o el
# TestClient de otro microservicio).
_cliente = None


def cliente():
    global _cliente
    if _cliente is None:
        _cliente = httpx.Client(timeout=ESPERA)
    return _cliente


def set_cliente(nuevo):
    global _cliente
    _cliente = nuevo


def get(codigo, ruta, params=None, si_no_existe=None):
    """GET a otro microservicio. Devuelve el JSON; con 404 devuelve si_no_existe."""
    nombre = NOMBRES[codigo]
    try:
        r = cliente().get(url(codigo, ruta), params=params, headers=cabeceras())
    except httpx.HTTPError:
        raise ErrorApi.servicio_no_disponible(f"{nombre} no responde.")
    if r.status_code == 404:
        return si_no_existe
    if r.status_code != 200:
        raise ErrorApi.servicio_no_disponible(f"{nombre} ha respondido {r.status_code}.")
    return r.json()


def reenviar(codigo, metodo, ruta, params=None, cuerpo=None, ctx=None):
    """Peticion a otro microservicio devolviendo su respuesta tal cual: (status, json o None).
    ctx: Contexto del usuario (se manda firmado, ADR-11); None = visitante, sin Authorization."""
    nombre = NOMBRES[codigo]
    try:
        r = cliente().request(metodo, url(codigo, ruta), params=params, json=cuerpo,
                              headers=cabeceras(ctx=ctx) if ctx else {})
    except httpx.HTTPError:
        raise ErrorApi.servicio_no_disponible(f"{nombre} no responde.")
    if r.status_code >= 500 and r.status_code != 503:
        raise ErrorApi.servicio_no_disponible(f"{nombre} ha respondido {r.status_code}.")
    try:
        return r.status_code, (r.json() if r.content else None)
    except ValueError:
        return r.status_code, None
